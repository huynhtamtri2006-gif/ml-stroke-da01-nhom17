"""Static UI checks and reproducible text contrast; no browser/UX claim."""

import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT/"app/static"
PAGES = ("index.html", "du-doan.html", "huan-luyen.html", "giam-chieu.html", "so-sanh.html", "nguong-canh-bao.html")
PAIRS = [("body", "#17283b", "#f3f6fa"), ("panel", "#17283b", "#ffffff"),
         ("hint", "#4c5e73", "#ffffff"), ("notice", "#17283b", "#eaf0f7"),
         ("button", "#ffffff", "#174d81"), ("error", "#8e251d", "#fceae7"),
         ("link", "#155eaa", "#ffffff"), ("nav_active", "#123f70", "#e5effa"),
         ("nav_inactive", "#4c5e73", "#f1f4f8"), ("plot_text", "#17283b", "#f8fafc")]


def luminance(color):
    rgb = [int(color[i:i+2],16)/255 for i in (1,3,5)]
    linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    return sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))


def check():
    rows = []
    for name, fg, bg in PAIRS:
        a,b=sorted((luminance(fg),luminance(bg)))
        ratio=(b+.05)/(a+.05)
        rows.append({"use":name,"foreground":fg,"background":bg,"contrast_ratio":ratio,"passes_4_5":ratio>=4.5})
    if not all(r["passes_4_5"] for r in rows):
        raise ValueError("Text contrast below 4.5.")
    class Page(HTMLParser):
        def __init__(self):
            super().__init__();self.ids=[];self.assets=[]
        def handle_starttag(self,tag,attrs):
            a=dict(attrs)
            if "id" in a:self.ids.append(a["id"])
            if tag=="script" and "src" in a:self.assets.append(a["src"])
            if tag=="link" and a.get("rel")=="stylesheet":self.assets.append(a["href"])
    pages=[]
    for name in PAGES:
        p=Page();p.feed((STATIC/name).read_text(encoding="utf-8"))
        if len(p.ids)!=len(set(p.ids)):
            raise ValueError(f"Duplicate HTML ids: {name}")
        for asset in p.assets:
            if not asset.startswith("/static/") or not (STATIC/asset.split("?",1)[0].removeprefix("/static/")).is_file():
                raise ValueError(f"Missing or remote runtime asset: {asset}")
        pages.append({"page":name,"local_assets":p.assets,"unique_ids":True})
    report={"scope":"static_assets_and_declared_srgb_text_pairs_not_browser_or_user_test",
            "pages":pages,"contrast":rows,"browser_verified":False,"external_user_test_completed":False}
    output=ROOT/"results/app/ui_checks.json"
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"6 pages: local assets and unique ids OK. 10 text pairs >=4.5; min={min(r['contrast_ratio'] for r in rows):.3f}. Browser review still required.")
    return report


if __name__ == "__main__":
    check()
