# -*- coding: utf-8 -*-
"""PDF 课件页渲染与速览工具。

设计目标：**跨 Agent 可用**——不绑定任何特定平台的 CLI。
渲染后端按可用性自动选择：PyMuPDF → poppler(pdftoppm) → workbuddy-pdf。

子命令：
  render   PDF 逐页渲染成 PNG（自动处理中文路径、损坏 PDF、后端降级）
  sheet    把一段页码拼成联系表（默认 8×6=48 页/张），用于快速扫一遍找代码页
  zoom     把指定几页放大成 2×2，用于逐字转录

依赖：Pillow（必需）；PyMuPDF 或 poppler 或 workbuddy-pdf（三选一）；
      qpdf（可选，仅用于修复渲染不完整的 PDF）。
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    sys.exit("需要 Pillow：pip install pillow")


# ═══════════════════════════ 渲染后端 ═══════════════════════════
def _count_pngs(d: Path) -> int:
    return len(list(d.glob("*.png")))


def _npages(pdf: Path) -> int:
    """读页数：优先 PyMuPDF，其次 qpdf。失败返回 0（表示未知）。"""
    try:
        import fitz  # type: ignore
        with fitz.open(pdf) as doc:
            return doc.page_count
    except Exception:
        pass
    try:
        out = subprocess.run(["qpdf", "--show-npages", str(pdf)],
                             capture_output=True, text=True, timeout=60)
        if out.returncode == 0:
            return int(out.stdout.strip())
    except Exception:
        pass
    return 0


def _render_pymupdf(pdf: Path, outdir: Path, dpi: int) -> int:
    try:
        import fitz  # type: ignore
    except ImportError:
        return 0
    try:
        with fitz.open(pdf) as doc:
            for i, page in enumerate(doc, 1):
                page.get_pixmap(dpi=dpi).save(outdir / f"page-{i:04d}.png")
    except Exception:
        return _count_pngs(outdir)
    return _count_pngs(outdir)


def _render_pdftoppm(pdf: Path, outdir: Path, dpi: int) -> int:
    if not shutil.which("pdftoppm"):
        return 0
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", str(pdf), str(outdir / "page")],
                   capture_output=True)
    return _count_pngs(outdir)


def _render_workbuddy(pdf: Path, outdir: Path, dpi: int) -> int:
    if not shutil.which("workbuddy-pdf"):
        return 0
    subprocess.run(["workbuddy-pdf", str(pdf), str(outdir), "--format", "png"],
                   capture_output=True, text=True)
    return _count_pngs(outdir)


BACKENDS = [
    ("pymupdf", _render_pymupdf),
    ("pdftoppm", _render_pdftoppm),
    ("workbuddy-pdf", _render_workbuddy),
]


def _try_backends(pdf: Path, outdir: Path, dpi: int, only: str | None) -> tuple[int, str]:
    for name, fn in BACKENDS:
        if only and name != only:
            continue
        shutil.rmtree(outdir, ignore_errors=True)
        outdir.mkdir(parents=True, exist_ok=True)
        n = fn(pdf, outdir, dpi)
        if n:
            return n, name
    return 0, "none"


def cmd_render(args) -> int:
    src = Path(args.pdf).resolve()
    if not src.exists():
        print(f"找不到文件：{src}")
        return 1
    outdir = Path(args.outdir).resolve()
    expected = _npages(src)
    print(f"源文件 {src.name}｜{expected or '未知'} 页｜dpi={args.dpi}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # 坑 1：部分 CLI 读不了中文/空格路径 → 先复制成 ASCII 文件名
        work = tmp / "input.pdf"
        shutil.copy2(src, work)

        got, backend = _try_backends(work, outdir, args.dpi, args.backend)
        if got and (not expected or got >= expected):
            print(f"✓ {backend} 渲染完成：{got} 页 → {outdir}")
            return 0

        print(f"⚠ {backend} 只渲染出 {got}/{expected} 页，尝试用 qpdf 重写后重试")
        fixed = tmp / "fixed.pdf"
        if shutil.which("qpdf"):
            subprocess.run(["qpdf", "--decode-level=all", "--object-streams=disable",
                            str(work), str(fixed)], capture_output=True, text=True)
        if not fixed.exists():
            print("qpdf 不可用或重写失败；请手动修复 PDF 或改用 --backend")
            return 1
        got, backend = _try_backends(fixed, outdir, args.dpi, args.backend)
        ok = (not expected) or got >= expected
        print(("✓ 重写后渲染完成：" if ok else "⚠ 仍不完整：") + f"{got}/{expected} 页 → {outdir}")
        return 0 if ok else 1


# ═══════════════════════════ 拼版 ═══════════════════════════
def _page_files(pages_dir: Path) -> list[Path]:
    return sorted(pages_dir.glob("*.png"))


def _page_no(path: Path) -> str:
    m = re.search(r"(\d+)", path.stem)
    return str(int(m.group(1))) if m else path.stem


def _compose(items, out: Path, cols: int, thumb_w: int) -> None:
    w0, h0 = Image.open(items[0][1]).size
    th = int(thumb_w * h0 / w0)
    rows = (len(items) + cols - 1) // cols
    pad, lh = 4, 14
    sheet = Image.new("RGB", (cols * (thumb_w + pad) + pad, rows * (th + lh + pad) + pad), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (label, f) in enumerate(items):
        r, c = divmod(i, cols)
        x = pad + c * (thumb_w + pad)
        y = pad + r * (th + lh + pad)
        sheet.paste(Image.open(f).convert("RGB").resize((thumb_w, th)), (x, y + lh))
        draw.text((x + 2, y + 1), label, fill="black")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"✓ {out}（{len(items)} 页，{cols} 列）")


def cmd_sheet(args) -> int:
    files = _page_files(Path(args.pages_dir))
    if not files:
        print("目录里没有 PNG")
        return 1
    lo, hi = args.start or 1, args.end or len(files)
    batch = files[lo - 1:hi]
    if not batch:
        print("页码范围为空")
        return 1
    _compose([(f"p{_page_no(f)}", f) for f in batch], Path(args.out), args.cols, args.thumb)
    return 0


def cmd_zoom(args) -> int:
    files = _page_files(Path(args.pages_dir))
    if not files:
        print("目录里没有 PNG")
        return 1
    items = []
    for p in [int(x) for x in args.pages.split(",") if x.strip()]:
        if 1 <= p <= len(files):
            items.append((f"p{p}", files[p - 1]))
        else:
            print(f"跳过超范围页码 {p}")
    if not items:
        return 1
    _compose(items, Path(args.out), 2, args.thumb)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="PDF 课件页渲染与速览（跨平台）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render", help="PDF → 逐页 PNG")
    r.add_argument("pdf")
    r.add_argument("outdir")
    r.add_argument("--dpi", type=int, default=110, help="默认 110，够看清代码又不占空间")
    r.add_argument("--backend", choices=[b[0] for b in BACKENDS], default=None,
                   help="强制指定后端，默认按可用性自动选择")
    r.set_defaults(func=cmd_render)

    s = sub.add_parser("sheet", help="拼联系表")
    s.add_argument("pages_dir")
    s.add_argument("out")
    s.add_argument("--from", dest="start", type=int, default=1)
    s.add_argument("--to", dest="end", type=int, default=0)
    s.add_argument("--cols", type=int, default=8)
    s.add_argument("--thumb", type=int, default=190)
    s.set_defaults(func=cmd_sheet)

    z = sub.add_parser("zoom", help="指定页放大成 2×2")
    z.add_argument("pages_dir")
    z.add_argument("out")
    z.add_argument("--pages", required=True, help="如 196,226,243,229")
    z.add_argument("--thumb", type=int, default=660)
    z.set_defaults(func=cmd_zoom)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
