"""离线还原源码。只处理与版本清单一致的上游文件，遇到冲突则停止。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def inside(root, name):
    p = root / name
    if (not p.resolve().is_relative_to(root) or p.is_symlink()
            or any(q.is_symlink() for q in p.parents if q != root and q.is_relative_to(root))):
        raise SystemExit("路径异常，已停止 " + name)
    return p


def verify_source(target):
    files = {}
    for entry in manifest["files"]:
        name = entry["file"]
        path = inside(target, name)
        if not entry["before"]:
            if path.exists():
                raise SystemExit("已存在待新增文件，请改用干净的基线目录 " + name)
            continue
        if not path.is_file():
            raise SystemExit("缺少上游文件 " + name)
        data = path.read_bytes().replace(b"\r\n", b"\n")
        if checksum(data) != entry["before"]:
            raise SystemExit("上游文件不匹配，请检查基线版本或本地修改 " + name)
        files[name] = data
    return files


def render(files):
    """按行号从上游补回用于匹配的原始行，它们不会写入本仓库。"""
    template = (HERE / "changes.patch.in").read_bytes().replace(b"\r\n", b"\n")
    if checksum(template) != manifest["patchSha256"]:
        raise SystemExit("补丁校验失败，请重新获取本仓库。")

    def old_line(match):
        name = match.group(1).decode()
        number = int(match.group(2))
        return files[name].split(b"\n")[number - 1]

    return re.sub(rb"\{\{original:([^{}:\n]+):([0-9]+)\}\}", old_line, template)


def verify_patch(files, patch):
    """先在临时目录验证 Git 补丁，避免改动不匹配的工作树。"""
    result = {}
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name).resolve()
        for path, data in files.items():
            file = inside(tmp, path)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        for options in (["--check"], []):
            status = subprocess.run(
                ["git", "-c", "core.autocrlf=false", "apply", "--no-index",
                 "--whitespace=nowarn", *options, "-"],
                cwd=tmp, input=patch, capture_output=True)
            if status.returncode:
                raise SystemExit("Git 无法应用补丁。请检查 Git 版本与补丁格式。")
        for entry in manifest["files"]:
            path = entry["file"]
            data = inside(tmp, path).read_bytes()
            if checksum(data) != entry["after"]:
                raise SystemExit("结果校验失败 " + path)
            result[path] = data
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="干净上游源码目录，可用指定提交的 ZIP 解压目录")
    parser.add_argument("--check", action="store_true", help="完整试应用并校验，不改动上游源码")
    args = parser.parse_args()
    target = args.source.resolve()
    if not target.is_dir() or target == HERE:
        raise SystemExit("请指定单独的上游源码目录。")
    files = verify_source(target)
    patched = verify_patch(files, render(files))
    if not args.check:
        if verify_source(target) != files:
            raise SystemExit("源文件发生变化，停止写入。")
        for name, data in patched.items():
            p = inside(target, name)
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("wb" if name in files else "xb") as f:
                f.write(data)
            if checksum(p.read_bytes()) != checksum(data):
                raise SystemExit("写入后校验失败 " + name)
    mode = "补丁试应用通过，未改动源目录" if args.check else "还原并校验成功"
    print(mode, len(patched), "个文件")


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        sys.exit("文件操作或 Git 启动失败，请检查依赖、目录权限和剩余空间。\n" + str(error))
