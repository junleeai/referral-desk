"""Build the offline Tableau review kit in a prepared export directory."""

import sys
import subprocess
from hashlib import sha256
from acceptance import DOCS, verify, reconcile
from pathlib import Path
import markdown
import zipfile
import re

p = Path(sys.argv[1]).resolve()
docs = DOCS
for name in ["ReferralSnapshot.csv", "WorkflowRuns.csv"]:
    digest = sha256((p / name).read_bytes()).hexdigest()
    if not any(
        line.startswith(name + " ") and line.endswith(digest)
        for line in (p / "validation.txt").read_text().splitlines()
    ):
        raise ValueError("CSV changed after preparation: " + name)
expected = verify(p / "ReferralSnapshot.csv")
subprocess.run(
    [sys.executable, str(Path(__file__).with_name("mockups.py")), str(p)], check=True
)
kit = p / "ReferralDesk-Tableau-Phase1.zip"
with zipfile.ZipFile(kit, "w", zipfile.ZIP_DEFLATED) as z:
    for src in [
        p / "ReferralSnapshot.csv",
        p / "WorkflowRuns.csv",
        p / "validation.txt",
        docs / "executive.png",
        docs / "operations.png",
        docs / "evaluation.png",
    ]:
        z.write(src, src.name)
    for src in [
        *docs.glob("*.md"),
        Path("docs/EXPERIMENTAL_DESIGN.md"),
        Path("docs/STATISTICAL_ANALYSIS.md"),
    ]:
        body = src.read_text().replace("](../", "](")
        z.writestr(src.name, body)
        html = markdown.markdown(
            body, extensions=["tables", "toc", "fenced_code", "sane_lists"]
        )
        html = (
            html.replace("README.md", "START.html")
            .replace(".md#", ".html#")
            .replace('.md"', '.html"')
        )
        title = src.stem.replace("_", " ").title()
        z.writestr(
            "START.html" if src.stem == "README" else src.stem + ".html",
            """<!doctype html><html lang="en"><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>ReferralDesk · """
            + title
            + """</title><style>body{margin:auto;max-width:1120px;padding:3%;font:17px/1.55 Arial;color:#102F49}a{color:#006E68}nav{background:#102F49;padding:16px}nav a{color:white;display:inline-block;margin:0 12px}img{width:100%}h2{border-top:2px solid #D7E2EA;padding-top:20px;margin-top:40px}table{border-collapse:collapse;font-size:15px;display:block;overflow:auto}td,th{padding:9px;border:1px solid #D7E2EA}th{background:#102F49;color:white}tr:nth-child(even),pre,code{background:#f1f5f8}pre{padding:15px;overflow:auto}code{overflow-wrap:anywhere}</style><nav><a href="START.html">ReferralDesk</a><a href="BUILD.html">Build</a><a href="DATA_DICTIONARY.html">Fields</a><a href="CALCULATIONS.html">Formulas</a><a href="CHECKS.html">KPI checks</a></nav>"""
            + html
            + "</html>",
        )
with zipfile.ZipFile(kit) as z:
    if z.testzip() is not None:
        raise ValueError("Invalid archive")
    section = (
        z.read("CHECKS.html")
        .decode()
        .split('id="clinic-operations"')[1]
        .split('id="workflow-evaluation"')[0]
    )
    rendered = []
    for table in re.findall(r"<table>(.*?)</table>", section, re.S):
        rendered.append(
            [
                re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)
                for row in re.findall(r"<tr>(.*?)</tr>", table, re.S)
            ]
        )
    reconcile(rendered, expected)
    for n in z.namelist():
        if n.endswith(".html"):
            for url in re.findall('(?:href|src)="([^"]+)"', z.read(n).decode()):
                if url.startswith("http"):
                    continue
                dest, _, frag = url.partition("#")
                if dest not in z.namelist():
                    raise ValueError(url)
                if frag and 'id="' + frag + '"' not in z.read(dest).decode():
                    raise ValueError(url)
    print(len(z.namelist()), "files validated", kit)
