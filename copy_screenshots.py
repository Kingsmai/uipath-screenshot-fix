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
 - 提供日志：成功/重复/缺失
"""

import argparse
from pathlib import Path
import json
import shutil
import sys

def read_list(path: Path):
    if not path.exists():
        raise FileNotFoundError(str(path))
    if path.suffix.lower() == '.json':
        return json.loads(path.read_text(encoding='utf-8'))
    # else treat as text
    lines = [l.strip() for l in path.read_text(encoding='utf-8').splitlines()]
    return [l for l in lines if l]

def find_by_basename(screenshots_root: Path, basename: str):
    # 返回所有匹配的 Path（递归）
    return list(screenshots_root.rglob(basename))

def copy_file(src: Path, dst_dir: Path, overwrite=False):
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / src.name
    if dst.exists() and not overwrite:
        return 'exists', dst
    shutil.copy2(str(src), str(dst))
    return 'copied', dst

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
        if args.mode == 'exact':
            candidate = Path(raw)
            # 如果是相对路径，尝试相对于 screenshots_root
            if not candidate.is_absolute():
                candidate = screenshots_root / candidate
            if candidate.exists() and candidate.is_file():
                status, dst = copy_file(candidate, dest_root, overwrite=args.overwrite)
                if status == 'copied':
                    summary['copied'] += 1
                else:
                    summary['skipped_exists'] += 1
                print(f"[OK] {candidate} -> {dst}")
            else:
                summary['not_found'] += 1
                print(f"[MISSING] {raw}")
        else:  # basename 模式
            name = Path(raw).name
            matches = find_by_basename(screenshots_root, name)
            if not matches:
                summary['not_found'] += 1
                print(f"[MISSING] {name}")
            elif len(matches) == 1:
                status, dst = copy_file(matches[0], dest_root, overwrite=args.overwrite)
                if status == 'copied':
                    summary['copied'] += 1
                else:
                    summary['skipped_exists'] += 1
                print(f"[OK] {matches[0]} -> {dst}")
            else:
                # 多重匹配：默认选择第一个，但记录并提示（你可以改成按最短路径/最近修改时间等策略）
                summary['multiple_matches'] += 1
                chosen = matches[0]
                status, dst = copy_file(chosen, dest_root, overwrite=args.overwrite)
                if status == 'copied':
                    summary['copied'] += 1
                else:
                    summary['skipped_exists'] += 1
                print(f"[MULTI-FOUND] chose {chosen} for {name} (total {len(matches)}) -> {dst}")

    print("\n=== Summary ===")
    print(f"Copied: {summary['copied']}")
    print(f"Skipped (exists): {summary['skipped_exists']}")
    print(f"Not found: {summary['not_found']}")
    print(f"Multiple matches (handled): {summary['multiple_matches']}")

if __name__ == '__main__':
    main()
