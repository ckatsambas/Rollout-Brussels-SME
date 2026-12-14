"""Render docs/*.md to printable PDFs (docs/pdf/ and site/docs/) with headless Chrome. Mermaid blocks are rendered.

    pip install markdown playwright ; npm i mermaid (for the diagrams) ; python scripts/build_pdfs.py
"""
import os
import re
import shutil
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DOCS = ["D1_BRD_fr", "D2_fit_gap", "D3_FDD_and_config_log", "D4_test_plan_and_UAT_report", "D5_golive_support_plan", "D6_guide_utilisateur_fr", "environments"]
MERMAID = next((p for p in [ROOT / "node_modules/mermaid/dist/mermaid.min.js", Path("/tmp/mm/node_modules/mermaid/dist/mermaid.min.js")] if p.exists()), None)
CSS = """p,li{text-align:justify;hyphens:auto}td p{text-align:left}body{font:10.5pt/1.5 'Segoe UI',Inter,Arial,sans-serif;color:#1d2027;margin:0}h1{font-size:19pt;color:#252c45;border-bottom:3px solid #e0955a;padding-bottom:6px}
h2{font-size:13.5pt;color:#3b4a8a;margin-top:18px}h3{font-size:11.5pt}table{border-collapse:collapse;width:100%;font-size:8.6pt;margin:8px 0;page-break-inside:auto}
th{background:#eef1fb;text-align:left}th,td{border:1px solid #d5d9e2;padding:4px 6px;vertical-align:top}tr{page-break-inside:avoid}code{background:#f1f2f5;padding:0 3px;border-radius:3px;font-size:9pt}
blockquote{border-left:3px solid #e0955a;margin:8px 0;padding:4px 10px;background:#fbf3ec}pre{background:#f6f7f9;padding:8px;font-size:8.5pt;white-space:pre-wrap}.mermaid{text-align:center;margin:10px 0}"""


def html(md_text, title):
    md_text = re.sub(r"```mermaid\n(.*?)```", lambda m: f'<div class="mermaid">{m.group(1)}</div>', md_text, flags=re.S)
    body = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
    mm = f"<script>{MERMAID.read_text(encoding='utf-8')}</script><script>mermaid.initialize({{startOnLoad:true,theme:'neutral'}});</script>" if MERMAID else ""
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{title}</title><style>{CSS}</style></head><body>{body}{mm}</body></html>"


out = ROOT / "docs" / "pdf"
out.mkdir(exist_ok=True)
site = ROOT / "site" / "docs"
site.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    pg = b.new_page()
    for d in DOCS:
        src = ROOT / "docs" / f"{d}.md"
        tmp = out / f"{d}.html"
        tmp.write_text(html(src.read_text(encoding="utf-8"), d), encoding="utf-8")
        pg.goto(tmp.as_uri())
        pg.wait_for_timeout(1500 if MERMAID else 200)
        pg.pdf(path=str(out / f"{d}.pdf"), format="A4", margin={"top": "16mm", "bottom": "16mm", "left": "14mm", "right": "14mm"},
               landscape=d.startswith(("D3", "D4")), print_background=True,
               display_header_footer=True, header_template="<span></span>",
               footer_template="<div style='font-size:7pt;width:100%;text-align:center;color:#888'>Rollout-Brussels-SME · <span class='pageNumber'></span>/<span class='totalPages'></span></div>")
        tmp.unlink()
        shutil.copy(out / f"{d}.pdf", site / f"{d}.pdf")
        shutil.copy(src, site / f"{d}.md")
        print("pdf", d)
    b.close()
