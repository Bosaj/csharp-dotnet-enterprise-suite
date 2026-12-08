#!/usr/bin/env python3
"""Build the GitHub Pages showcase for this repository.

The page shows the README rendered to HTML and links every notebook, converted with nbconvert.
Notebooks are not re-executed: the page shows the outputs saved in them. A notebook that fails to
convert is listed as a link to its source on GitHub instead of stopping the build.
"""
import html
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import markdown

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "_site"
REPO = os.environ.get("GITHUB_REPOSITORY", f"Bosaj/{ROOT.name}")
NAME = REPO.split("/", 1)[1]
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
DESCRIPTION = os.environ.get("REPO_DESCRIPTION", "").strip()
BLOB = f"https://github.com/{REPO}/blob/{BRANCH}/"
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/"
SKIP_DIRS = {".git", "_site", "node_modules", ".ipynb_checkpoints", ".venv", "venv"}


def notebooks():
    return sorted(p for p in ROOT.rglob("*.ipynb") if not SKIP_DIRS & set(p.relative_to(ROOT).parts))


def convert(nb: Path):
    rel = nb.relative_to(ROOT)
    out_dir = SITE / "notebooks" / rel.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    done = subprocess.run(
        [sys.executable, "-m", "nbconvert", "--to", "html", "--output-dir", str(out_dir), str(nb)],
        capture_output=True, text=True,
    )
    if done.returncode != 0:
        print(f"could not convert {rel}: {done.stderr.strip().splitlines()[-1:]}")
        return None
    return out_dir / (nb.stem + ".html")


def absolutize(body: str) -> str:
    """Point relative README links at GitHub, so images and files work from the Pages site."""
    def fix(match):
        attr, url = match.group(1), match.group(2)
        if re.match(r"^(https?:|mailto:|#|data:)", url):
            return match.group(0)
        base = RAW if attr == "src" else BLOB
        return f'{attr}="{base}{url.lstrip("./")}"'
    return re.sub(r'(src|href)="([^"]+)"', fix, body)


def readme_html() -> str:
    readme = next((p for p in (ROOT / "README.md", ROOT / "readme.md") if p.exists()), None)
    if not readme:
        return ""
    text = readme.read_text(encoding="utf-8", errors="replace")
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "toc"])
    return absolutize(body)


def main():
    SITE.mkdir(exist_ok=True)
    items = []
    for nb in notebooks():
        rel = nb.relative_to(ROOT).as_posix()
        page = convert(nb)
        href = quote(page.relative_to(SITE).as_posix()) if page else BLOB + quote(rel)
        items.append(f'<li><a href="{html.escape(href)}">{html.escape(nb.stem)}</a>'
                     f'<span class="path">{html.escape(rel)}</span></li>')
    notebook_block = (
        f'<section class="notebooks"><h2>Notebooks ({len(items)})</h2>'
        f'<p class="note">Rendered with the outputs saved in each notebook; nothing is re-run.</p>'
        f'<ul>{"".join(items)}</ul></section>'
        if items else ""
    )
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(NAME)}</title>
<meta name="description" content="{html.escape(DESCRIPTION or NAME)}">
<style>
  :root {{ color-scheme: light dark; --fg:#18181b; --muted:#71717a; --line:#e4e4e7; --accent:#2563eb; --bg:#ffffff; --card:#fafafa; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --fg:#f4f4f5; --muted:#a1a1aa; --line:#27272a; --accent:#60a5fa; --bg:#09090b; --card:#18181b; }} }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--fg); font:16px/1.65 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; }}
  header {{ border-bottom:1px solid var(--line); padding:2.5rem 1.5rem 1.75rem; }}
  .wrap {{ max-width:880px; margin:0 auto; }}
  header h1 {{ margin:0 0 .5rem; font-size:1.9rem; letter-spacing:-.01em; }}
  header p {{ margin:0; color:var(--muted); }}
  .actions {{ margin-top:1.25rem; display:flex; gap:.75rem; flex-wrap:wrap; }}
  .btn {{ display:inline-block; padding:.55rem 1rem; border-radius:8px; border:1px solid var(--line); color:var(--fg); text-decoration:none; font-weight:600; font-size:.95rem; }}
  .btn.primary {{ background:var(--accent); border-color:var(--accent); color:#fff; }}
  main {{ padding:1.5rem; }}
  main img {{ max-width:100%; height:auto; }}
  main pre {{ background:var(--card); border:1px solid var(--line); border-radius:8px; padding:1rem; overflow:auto; }}
  main code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:.9em; }}
  main table {{ border-collapse:collapse; display:block; overflow:auto; }}
  main th, main td {{ border:1px solid var(--line); padding:.4rem .7rem; }}
  main a {{ color:var(--accent); }}
  .notebooks ul {{ list-style:none; padding:0; }}
  .notebooks li {{ padding:.75rem 1rem; margin-bottom:.5rem; border:1px solid var(--line); border-radius:8px; background:var(--card); }}
  .notebooks li a {{ font-weight:600; text-decoration:none; }}
  .path {{ display:block; font:.8rem ui-monospace,monospace; color:var(--muted); margin-top:.2rem; }}
  .note {{ color:var(--muted); font-size:.9rem; }}
  footer {{ border-top:1px solid var(--line); padding:1.5rem; color:var(--muted); font-size:.85rem; }}
  footer a {{ color:inherit; }}
</style>
</head>
<body>
<header><div class="wrap">
  <h1>{html.escape(NAME)}</h1>
  {f'<p>{html.escape(DESCRIPTION)}</p>' if DESCRIPTION else ''}
  <div class="actions">
    <a class="btn primary" href="https://github.com/{REPO}">Source on GitHub</a>
    <a class="btn" href="https://github.com/{REPO}/wiki">Wiki</a>
    <a class="btn" href="https://bosaj.vercel.app">Portfolio</a>
  </div>
</div></header>
<main><div class="wrap">
{notebook_block}
<article>{readme_html()}</article>
</div></main>
<footer><div class="wrap">Built from <a href="https://github.com/{REPO}">{html.escape(REPO)}</a> by GitHub Actions. Part of the <a href="https://bosaj.vercel.app">Bosaj portfolio</a>.</div></footer>
</body>
</html>
"""
    (SITE / "index.html").write_text(page, encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built index.html with {len(items)} notebook link(s) into {SITE}")


if __name__ == "__main__":
    main()
