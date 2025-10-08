#!/usr/bin/env python3
"""
copy_screenshots.py

用法示例:
  python copy_screenshots.py -l screenshots_list.txt -s /path/to/Screenshots -d /path/to/Output
  python copy_screenshots.py -l screenshots.json -s /Screenshots -d /Out --mode basename --overwrite

功能:
 - 支持读取 txt (每行一个) 或 json (数组) 列表
 - 支持 exact (按路径/绝对路径) 或 basename (按文件名在 screenshots folder 递归查找) 模式
 - 自动创建输出目录
 - 智能处理列表中没有扩展名（仅 hash 或 id）的项：会尝试按 stem 精确匹配或前缀匹配，并在多重匹配时选择最合适的文件
"""

import argparse
from pathlib import Path
import json
import shutil
import sys
import fnmatch

# 常见扩展名列表（用于尝试）
DEFAULT_EXTS = [
    ".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp",
    ".tif", ".tiff", ".heic", ".ico", ".svg"
]

def read_list(path: Path):
    if not path.exists():
        raise FileNotFoundError(str(path))
    if path.suffix.lower() == '.json':
        return json.loads(path.read_text(encoding='utf-8'))
    # else treat as text
    lines = [l.strip() for l in path.read_text(encoding='utf-8').splitlines()]
    return [l for l in lines if l]

def find_by_basename(screenshots_root: Path, basename: str):
    """
    递归查找与 basename 相关的文件。
    如果 basename 包含扩展名，直接按名字匹配；否则按 stem 精确或前缀匹配。
    返回匹配的 Path 列表（可能为空）。
    """
    results = []

    # 如果 basename 有扩展名 -> 直接 rglob 匹配完整文件名
    p = Path(basename)
    if p.suffix:
        # 直接按完整文件名查找
        for f in screenshots_root.rglob(p.name):
            if f.is_file():
                results.append(f)
        return results

    # basename 没有扩展名（如 hash）：
    # 1) 优先匹配 stem 等于 basename 的文件
    for f in screenshots_root.rglob('*'):
        if not f.is_file():
            continue
        try:
            if f.stem == basename:
                results.append(f)
        except Exception:
            continue
    if results:
        return results

    # 2) 匹配以 basename 开头的文件名（例如 hash + ".png" 或 hash + "_1.png"）
    for f in screenshots_root.rglob('*'):
        if not f.is_file():
            continue
        try:
            if f.name.startswith(basename):
                results.append(f)
        except Exception:
            continue
    if results:
        return results

    # 3) 作为兜底：尝试在根目录下直接拼接常见扩展名（加速路径存在时）
    for ext in DEFAULT_EXTS:
        cand = screenshots_root / f"{basename}{ext}"
        if cand.exists() and cand.is_file():
            results.append(cand)
    return results

def find_best_match(matches):
    """
    从多个匹配中选择最佳文件：
     - 首选：stem 与查询完全相等（如果存在多个，选最近修改时间）
     - 否则：选最近修改时间的文件
    """
    if not matches:
        return None
    if len(matches) == 1:
        return matches[0]

    # group where stem == stem_of_query
    # we'll compute stem of query from first match's stem? Instead, caller should ensure
    # But we can still prefer exact-stem matches among the matches.
    # Find any matches where other files have same stem as the earliest match's stem? Better: compute stems and prefer ones that are exact duplicates among stems.
    # Simpler: prefer files where there is no extra suffix after stem matching pattern '^[a-f0-9]{...}'? That's heuristic.
    # Practical approach: prefer files whose stem length equals the shortest stem length among matches (likely exact hash), then pick newest.
    try:
        stems = [m.stem for m in matches]
        min_len = min(len(s) for s in stems)
        candidates = [m for m in matches if len(m.stem) == min_len]
        if candidates:
            # choose most recently modified among candidates
            candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            return candidates[0]
    except Exception:
        pass

    # fallback: choose most recently modified file
    matches.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return matches[0]

def copy_file(src: Path, dst_dir: Path, overwrite=False):
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / src.name
    if dst.exists() and not overwrite:
        return 'exists', dst
    shutil.copy2(str(src), str(dst))
    return 'copied', dst

def handle_exact_item(raw, screenshots_root: Path, dest_root: Path, overwrite=False):
    """
    处理 exact 模式下的单条 raw 项。
    raw 可能是:
      - 绝对路径（有或无扩展名）
      - 相对路径（有或无扩展名）
      - 仅文件名或仅 hash（无扩展名）
    返回元组 (status, message) 用于日志。
    """
    candidate = Path(raw)
    matches = []

    # 如果 candidate 有扩展名并且是绝对路径或相对路径存在 -> 直接使用
    if candidate.suffix:
        # 如果绝对路径且存在
        if candidate.is_absolute():
            if candidate.exists() and candidate.is_file():
                matches = [candidate]
        else:
            # 尝试相对于 screenshots_root
            cand = screenshots_root / candidate
            if cand.exists() and cand.is_file():
                matches = [cand]

        # 如果没有找到，再尝试在 screenshots_root 中按名字搜索
        if not matches:
            for f in screenshots_root.rglob(candidate.name):
                if f.is_file():
                    matches.append(f)
    else:
        # candidate 无扩展名（很可能是 hash）
        # 1) 如果是绝对路径 (无扩展) -> 尝试直接存在（少见）
        if candidate.is_absolute():
            if candidate.exists() and candidate.is_file():
                matches = [candidate]
        # 2) 尝试相对于 screenshots_root + candidate (as path possibly with subdirs)
        rel_try = screenshots_root / candidate
        if rel_try.exists() and rel_try.is_file():
            matches = [rel_try]

        # 3) 使用 find_by_basename 进行智能匹配
        if not matches:
            matches = find_by_basename(screenshots_root, candidate.name)

    if not matches:
        return 'not_found', raw

    if len(matches) == 1:
        src = matches[0]
    else:
        src = find_best_match(matches)

    status, dst = copy_file(src, dest_root, overwrite=overwrite)
    return status, f"{raw} -> {src} -> {dst}"

def handle_basename_item(raw, screenshots_root: Path, dest_root: Path, overwrite=False):
    """
    处理 basename 模式单条 raw 项。
    raw 可能是带扩展名的文件名，也可能只有 hash（无扩展名）。
    """
    p = Path(raw)
    matches = []

    if p.suffix:
        # 找完整文件名
        for f in screenshots_root.rglob(p.name):
            if f.is_file():
                matches.append(f)
    else:
        # 无扩展名：先找 stem 精确匹配，再找前缀匹配
        for f in screenshots_root.rglob('*'):
            if not f.is_file():
                continue
            try:
                if f.stem == p.name:
                    matches.append(f)
            except Exception:
                continue
        if not matches:
            # 前缀匹配
            for f in screenshots_root.rglob('*'):
                if not f.is_file():
                    continue
                try:
                    if f.name.startswith(p.name):
                        matches.append(f)
                except Exception:
                    continue

    if not matches:
        return 'not_found', raw

    if len(matches) == 1:
        src = matches[0]
    else:
        src = find_best_match(matches)

    status, dst = copy_file(src, dest_root, overwrite=overwrite)
    return status, f"{raw} -> {src} -> {dst}"

def main():
    p = argparse.ArgumentParser(description="Copy screenshots listed in list file from screenshot folder to output folder.")
    p.add_argument('-l', '--list', required=True, type=Path, help='由 extract_screenshots.py 生成的列表文件 (txt 或 json)')
    p.add_argument('-s', '--screenshots', required=True, type=Path, help='Screenshot folder (根目录)')
    p.add_argument('-d', '--dest', required=True, type=Path, help='Output folder')
    p.add_argument('--mode', choices=['exact', 'basename'], default='exact', help='查找模式: exact 或 basename')
    p.add_argument('--overwrite', action='store_true', help='如果目标已存在，是否覆盖')
    args = p.parse_args()

    try:
        items = read_list(args.list)
    except Exception as e:
        print(f"无法读取列表文件: {e}", file=sys.stderr)
        sys.exit(1)

    screenshots_root = args.screenshots
    dest_root = args.dest
    if not screenshots_root.exists():
        print(f"Screenshots folder 不存在: {screenshots_root}", file=sys.stderr)
        sys.exit(1)

    summary = {'copied': 0, 'skipped_exists': 0, 'not_found': 0, 'multiple_matches': 0}
    for raw in items:
        raw = raw.strip()
        if not raw:
            continue

        if args.mode == 'exact':
            # exact 模式下会智能处理无扩展名项目（hash）
            status, info = handle_exact_item(raw, screenshots_root, dest_root, overwrite=args.overwrite)
        else:
            status, info = handle_basename_item(raw, screenshots_root, dest_root, overwrite=args.overwrite)

        if status == 'copied':
            summary['copied'] += 1
            print(f"[OK] {info}")
        elif status == 'exists':
            summary['skipped_exists'] += 1
            print(f"[EXISTS] {info}")
        elif status == 'not_found':
            summary['not_found'] += 1
            print(f"[MISSING] {info}")
        else:
            # 其他可能的状态
            print(f"[{status.upper()}] {info}")

    print("\n=== Summary ===")
    print(f"Copied: {summary['copied']}")
    print(f"Skipped (exists): {summary['skipped_exists']}")
    print(f"Not found: {summary['not_found']}")
    print(f"Multiple matches (handled): {summary['multiple_matches']}")

if __name__ == '__main__':
    main()
