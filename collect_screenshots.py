#!/usr/bin/env python3
"""
collect_screenshots.py

从指定的根目录递归查找所有名为 ".screenshots" 的目录（不区分大小写），
然后将这些目录下（包含子目录）的图片文件复制到目标目录。

示例:
  python collect_screenshots.py --src "D:/RPA process" --dst "D:/UiPath Screenshot Fix/Screenshots"

主要选项:
  --mode {flatten,mirror}   flatten: 所有文件扁平拷贝到目标目录（默认）
                           mirror: 保留源相对路径（相对于 src 根）
  --overwrite               如果目标已存在，直接覆盖
  --dedupe                  根据文件内容哈希去重（相同内容只拷贝一次）
  --exts                    以逗号分隔的扩展名列表（默认包括常见图片格式）
  --simulate                仅打印将要执行的操作，不实际拷贝（dry-run）
"""

import argparse
from pathlib import Path
import shutil
import hashlib
import os
import sys

DEFAULT_EXTS = [
    ".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp",
    ".tif", ".tiff", ".heic", ".ico", ".svg"
]

def is_screenshots_dir(dirname: str) -> bool:
    return dirname.lower() == ".screenshots"

def compute_sha256(path: Path, chunk_size=8192):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()

def make_unique_target(dst_dir: Path, name: str):
    """
    如果 dst_dir/name 存在，则在文件名后加上 _1 _2 ... 直到不冲突
    返回完整目标 Path
    """
    candidate = dst_dir / name
    if not candidate.exists():
        return candidate
    stem = Path(name).stem
    suffix = Path(name).suffix
    i = 1
    while True:
        new_name = f"{stem}_{i}{suffix}"
        candidate = dst_dir / new_name
        if not candidate.exists():
            return candidate
        i += 1

def collect_and_copy(src_root: Path, dst_root: Path, exts, mode="flatten",
                     overwrite=False, dedupe=False, simulate=False):
    exts = {e.lower() if e.startswith('.') else f".{e.lower()}" for e in exts}
    dst_root.mkdir(parents=True, exist_ok=True)

    copied = 0
    skipped_exists = 0
    not_image = 0
    duplicates = 0
    total_found = 0

    seen_hashes = set()
    # Walk the tree
    for dirpath, dirnames, filenames in os.walk(src_root):
        cur_dir = Path(dirpath)
        if is_screenshots_dir(cur_dir.name):
            # process this folder and its subfolders to find images
            for root2, _, files2 in os.walk(cur_dir):
                for fn in files2:
                    total_found += 1
                    p = Path(root2) / fn
                    if p.suffix.lower() not in exts:
                        not_image += 1
                        continue

                    # Dedup by hash if requested
                    h = None
                    if dedupe:
                        try:
                            h = compute_sha256(p)
                        except Exception as e:
                            print(f"[WARN] 无法读取文件哈希: {p} -> {e}", file=sys.stderr)
                            h = None
                        if h and h in seen_hashes:
                            duplicates += 1
                            print(f"[DUP] skip duplicate by hash: {p}")
                            continue

                    # Determine destination path
                    if mode == "mirror":
                        try:
                            rel = p.relative_to(src_root)
                        except Exception:
                            rel = p.relative_to(cur_dir.parent)
                        target = dst_root / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        if target.exists() and not overwrite:
                            target = make_unique_target(target.parent, target.name)
                    else:  # flatten
                        target = dst_root / p.name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        if target.exists() and not overwrite:
                            target = make_unique_target(target.parent, target.name)

                    if simulate:
                        print(f"[SIM] {p} -> {target}")
                    else:
                        try:
                            shutil.copy2(p, target)
                        except Exception as e:
                            print(f"[ERROR] 复制失败: {p} -> {target} ; {e}", file=sys.stderr)
                            continue

                    if dedupe and h:
                        seen_hashes.add(h)
                    copied += 1
                    print(f"[OK] {p} -> {target}")

    print("\n=== Summary ===")
    print(f"Found items in .screenshots trees: {total_found}")
    print(f"Copied: {copied}")
    print(f"Duplicates skipped (by hash): {duplicates}")
    print(f"Non-image files skipped (by ext): {not_image}")
    print(f"Skipped due to existing (not overwritten): {skipped_exists}")

def parse_args():
    p = argparse.ArgumentParser(description="Collect images under all .screenshots folders and copy to destination.")
    p.add_argument('--src', '-s', required=True, type=Path, help='源根目录（递归查找 .screenshots）')
    p.add_argument('--dst', '-d', required=True, type=Path, help='拷贝到的目标目录')
    p.add_argument('--mode', choices=['flatten', 'mirror'], default='flatten',
                   help='flatten: 所有文件扁平拷贝到目标目录（默认）; '
                        'mirror: 保留相对路径（相对于 src）')
    p.add_argument('--exts', type=str, default=",".join(DEFAULT_EXTS),
                   help=f'允许的图片扩展名，逗号分隔（默认: {",".join(DEFAULT_EXTS)})')
    p.add_argument('--overwrite', action='store_true', help='如果目标存在则覆盖')
    p.add_argument('--dedupe', action='store_true', help='按内容哈希去重（相同文件只拷贝一次）')
    p.add_argument('--simulate', action='store_true', help='模拟运行（打印计划但不实际复制）')
    return p.parse_args()

if __name__ == "__main__":
    args = parse_args()
    src = args.src.expanduser().resolve()
    dst = args.dst.expanduser().resolve()

    if not src.exists() or not src.is_dir():
        print(f"源目录不存在或不是目录: {src}", file=sys.stderr)
        sys.exit(1)

    exts = [e.strip() for e in args.exts.split(",") if e.strip()]
    collect_and_copy(src, dst, exts, mode=args.mode,
                     overwrite=args.overwrite, dedupe=args.dedupe, simulate=args.simulate)
