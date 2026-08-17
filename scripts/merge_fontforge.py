#!/usr/bin/env python3
"""Merge one font pair with FontForge's embedded Python."""

from __future__ import annotations

from statistics import median
import sys

import fontforge
import psMat


FAMILY = "Fira WenKai Mono"
VERSION = "1.000"
COPYRIGHT = (
    "Copyright 2014-2020 The Fira Code Project Authors; "
    "Copyright 2021-2026 LXGW; Copyright 2020 The Klee Project Authors."
)
LICENSE = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at: https://openfontlicense.org"
)


def median_vertical_center(font, characters: str) -> float:
    centers = []
    for character in characters:
        x_min, y_min, x_max, y_max = font[ord(character)].boundingBox()
        if x_max > x_min and y_max > y_min:
            centers.append((y_min + y_max) / 2)
    if not centers:
        raise ValueError("无法计算字体视觉中心")
    return median(centers)


def main() -> None:
    if len(sys.argv) != 9:
        raise SystemExit(
            "usage: merge_fontforge.py LATIN CJK OUTPUT STYLE WEIGHT CJK_SCALE "
            "LATIN_CENTER_SAMPLE CJK_CENTER_SAMPLE"
        )

    latin_path, cjk_path, output, style, weight, scale, latin_sample, cjk_sample = (
        sys.argv[1:]
    )
    postscript = f"FiraWenKaiMono-{style}"
    full_name = f"{FAMILY} {style}"

    latin = fontforge.open(latin_path)
    cjk = fontforge.open(cjk_path)
    try:
        cjk.em = latin.em
        cjk.selection.all()
        cjk.transform(psMat.scale(float(scale)))

        latin_center = median_vertical_center(latin, latin_sample)
        cjk_center = median_vertical_center(cjk, cjk_sample)
        cjk.selection.all()
        cjk.transform(psMat.translate(0, round(latin_center - cjk_center)))

        target_width = latin[ord("A")].width * 2
        width_scale = target_width / cjk[ord("中")].width
        for glyph in cjk.glyphs():
            if glyph.width <= 0:
                continue
            old_width = glyph.width
            new_width = round(old_width * width_scale)
            glyph.left_side_bearing = round(
                glyph.left_side_bearing + (new_width - old_width) / 2
            )
            glyph.width = new_width

        latin.mergeFonts(cjk)
        for attribute, value in {
            "fontname": postscript,
            "familyname": FAMILY,
            "fullname": full_name,
            "weight": style,
            "version": VERSION,
            "copyright": COPYRIGHT,
            "os2_weight": int(weight),
        }.items():
            setattr(latin, attribute, value)

        name_values = {
            "Copyright": COPYRIGHT,
            "Family": FAMILY,
            "SubFamily": style,
            "UniqueID": f"{VERSION};NONE;{postscript}",
            "Fullname": full_name,
            "Version": f"Version {VERSION}",
            "PostScriptName": postscript,
            "Preferred Family": FAMILY,
            "Preferred Styles": style,
            "License": LICENSE,
            "License URL": "https://openfontlicense.org",
        }
        latin.sfnt_names = tuple(
            ("English (US)", name, value) for name, value in name_values.items()
        )
        latin.generate(output, flags=("opentype", "round"))
    finally:
        cjk.close()
        latin.close()


if __name__ == "__main__":
    main()
