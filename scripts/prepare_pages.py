#!/usr/bin/env python3
"""Assemble the GitHub Pages site in _site/."""

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
pages = ROOT / "pages"
dist = ROOT / "dist"
site = ROOT / "_site"
fonts = sorted(dist.glob("FiraWenKaiMono-*.ttf"))
license_file = ROOT / "OFL.txt"

missing = [
    str(path.relative_to(ROOT))
    for path in (*fonts, license_file)
    if not path.is_file()
]
if len(fonts) != 3 or missing:
    raise SystemExit(f"字体产物不完整：{', '.join(missing) or f'找到 {len(fonts)} 款 TTF'}")

if site.exists():
    shutil.rmtree(site)
shutil.copytree(pages, site)

font_dir = site / "fonts"
font_dir.mkdir()
for path in (*fonts, license_file):
    shutil.copy2(path, font_dir / path.name)

(site / ".nojekyll").touch()
print(f"Pages 站点已生成：{site}")
