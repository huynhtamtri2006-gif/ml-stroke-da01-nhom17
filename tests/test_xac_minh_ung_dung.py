"""DA01-029 validation must reject false offline/performance passes."""

import copy
import socket
import unittest

from analysis.xac_minh_ung_dung import Page, runtime_references, require_local, no_network, verify_training


class AppValidationTest(unittest.TestCase):
    def test_parser_viewport_and_local_assets(self):
        p = Page()
        p.feed('<meta name="viewport" content="width=device-width, initial-scale=1">'
               '<script src="/static/a.js?v=1"></script><link rel="stylesheet" href="/static/a.css">'
               '<a aria-current="page" href="/">Home</a><div id="one"></div>')
        self.assertTrue(p.viewport)
        self.assertEqual(p.assets, ['/static/a.js?v=1', '/static/a.css'])
        self.assertEqual(p.current, ['/'])

    def test_literal_resource_scan_finds_remote_fetch_import_and_css(self):
        js = 'const ns="http://www.w3.org/2000/svg"; fetch("/api/a"); import("https://cdn.test/x.js"); fetch(path);'
        self.assertEqual(runtime_references(js, 'js'), ['/api/a', 'https://cdn.test/x.js'])
        self.assertEqual(runtime_references('@import "https://cdn.test/a.css"; a{background:url(//cdn.test/a.png)}', 'css'),
                         ['https://cdn.test/a.css', '//cdn.test/a.png'])

    def test_local_target_rejects_remote_protocol_relative_and_escaped(self):
        require_local('/api/a')
        for target in ('https://cdn.test/a', '//cdn.test/a', 'relative.js', '/\\cdn.test/a'):
            with self.assertRaises(ValueError):
                require_local(target)

    def test_network_guard_blocks_before_dns_and_restores_socket(self):
        original = socket.create_connection
        with no_network() as attempts:
            self.assertEqual(attempts, [])  # Self-test does not count as an app attempt.
            with self.assertRaises(OSError):
                socket.create_connection(('example.invalid', 443))
            with self.assertRaises(OSError):
                socket.getaddrinfo('example.invalid', 443)
            self.assertEqual(len(attempts), 2)
        self.assertIs(socket.create_connection, original)

    def test_training_rejects_slow_large_holdout_failed_or_inconsistent_result(self):
        good = {'status': 'completed', 'elapsed_seconds': .2, 'config': {}, 'progress': {},
                'history': [{'iteration': 1, 'loss': .5}],
                'result': {'n_train': 3270, 'n_validation': 818, 'n_test_used': 0, 'converged': True,
                           'validation_confusion_at_0_5': {'tn': 573, 'fp': 205, 'fn': 9, 'tp': 31}}}
        verify_training(good, .3)
        for key, value in (('n_train', 5001), ('n_test_used', 1), ('converged', False)):
            bad = copy.deepcopy(good)
            bad['result'][key] = value
            with self.assertRaises(AssertionError):
                verify_training(bad, .3)
        for wall in (30., float('nan')):
            with self.assertRaises(AssertionError):
                verify_training(good, wall)
        for key, value in (('status', 'failed'), ('history', []), ('elapsed_seconds', 30.)):
            bad = copy.deepcopy(good)
            bad[key] = value
            with self.assertRaises(AssertionError):
                verify_training(bad, .3)


if __name__ == '__main__':
    unittest.main()
