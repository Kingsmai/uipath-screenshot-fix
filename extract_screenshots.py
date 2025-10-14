#!/usr/bin/env python3
"""
extract_screenshots.py

用法示例:
  python extract_screenshots.py -i /path/to/input.xaml -o screenshots_list.txt
  python extract_screenshots.py -i /path/to/xaml_folder -r -o screenshots.json --format json

功能:
 - 支持单个 XAML 文件或目录（-r 递归查找 .xaml）
 - 从所有元素的属性中查找属性名为 InformativeScreenshot（忽略 namespace）
 - 去重并保持出现顺序
 - 输出为文本 (每行一个) 或 JSON (数组)
"""

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
import json
import sys

def local_name(attr_key: str) -> str:
    # attr_key 可能为 '{namespace}LocalName' 或 'LocalName'
    if '}' in attr_key:
        return attr_key.split('}', 1)[1]
    return attr_key

def extract_from_file(xaml_path: Path):
    values = []
    seen = set()
    # 使用 iterparse 避免一次性载入巨大 XAML
    for event, elem in ET.iterparse(str(xaml_path), events=('start',)):
        for k, v in elem.attrib.items():
            if local_name(k) == 'InformativeScreenshot':
                if v not in seen:
                    seen.add(v)
                    values.append(v)
        # optional: clear element to save memory
        elem.clear()
    return values

def gather_input_paths(path: Path, recursive=False):
    if path.is_file():
        return [path]
    if path.is_dir():
        if recursive:
            return list(path.rglob('*.xaml'))
        else:
            return list(path.glob('*.xaml'))
    return []

def main():
    p = argparse.ArgumentParser(description="Extract InformativeScreenshot attribute values from XAML(s).")
    p.add_argument('-i', '--input', required=True, type=Path, help='输入 XAML 文件或目录')
    p.add_argument('-r', '--recursive', action='store_true', help='如果输入是目录，是否递归查找 .xaml')
    p.add_argument('-o', '--output', default=Path('screenshots_list.txt'), type=Path, help='输出文件 (txt 或 json)')
    p.add_argument('--format', choices=['txt', 'json'], default=None, help='显式指定输出格式 (优先于后缀)')
    args = p.parse_args()

    inputs = gather_input_paths(args.input, args.recursive)
    if not inputs:
        print(f"未找到任何 XAML: {args.input}", file=sys.stderr)
        sys.exit(1)

    all_vals = []
    seen = set()
    for xaml_file in inputs:
        vals = extract_from_file(xaml_file)
        for v in vals:
            if v not in seen:
                seen.add(v)
                all_vals.append(v)

    outpath = args.output
    fmt = args.format or ('json' if outpath.suffix.lower() == '.json' else 'txt')
    if fmt == 'json':
        outpath.write_text(json.dumps(all_vals, ensure_ascii=False, indent=2))
    else:
        outpath.write_text("\n".join(all_vals))
    print(f"提取完成: {len(all_vals)} 条记录 -> {outpath}")

if __name__ == '__main__':
    main()
