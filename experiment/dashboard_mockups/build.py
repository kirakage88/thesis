"""Pack src/ into three single-file pages that open with a double click, offline.

    python experiment/dashboard_mockups/build.py

Edit the files in src/, then run this. crystal.js is itself built from crystal.src.js (see its first lines)."""
import base64
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"


def text(name):
    return (SRC / name).read_text(encoding="utf-8")


def font(m):
    return "url(data:font/woff2;base64," + base64.b64encode((SRC / m[1]).read_bytes()).decode() + ")"


css = re.sub(r"url\((fonts/[^)]+)\)", font, text("style.css"))
for page in ("index.html", "dashboard.html", "logger.html"):
    html = text(page).replace('<link rel="stylesheet" href="style.css">', f"<style>\n{css}</style>")
    html = re.sub(r'<script src="([^"]+)"></script>',
                  lambda m: "<script>\n" + text(m[1]).replace("</script", "<\\/script") + "</script>", html)
    (HERE / page).write_text(html, encoding="utf-8", newline="\n")
    print(page, f"{len(html) / 1024:.0f} KB")
