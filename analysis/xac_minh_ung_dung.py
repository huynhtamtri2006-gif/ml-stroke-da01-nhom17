"""DA01-029: local runtime validation; browser acceptance remains manual."""

import argparse
import asyncio
from contextlib import contextmanager, ExitStack
from datetime import datetime, timezone
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import platform
import re
import socket
from time import perf_counter
from unittest.mock import patch

import httpx
import pandas as pd
from threadpoolctl import threadpool_limits

from analysis.phan_tich_ghep_cap import ROOT, atomic, digest, json_bytes
from analysis.kiem_tra_ui import PAIRS, luminance
from app.main import STATIC, tao_ung_dung
from models.ung_dung import FOLDER, IDS
from models.luu_mo_hinh import GOI_DEMO

OUTPUT = ROOT/'results/app_validation_029'
ROUTES = {'/': 'index.html', '/du-doan': 'du-doan.html', '/huan-luyen': 'huan-luyen.html',
          '/giam-chieu': 'giam-chieu.html', '/so-sanh': 'so-sanh.html',
          '/nguong-canh-bao': 'nguong-canh-bao.html'}
PROFILE = dict(gender='Female', age=49, hypertension=0, heart_disease=0, ever_married='Yes',
               work_type='Private', Residence_type='Urban', avg_glucose_level=112.31,
               bmi=None, smoking_status='Unknown')


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets, self.ids, self.current = [], [], []
        self.viewport = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        if tag == 'script' and 'src' in a:
            self.assets.append(a['src'])
        if tag == 'link' and a.get('rel') in ('stylesheet', 'icon'):
            self.assets.append(a['href'])
        if tag == 'a' and a.get('aria-current') == 'page':
            self.current.append(a.get('href'))
        if tag == 'meta' and a.get('name') == 'viewport':
            self.viewport = 'width=device-width' in a.get('content', '')


def runtime_references(text, kind):
    """Inspect literal resource targets, not documentation links/SVG namespaces.

    This is a static literal scan. The report explicitly keeps browser Network
    review pending, since dynamically constructed targets need runtime review.
    """
    if kind == 'js':
        pattern = r'''(?:fetch|import|importScripts)\s*\(\s*["'`]([^"'`]+)|\bfrom\s*["']([^"']+)'''
    else:
        pattern = r'''url\(\s*["']?([^\s)'";]+)|@import\s*["']([^"']+)'''
    return [a or b for a, b in re.findall(pattern, text)]


def require_local(target):
    if not target.startswith('/') or target.startswith('//') or '\\' in target:
        raise ValueError('Non-local runtime reference: '+target)


def static_checks():
    pages, references = [], []
    for route, name in ROUTES.items():
        page = Page()
        page.feed((STATIC/name).read_text(encoding='utf-8'))
        if not page.viewport or page.current != [route] or len(page.ids) != len(set(page.ids)):
            raise ValueError('Viewport, navigation or duplicate ids: '+name)
        for asset in page.assets:
            require_local(asset)
            if not asset.startswith('/static/') or not (STATIC/asset.split('?', 1)[0][8:]).is_file():
                raise ValueError('Missing static asset: '+asset)
        pages.append({'route': route, 'viewport_meta': True, 'assets': page.assets, 'unique_ids': True})
    for path in sorted(STATIC.rglob('*')):
        if path.suffix not in ('.js', '.css'):
            continue
        for target in runtime_references(path.read_text(encoding='utf-8'), path.suffix[1:]):
            require_local(target)
            references.append({'file': str(path.relative_to(ROOT)), 'target': target})
    contrasts = []
    css = (STATIC/'css/style.css').read_text(encoding='utf-8').lower()
    css = re.sub(r'\bwhite\b', '#ffffff', css)
    css = re.sub(r'#([0-9a-f])([0-9a-f])([0-9a-f])(?![0-9a-f])',
                 lambda m: '#'+''.join(c*2 for c in m.groups()), css)
    for name, fg, bg in PAIRS:
        # All declared colors must still occur in CSS. Computed cascade is manual.
        if fg.lower() not in css or bg.lower() not in css:
            raise ValueError('Declared contrast palette no longer exists: '+name)
        low, high = sorted((luminance(fg), luminance(bg)))
        ratio = (high+.05)/(low+.05)
        if ratio < 4.5:
            raise ValueError('Declared text contrast below 4.5: '+name)
        contrasts.append({'use': name, 'foreground': fg, 'background': bg, 'ratio': ratio})
    return {'scope': 'static_literals_and_declared_palette_not_rendered_layout',
            'pages': pages, 'runtime_literal_references': references, 'contrast': contrasts,
            'minimum_declared_contrast': min(r['ratio'] for r in contrasts),
            'browser_network_and_computed_styles_reviewed': False}


@contextmanager
def no_network():
    """Block socket connects/DNS in this Python process, including worker threads."""
    attempts = []
    def blocked(*args, **kwargs):
        attempts.append(repr(args)[:180])
        raise OSError('DA01-029 validation blocks socket network access')
    with ExitStack() as stack:
        for name in ('socket.connect', 'socket.connect_ex', 'create_connection', 'getaddrinfo'):
            stack.enter_context(patch('socket.'+name, side_effect=blocked))
        try:
            socket.create_connection(('guard-self-test.invalid', 443))
        except OSError:
            pass
        if len(attempts) != 1:
            raise AssertionError('Network guard self-test failed.')
        attempts.clear()
        yield attempts


def verify_training(final, wall):
    if final['status'] != 'completed' or not 0 <= final['elapsed_seconds'] < 30 or not 0 <= wall < 30:
        raise AssertionError('Demo did not complete below 30 seconds.')
    result = final['result']
    if (not 0 < result['n_train'] <= 5000 or result['n_train']+result['n_validation'] > 5000
            or result['n_test_used'] != 0 or not result['converged']):
        raise AssertionError('Unexpected sample limit, holdout use or convergence.')
    if not 0 < len(final['history']) <= 100:
        raise AssertionError('Missing or unbounded loss history.')
    c = result['validation_confusion_at_0_5']
    if sum(c[k] for k in ('tn', 'fp', 'fn', 'tp')) != result['n_validation']:
        raise AssertionError('Confusion counts do not cover validation.')
    return {'wall_seconds_start_to_final': wall, 'worker_elapsed_seconds': final['elapsed_seconds'],
            'status': final['status'], 'config': final['config'], 'progress': final['progress'],
            'history': final['history'], 'result': result}


def file_snapshot():
    files = {ROOT/'data/raw/healthcare-dataset-stroke-data.csv'}
    for folder in ('data', 'app', 'models', 'analysis', 'experiments', 'results/preprocessing',
                   'results/giam_chieu', 'results/comparison', 'results/threshold',
                   'results/app/research', 'results/results_report'):
        files.update(p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in sorted(files)}


async def runtime_checks(output):
    app = tao_ung_dung(thu_muc_mo_hinh=GOI_DEMO, thu_muc_so_mo_hinh=FOLDER)
    log = {'transport': 'in_process_ASGI_not_browser_or_TCP', 'requests': [], 'training': []}
    async def request(client, method, url, expected=200, **kwargs):
        start = perf_counter()
        response = await client.request(method, url, **kwargs)
        log['requests'].append({'method': method, 'url': url, 'status': response.status_code,
                                'elapsed_seconds': perf_counter()-start})
        if response.status_code != expected:
            raise AssertionError(f'{method} {url}: expected {expected}, got {response.status_code}: {response.text[:160]}')
        return response
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            icon = await request(client, 'GET', '/favicon.ico')
            if not icon.headers.get('content-type', '').startswith('image/svg+xml'):
                raise AssertionError('Favicon must be served as an SVG image.')
            for route in ROUTES:
                page = await request(client, 'GET', route)
                parsed = Page(); parsed.feed(page.text)
                for asset in parsed.assets:
                    await request(client, 'GET', asset)
            for endpoint in ('/api/thong-ke', '/api/mau?limit=5', '/api/mo-hinh', '/api/giam-chieu', '/api/so-sanh'):
                await request(client, 'GET', endpoint)
            for subset, count in (('train', 3270), ('validation', 818)):
                data = (await request(client, 'GET', '/api/giam-chieu/diem?subset='+subset)).json()
                if data['n_shown'] != count or len(data['points']) != count or count >= 5000:
                    raise AssertionError('Unexpected PCA point count.')
            for ratio in (5, 100):
                data = (await request(client, 'GET', f'/api/nghien-cuu?ratio={ratio}')).json()
                if len(data['costs']) != 44 or data['n_test_used'] != 0:
                    raise AssertionError('Missing study rows or final test used.')
            for name, rows in (('calibration_summary.csv', 44), ('cost_summary.csv', 4224)):
                response = await request(client, 'GET', '/api/nghien-cuu/tep/'+name)
                table = pd.read_csv(io.BytesIO(response.content))
                if len(table) != rows or 'attachment' not in response.headers.get('content-disposition', ''):
                    raise AssertionError('CSV download has wrong contents or headers.')
                atomic(output/name, response.content)
            for threshold, alerts in ((.5, 236), (1., 0)):
                data = (await request(client, 'GET', f'/api/nguong?threshold={threshold}')).json()
                if data['n_alerts'] != alerts or data['n_validation'] != 818 or data['n_test_used'] != 0:
                    raise AssertionError('Threshold counts changed.')
            inference = (await request(client, 'POST', '/api/doi-chieu-mo-hinh',
                        json={'profile': PROFILE, 'model_ids': list(IDS)})).json()
            if len(inference['rows']) != 5:
                raise AssertionError('Expected five saved models.')
            log['saved_model_comparison'] = inference
            await request(client, 'POST', '/api/doi-chieu-mo-hinh', expected=422,
                          json={'profile': {**PROFILE, 'age': -1}, 'model_ids': list(IDS)})
            await request(client, 'POST', '/api/huan-luyen', expected=422, json={'max_iter': 5001})
            await request(client, 'GET', '/api/huan-luyen/missing', expected=404)
            # Simulate missing readiness in memory; no model files are deleted.
            saved = app.state.bo_mo_hinh
            try:
                app.state.bo_mo_hinh = None
                await request(client, 'POST', '/api/doi-chieu-mo-hinh', expected=503,
                              json={'profile': PROFILE, 'model_ids': list(IDS)})
            finally:
                app.state.bo_mo_hinh = saved
            await request(client, 'POST', '/api/doi-chieu-mo-hinh',
                          json={'profile': PROFILE, 'model_ids': list(IDS)})
            for repeat in range(3):
                start = perf_counter()
                job = (await request(client, 'POST', '/api/huan-luyen', expected=202, json={})).json()
                final = await asyncio.to_thread(app.state.huan_luyen_jobs.wait, job['job_id'], 30.)
                log['training'].append(verify_training(final, perf_counter()-start))
                await request(client, 'GET', '/api/huan-luyen/'+job['job_id'])
                print(f"Demo {repeat+1}/3: {final['elapsed_seconds']:.3f}s, train={final['result']['n_train']}, validation={final['result']['n_validation']}, test=0", flush=True)
    finally:
        app.state.huan_luyen_jobs.close()
    return log


def main(output=OUTPUT):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    atomic(output/'report.json', json_bytes({'schema_version': 1, 'automated_complete': False,
                                            'acceptance_complete': False}))
    before = file_snapshot()
    started = datetime.now(timezone.utc).isoformat()
    static = static_checks()
    # Windows creates a loopback socketpair when initializing asyncio itself.
    # Create that event-loop control pipe first; guard all app work afterwards.
    with threadpool_limits(limits=1), asyncio.Runner() as runner:
        with no_network() as attempts:
            runtime = runner.run(runtime_checks(output))
    if attempts:
        raise AssertionError('App attempted socket access: '+repr(attempts))
    if file_snapshot() != before:
        raise AssertionError('App source, models or research artifacts changed during validation.')
    report = {'schema_version': 1, 'started_utc': started, 'automated_complete': True,
              'acceptance_complete': False, 'n_test_used': 0,
              'environment': {'python': platform.python_version(), 'platform': platform.platform(),
                              'threadpool_limit': 1},
              'offline_scope': 'Python socket connect/DNS blocked; ASGI requests; browser/Wi-Fi not tested',
              'socket_attempts': attempts, 'network_guard_self_test': True,
              'static': static, 'runtime': runtime, 'unchanged_input_sha256': before,
              'validation_code_sha256': digest(Path(__file__).read_bytes()),
              'download_sha256': {name: digest((output/name).read_bytes())
                                 for name in ('calibration_summary.csv', 'cost_summary.csv')},
              'pending_manual': ['1920px_render', '768px_render', 'browser_loading_error_recovery',
                                 'browser_with_WiFi_disconnected', 'review_computed_contrast', 'Tri_acceptance']}
    atomic(output/'report.json', json_bytes(report))
    lines = ['# DA01-029 automated runtime log', '',
             'ASGI in-process requests, socket connect/DNS blocked during app work.',
             'Browser render, Wi-Fi disconnect and acceptance remain pending.', '',
             '| Run | Worker seconds | Start-to-final seconds | Train | Validation | Test used |',
             '|---|---:|---:|---:|---:|---:|']
    for i, measured in enumerate(runtime['training'], 1):
        result = measured['result']
        lines.append(f"| {i} | {measured['worker_elapsed_seconds']:.6f} | {measured['wall_seconds_start_to_final']:.6f} | {result['n_train']} | {result['n_validation']} | {result['n_test_used']} |")
    lines += ['', f"Started UTC: {started}",
              f"Declared text contrast minimum: {static['minimum_declared_contrast']:.6f}:1 (10 pairs, not computed browser styles).",
              f"Requests checked: {len(runtime['requests'])}; socket attempts by app: {len(attempts)}.",
              'Downloads verified: calibration_summary.csv=44 rows; cost_summary.csv=4224 rows.',
              'Input, application code, saved models and research hashes unchanged.',
              'Details: report.json. Browser checklist: docs/evidence/DA01-029/README.md.', '']
    atomic(output/'demo_log.md', '\n'.join(lines).encode('utf-8'))
    print(f"029 automated checks passed; 3 real demos <30s; declared contrast >=4.5; browser acceptance pending. {output}")
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    main(parser.parse_args().output)
