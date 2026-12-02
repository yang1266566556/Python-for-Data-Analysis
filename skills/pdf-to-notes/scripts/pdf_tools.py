# -*- coding: utf-8 -*-
"""PDF 通用处理工具：文字抽取、页渲染、速览拼版。

设计目标：**跨 Agent 可用**——不绑定任何特定平台的 CLI。
- 文字后端：PyMuPDF → poppler(pdftotext) → workbuddy-pdf
- 渲染后端：PyMuPDF → poppler(pdftoppm) → workbuddy-pdf

子命令：
  probe  先判断 PDF 类型：文字型 / 混合 / 图片型，并给出下一步建议
  text   逐页抽取文字，输出 page-XXXX.txt 与 all.md（带页码标记）
  render 逐页渲染 PNG（自动处理中文路径、损坏 PDF、后端降级）
  sheet  把一段页码拼成联系表（默认 8×6=48 页/张）
  zoom   把指定几页放大成 2×2，用于逐字转录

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


# ═══════════════════════════ 通用 ═══════════════════════════
def _load_fitz():
    """PyMuPDF 2.x 推荐 `import pymupdf`，旧版只有 `fitz`。两者都兼容。"""
    try:
        import pymupdf as fitz  # type: ignore
        return fitz
    except ImportError:
        try:
            import fitz  # type: ignore
            return fitz
        except ImportError:
            return None

def _npages(pdf: Path) -> int:
    """读页数：优先 PyMuPDF，其次 qpdf。失败返回 0（表示未知）。"""
    fitz = _load_fitz()
    if fitz is not None:
        try:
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


def _ascii_copy(src: Path, tmp: Path) -> Path:
    """坑 1：部分 CLI 读不了中文/空格路径 → 复制成 ASCII 文件名。"""
    work = tmp / "input.pdf"
    shutil.copy2(src, work)
    return work


# ═══════════════════════════ 文字抽取 ═══════════════════════════
def _split_pages(s: str) -> list[str]:
    return s.split("\f")


def _text_pymupdf(pdf: Path, tmp: Path) -> list[str] | None:
    fitz = _load_fitz()
    if fitz is None:
        return None
    try:
        with fitz.open(pdf) as doc:
            return [page.get_text("text") for page in doc]
    except Exception:
        return None


def _text_pdftotext(pdf: Path, tmp: Path) -> list[str] | None:
    if not shutil.which("pdftotext"):
        return None
    out = tmp / "t.txt"
    subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), str(out)],
                   capture_output=True)
    if not out.exists():
        return None
    return _split_pages(out.read_text(encoding="utf-8", errors="replace"))


def _text_workbuddy(pdf: Path, tmp: Path) -> list[str] | None:
    if not shutil.which("workbuddy-pdf"):
        return None
    out = tmp / "t.txt"
    subprocess.run(["workbuddy-pdf", str(pdf), str(out), "--format", "txt"],
                   capture_output=True, text=True)
    if not out.exists():
        return None
    return _split_pages(out.read_text(encoding="utf-8", errors="replace"))


TEXT_BACKENDS = [
    ("pymupdf", _text_pymupdf),
    ("pdftotext", _text_pdftotext),
    ("workbuddy-pdf", _text_workbuddy),
]


def _run_text(pdf: Path, tmp: Path, only: str | None) -> tuple[list[str], str]:
    for name, fn in TEXT_BACKENDS:
        if only and name != only:
            continue
        pages = fn(pdf, tmp)
        if pages and any(p.strip() for p in pages):
            return pages, name
    return [], "none"


def _extract_text(pdf: Path, only: str | None = None) -> tuple[list[str], str]:
    """抽取文字。全部后端失败时，可能是 PDF 损坏 → 用 qpdf 重写后重试一次。"""
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        work = _ascii_copy(pdf, tmp)
        pages, name = _run_text(work, tmp, only)
        if pages:
            return pages, name

        fixed = tmp / "fixed.pdf"
        if shutil.which("qpdf"):
            subprocess.run(["qpdf", "--decode-level=all", "--object-streams=disable",
                            str(work), str(fixed)], capture_output=True, text=True)
            if fixed.exists():
                pages, name = _run_text(fixed, tmp, only)
                if pages:
                    return pages, name + "（qpdf 重写后）"
    return [], "none"


def cmd_text(args) -> int:
    src = Path(args.pdf).resolve()
    if not src.exists():
        print(f"找不到文件：{src}")
        return 1
    pages, backend = _extract_text(src, args.backend)
    if not pages:
        print("未取到任何文字：可能是扫描件（需 OCR）、PDF 损坏，或换 --backend 重试")
        return 1

    outdir = Path(args.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    total = 0
    for i, txt in enumerate(pages, 1):
        (outdir / f"page-{i:04d}.txt").write_text(txt, encoding="utf-8")
        total += len(txt.strip())

    # 合并版：带页码标记，便于后续引用「p12」
    with (outdir / "all.md").open("w", encoding="utf-8") as f:
        f.write(f"# {src.stem}\n\n> 共 {len(pages)} 页，文字后端：{backend}\n\n")
        for i, txt in enumerate(pages, 1):
            body = txt.strip()
            if not body:
                f.write(f"## p{i}\n\n_(无文字层)_\n\n")
                continue
            f.write(f"## p{i}\n\n```text\n{body}\n```\n\n")

    empty = sum(1 for p in pages if not p.strip())
    print(f"✓ {backend} 抽取完成：{len(pages)} 页 / {total} 字 / 空页 {empty} → {outdir}")
    print(f"  合并文件：{outdir / 'all.md'}")
    if empty:
        print(f"  提示：{empty} 页无文字层，多为图片或扫描页，需用 render 看图")
    return 0


def cmd_probe(args) -> int:
    src = Path(args.pdf).resolve()
    if not src.exists():
        print(f"找不到文件：{src}")
        return 1
    pages, backend = _extract_text(src, args.backend)
    n = _npages(src) or len(pages)
    if not pages:
        print(f"页数 {n or '未知'}｜文字后端未取到内容（已尝试 qpdf 重写）")
        print("  可能原因：① 扫描件无文字层；② PDF 损坏或加密")
        print("  下一步：先 render 渲染 1–2 页看一眼——是扫描图就走路线 B，能看清文字但抽不出则换后端")
        return 0

    lens = [len(p.strip()) for p in pages]
    empty = sum(1 for x in lens if x == 0)
    avg = sum(lens) / max(1, len(lens))
    has_text = len(lens) - empty

    if avg >= 200:
        verdict = "文字型 —— 直接 text 抽取即可，无需渲染"
    elif avg >= 50:
        verdict = "混合 —— 先 text 抽文字，空页/关键页再 render 看图"
    else:
        verdict = "图片型 —— 文字层几乎为空，必须 render + 看图（扫描件需 OCR）"

    print(f"页数 {n}｜有文字页 {has_text}｜空页 {empty}｜平均 {avg:.0f} 字/页｜后端 {backend}")
    print(f"判定：{verdict}")
    if empty and avg >= 50:
        idx = [i for i, x in enumerate(lens, 1) if x == 0][:20]
        print(f"  空页（前 20）：{idx}")
    return 0


# ═══════════════════════════ 渲染后端 ═══════════════════════════
def _count_pngs(d: Path) -> int:
    return len(list(d.glob("*.png")))


def _render_pymupdf(pdf: Path, outdir: Path, dpi: int) -> int:
    fitz = _load_fitz()
    if fitz is None:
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
        work = _ascii_copy(src, tmp)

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
    ap = argparse.ArgumentParser(description="PDF 通用处理：文字抽取 / 渲染 / 速览（跨平台）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pr = sub.add_parser("probe", help="判断 PDF 类型并给建议")
    pr.add_argument("pdf")
    pr.add_argument("--backend", choices=[b[0] for b in TEXT_BACKENDS], default=None)
    pr.set_defaults(func=cmd_probe)

    tx = sub.add_parser("text", help="逐页抽取文字")
    tx.add_argument("pdf")
    tx.add_argument("outdir")
    tx.add_argument("--backend", choices=[b[0] for b in TEXT_BACKENDS], default=None)
    tx.set_defaults(func=cmd_text)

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
