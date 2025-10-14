# uipath-screenshot-fix 📸

[English](./README.md) · 中文

## 简介

本仓库包含一组命令行 Python 脚本，用于从 UiPath / RPA 项目中提取与收集截图文件，解决因迁移或复制流程导致的图片丢失问题。脚本均为单文件、仅依赖 Python 标准库，可直接运行。

## 包含文件

- `extract_screenshots.py` — 从 XML/XAML 提取 `InformativeScreenshot` 属性值，输出为 txt 或 json 列表。
- `copy_screenshots.py` — 根据列表在截图仓库中查找并拷贝对应图片到目标目录（支持 exact / basename 模式）。
- `collect_screenshots.py` — 递归查找源目录下所有名为 `.screenshots` 的目录，并将其中图片收集到目标目录（支持 flatten / mirror、去重、dry-run）。
- `.gitignore`、`.python-version`、`pyproject.toml`、`README.md`（本文件）。

## 要求

- Python 3.13 及以上（见 `pyproject.toml`）。
- 无外部依赖，仅使用标准库。

---

# 快速开始

将脚本下载到本地并使用 Python 运行。Windows 路径中包含空格请使用引号；为避免字符串转义问题，命令行中建议使用正斜杠 `/` 或双反斜杠 `\\`。

---

# 脚本说明与用法

## 1. `extract_screenshots.py`

**用途** ：从单个 XAML 或目录（可递归）中提取所有属性名为 `InformativeScreenshot` 的属性值，去重并按出现顺序输出。

**用法** ：

```bash
python extract_screenshots.py -i <input_path> -o <output_file>
```

**参数** ：

- `-i, --input`：输入 XAML 文件或目录（必需）。
- `-r, --recursive`：若输入为目录，则递归查找 `.xaml` 文件。
- `-o, --output`：输出文件路径，后缀为 `.json` 时输出 JSON 数组；否则输出为每行一条的 txt（默认 `screenshots_list.txt`）。
- `--format {txt,json}`：显式指定输出格式（覆盖后缀判断）。

**示例** ：

```bash
python extract_screenshots.py -i "D:/project/flows" -r -o screenshots_list.json --format json
```

---

## 2. `copy_screenshots.py`

**用途** ：读取由 `extract_screenshots.py` 生成的列表，依据列表在截图根目录中查找并拷贝对应文件到目标目录。

**用法** ：

```bash
python copy_screenshots.py -l <list_file> -s <screenshots_root> -d <dest_dir> [--mode exact|basename] [--overwrite]
```

**参数** ：

- `-l, --list`：由 `extract_screenshots.py` 生成的列表文件（txt 或 json）（必需）。
- `-s, --screenshots`：截图根目录（必需）。
- `-d, --dest`：目标输出目录（必需）。
- `--mode`：`exact`（默认）或 `basename`（只按文件名匹配）。
- `--overwrite`：如果目标文件已存在则覆盖。

**行为说明** ：

- `exact`：若列表项为相对路径，则相对于 `--screenshots` 根目录查找；若为绝对路径则直接使用。
- `basename`：仅使用文件名进行递归匹配（可能出现多重匹配，脚本会记录并以第一个匹配为准）。

**示例** ：

```bash
python copy_screenshots.py -l screenshots_list.txt -s "D:/ScreenshotsRepo" -d "D:/Output" --mode basename
```

---

## 3. `collect_screenshots.py`

**用途** ：在指定源根目录下递归查找所有名为 `.screenshots` 的目录（不区分大小写），并将这些目录下的图片文件复制到目标目录。支持扁平化（默认）或保留相对路径（mirror）、按内容去重、模拟运行等选项。

**用法** ：

```bash
python collect_screenshots.py --src <src_root> --dst <dest_dir> [--mode flatten|mirror] [--overwrite] [--dedupe] [--simulate] [--exts <ext_list>]
```

**参数** ：

- `--src, -s`：源根目录（必需）。
- `--dst, -d`：目标目录（必需）。
- `--mode`：`flatten`（默认，所有图片扁平放入目标）或 `mirror`（保留相对于 `--src` 的路径）。
- `--overwrite`：覆盖目标已存在的文件。
- `--dedupe`：按文件内容（SHA-256）去重。
- `--simulate`：模拟运行，仅打印将要进行的操作（不实际复制）。
- `--exts`：以逗号分隔的允许扩展名列表，默认包含常见图片格式。

**示例** ：

```bash
python collect_screenshots.py -s "D:/RPA process" -d "D:/UiPath Screenshot Fix/Screenshots" --mode mirror --dedupe
```

---

# 常见问题（故障排查）

## Unicode 转义错误

**错误信息** ：

```
SyntaxError: (unicode error) 'unicodeescape' codec can't decode bytes in position ...: truncated \UXXXXXXXX escape
```

**原因** ：脚本中出现未转义的反斜杠序列（例如 docstring 或字符串包含 `D:\...`），Python 将 `\U` 视作 Unicode 转义但后续不是合法代码点。

**解决办法（可直接应用）** ：

- 命令行中使用正斜杠 `/`：例如 `D:/UiPath Screenshot Fix/Screenshots`；或
- 使用双反斜杠 `\\`：例如 `D:\UiPath Screenshot Fix\Screenshots`；或
- 在脚本内将示例路径替换为正斜杠或使用原始字符串 `r"""..."""`（仓库脚本已将示例路径改为正斜杠以规避该问题）。

---

# 许可

见 `LICENSE` 文件查看许可证。本项目使用 MIT License 作为分发许可。

---

# 版本信息

- 当前版本：`0.1.0`（见 `pyproject.toml`）。

---

> 文件内所有脚本为独立可执行的 Python 文件，使用时请确保 Python 版本满足要求并对命令行参数按需调整。
