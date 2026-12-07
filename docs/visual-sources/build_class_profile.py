"""Rebuild the homepage class-frequency plate from the fixed experiment CSV; stdlib only."""
from __future__ import annotations

import csv
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "notebooks/imbalanced_classification/runs/20261020_221259_7f297c/results/class_distribution.csv"
OUT = ROOT / "docs/assets/class-profile.svg"


def build():
    with INPUT.open(encoding="utf-8-sig", newline="") as handle:
        rows = sorted((int(r["class_label"]), int(r["count"]))
                      for r in csv.DictReader(handle) if r["split"] == "all")
    if not rows or len({label for label, _ in rows}) != len(rows) or min(n for _, n in rows) < 0:
        raise ValueError("Expected one non-negative count per class in split=all.")
    width, height, x0, bottom, step = max(600, 82 + 49 * len(rows)), 330, 67, 248, 400
    limit = max(step, ((max(v for _, v in rows) + step - 1) // step) * step)
    plot_h, usable = 146, width - x0 - 22
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width),
                     height=str(height), viewBox=f"0 0 {width} {height}", role="img",
                     attrib={"aria-labelledby": "title desc"})
    ET.SubElement(svg, "title", id="title").text = "固定批次 / 十类样本分布"
    ET.SubElement(svg, "desc", id="desc").text = "仅全样本。类别及样本数：" + "，".join(f"{k}: {v}" for k, v in rows)
    def el(tag, **attrs):
        return ET.SubElement(svg, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})
    def t(x, y, value, size, color="#292942", align="start", weight=600):
        el("text", x=x, y=y, font_size=size, fill=color, font_weight=weight, text_anchor=align,
           font_family="system-ui, 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif").text = str(value)
    el("rect", width=width, height=height, fill="#f5f3fc")
    t(23, 38, "固定批次 / 类别频数", 27, weight=800)
    t(23, 67, f"全样本 n = {sum(v for _, v in rows):,}  ·  纵轴为样本数（条）", 19)
    for v in range(0, limit + 1, step):
        y = bottom - plot_h * v / limit
        el("line", x1=x0, y1=y, x2=width-20, y2=y, stroke=("#57546f" if v == 0 else "#cecbdc"), stroke_width=1.2)
        t(x0-7, y+6, v, 19, "#524f67", "end")
    stride = usable/len(rows)
    for i, (k, n) in enumerate(rows):
        x, h = x0 + (i+.5) * stride, n/limit*plot_h
        el("rect", x=x-13, y=bottom-h, width=26, height=h, fill="#595887")
        t(x, bottom-h-9, n, 20, align="middle", weight=720)
        t(x, bottom+25, k, 21, align="middle")
    t(x0 + usable/2, bottom+57, "类别编号", 20, align="middle")
    ET.indent(svg)
    OUT.write_text(ET.tostring(svg, encoding="unicode") + "\n", encoding="utf-8")
    return rows


if __name__ == "__main__":
    print(build())
