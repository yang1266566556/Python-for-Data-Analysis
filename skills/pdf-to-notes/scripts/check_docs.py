# -*- coding: utf-8 -*-
"""
文档一致性检查（仅标准库，无需额外依赖）。

检查 docs/ 下所有 Markdown：
  1. 相对链接与图片路径是否存在；
  2. 页内锚点（#xxx）是否能在目标文件中找到对应标题；
  3. 目录块（以 "- [" 开头的连续列表）中的锚点是否有效。

用法：
    python docs/tools/check_docs.py                  # 默认检查 docs/
    python docs/tools/check_docs.py --verbose        # 同时打印每个文件的链接数
    python docs/tools/check_docs.py --path README.md # 检查指定文件或目录

退出码：0 = 全部通过；1 = 存在问题。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

DOCS_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = DOCS_ROOT.parent
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")


def slugify(text: str) -> str:
    """近似 GitHub 的标题锚点规则：小写、去掉标点、空格转连字符，保留中日韩字符。"""
    s = text.strip().lower()
    s = re.sub(r"`([^`]*)`", r"\1", s)          # 去掉行内代码反引号
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)  # 链接只留文字
    s = re.sub(r"[*_~]{1,3}", "", s)            # 去掉强调符号
    s = "".join(ch for ch in s if ch.isalnum() or ch in " -_")
    return s.replace(" ", "-")


def collect_headings(path: Path) -> set[str]:
    slugs: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        m = HEADING_RE.match(line)
        if m:
            slugs.add(slugify(m.group(2)))
    return slugs


def display(path: Path) -> str:
    for base in (PROJECT_ROOT, DOCS_ROOT):
        try:
            return str(path.relative_to(base))
        except ValueError:
            continue
    return str(path)


def check_file(path: Path, verbose: bool) -> list[str]:
    problems: list[str] = []
    text = path.read_text(encoding="utf-8")
    own_headings = collect_headings(path)

    for raw in LINK_RE.findall(text):
        target = raw.strip()
        if target.startswith(("http://", "https://", "mailto:")):
            continue

        if target.startswith("#"):
            anchor = target[1:]
            if anchor and anchor not in own_headings:
                problems.append(f"{display(path)}: 页内锚点失效 #{anchor}")
            continue

        file_part, _, anchor = target.partition("#")
        file_part = file_part.replace("\\", "/")
        resolved = (path.parent / file_part).resolve()
        if not resolved.exists():
            problems.append(f"{display(path)}: 目标不存在 → {target}")
            continue
        if anchor and resolved.suffix.lower() == ".md":
            if anchor not in collect_headings(resolved):
                problems.append(f"{display(path)}: 跨文件锚点失效 → {target}")

    if verbose:
        n = len(LINK_RE.findall(text))
        print(f"  {display(path)}：{n} 个链接，{len(own_headings)} 个标题")
    return problems


def main() -> int:
    verbose = "--verbose" in sys.argv
    target = DOCS_ROOT
    if "--path" in sys.argv:
        idx = sys.argv.index("--path")
        if idx + 1 >= len(sys.argv):
            print("--path 需要一个文件或目录参数")
            return 1
        target = Path(sys.argv[idx + 1]).resolve()

    if not target.exists():
        print(f"路径不存在：{target}")
        return 1
    md_files = [target] if target.is_file() else sorted(target.rglob("*.md"))
    if not md_files:
        print("未找到任何 Markdown 文件")
        return 1

    print(f"检查范围：{display(target)}（{len(md_files)} 个 Markdown 文件）")
    all_problems: list[str] = []
    for md in md_files:
        all_problems.extend(check_file(md, verbose))

    if all_problems:
        print(f"\n发现 {len(all_problems)} 处问题：")
        for p in all_problems:
            print("  ✗", p)
        return 1

    print("\n✓ 全部链接与锚点检查通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
