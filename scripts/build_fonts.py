#!/usr/bin/env python3
"""Build, validate, and package the Fira WenKai Mono font family."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

from fontTools.ttLib import TTFont
import uharfbuzz as hb


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "source"
WORKER = Path(__file__).with_name("merge_fontforge.py")
LICENSE = ROOT / "OFL.txt"
STYLES = {"Light": 300, "Regular": 400, "Medium": 500}
CJK_SCALE = 1.15


def validate_font(path: Path, style: str, weight: int) -> None:
    with TTFont(path) as font:
        names = font["name"]
        expected_names = {
            1: "Fira WenKai Mono",
            2: style,
            6: f"FiraWenKaiMono-{style}",
        }
        wrong_names = {
            name_id: names.getDebugName(name_id)
            for name_id, expected in expected_names.items()
            if names.getDebugName(name_id) != expected
        }
        if wrong_names:
            raise ValueError(f"{path.name}: 字体名称不正确（{wrong_names}）")
        if font["OS/2"].usWeightClass != weight:
            raise ValueError(f"{path.name}: 字重不是 {weight}")
        if "SIL Open Font License" not in (names.getDebugName(13) or ""):
            raise ValueError(f"{path.name}: 缺少 SIL OFL 许可证")
        if names.getDebugName(14) != "https://openfontlicense.org":
            raise ValueError(f"{path.name}: OFL 许可证链接不正确")

        cmap = font.getBestCmap()
        if not cmap:
            raise ValueError(f"{path.name}: 没有 Unicode cmap")
        missing = [character for character in "A0中文，" if ord(character) not in cmap]
        if missing:
            raise ValueError(f"{path.name}: 缺少字符：{' '.join(missing)}")

        metrics = font["hmtx"].metrics
        latin_width = metrics[cmap[ord("A")]][0]
        cjk_width = metrics[cmap[ord("中")]][0]
        if cjk_width != latin_width * 2:
            raise ValueError(
                f"{path.name}: 宽度比例不是 2:1（A={latin_width}, 中={cjk_width}）"
            )

        with TTFont(SOURCE_DIR / f"LXGWWenKaiMono-{style}.ttf") as source:
            source_cmap = source.getBestCmap()
            if not source_cmap:
                raise ValueError(f"LXGWWenKaiMono-{style}.ttf: 没有 Unicode cmap")
            source_glyph = source["glyf"][source_cmap[ord("中")]]
            output_glyph = font["glyf"][cmap[ord("中")]]
            em_scale = font["head"].unitsPerEm / source["head"].unitsPerEm
            expected_height = (
                (source_glyph.yMax - source_glyph.yMin) * em_scale * CJK_SCALE
            )
            actual_height = output_glyph.yMax - output_glyph.yMin
        if abs(actual_height - expected_height) > 2:
            raise ValueError(
                f"{path.name}: 中文轮廓高度为 {actual_height}，"
                f"预期约 {expected_height:.1f}"
            )

        if "GSUB" not in font:
            raise ValueError(f"{path.name}: 缺少 GSUB")
        hb_font = hb.Font(hb.Face(path.read_bytes()))

        def shape(calt: bool) -> list[int]:
            buffer = hb.Buffer()
            buffer.add_str("-> => != ===")
            buffer.guess_segment_properties()
            hb.shape(hb_font, buffer, {"calt": calt})
            return [glyph.codepoint for glyph in buffer.glyph_infos]

        if shape(True) == shape(False):
            raise ValueError(f"{path.name}: Fira Code 编程连字未生效")

        print(
            f"  ✓ {path.name}: {len(cmap):,} 字符，字重 {weight}，"
            f"半角/全角 {latin_width}/{cjk_width}，中文轮廓 {CJK_SCALE:.2f}×，连字正常"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist")
    parser.add_argument("--fontforge", help="FontForge executable")
    args = parser.parse_args()

    candidate = args.fontforge or os.environ.get("FONTFORGE") or "fontforge"
    fontforge = shutil.which(candidate)
    if not fontforge:
        path = Path(candidate).expanduser()
        if path.is_file() and os.access(path, os.X_OK):
            fontforge = str(path.resolve())
        else:
            raise SystemExit(
                "未找到 FontForge。请安装 fontforge，或通过 --fontforge / FONTFORGE 指定。"
            )

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = []

    if not LICENSE.is_file():
        raise SystemExit("缺少 SIL Open Font License：OFL.txt")

    for style, weight in STYLES.items():
        latin = SOURCE_DIR / f"FiraCode-{style}.ttf"
        cjk = SOURCE_DIR / f"LXGWWenKaiMono-{style}.ttf"
        output = output_dir / f"FiraWenKaiMono-{style}.ttf"
        missing = [str(path.relative_to(ROOT)) for path in (latin, cjk) if not path.is_file()]
        if missing:
            raise SystemExit(f"缺少源字体：{', '.join(missing)}")

        print(f"合并 {style}: {latin.name} + {cjk.name}", flush=True)
        result = subprocess.run(
            [
                fontforge,
                "-lang=py",
                "-script",
                str(WORKER),
                str(latin),
                str(cjk),
                str(output),
                style,
                str(weight),
                str(CJK_SCALE),
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        if result.returncode:
            raise SystemExit(f"FontForge 合并 {style} 失败：\n{result.stdout}")
        outputs.append(output)

    print("验证生成结果：")
    for (style, weight), output in zip(STYLES.items(), outputs):
        validate_font(output, style, weight)

    archive = output_dir / "FiraWenKaiMono.zip"
    temporary = output_dir / f".{archive.name}.tmp"
    temporary.unlink(missing_ok=True)
    try:
        with ZipFile(temporary, "w", ZIP_DEFLATED, compresslevel=6) as bundle:
            for output in outputs:
                bundle.write(output, output.name)
            bundle.write(LICENSE, LICENSE.name)
        temporary.replace(archive)
    finally:
        temporary.unlink(missing_ok=True)

    with ZipFile(archive) as bundle:
        expected = {output.name for output in outputs} | {LICENSE.name}
        if set(bundle.namelist()) != expected:
            raise ValueError(f"{archive.name}: 文件列表不正确")
        if damaged := bundle.testzip():
            raise ValueError(f"{archive.name}: 压缩文件损坏（{damaged}）")

    print(f"打包完成：{archive.name}（{archive.stat().st_size / 1024**2:.1f} MiB）")
    print(f"完成：字体已生成到 {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
