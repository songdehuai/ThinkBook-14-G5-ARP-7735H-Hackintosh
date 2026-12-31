"""Prepare a private config from a backed-up OC directory. Never mount or modify an ESP."""
import argparse
import copy
import hashlib
import os
from pathlib import Path
import plistlib
import sys

from build import APPLE, BLANK, DESKTOP_MODES, LOCAL, require, template
import poll8


def canonical(config):
    p = copy.deepcopy(config)
    p["PlatformInfo"]["Generic"].update(BLANK)
    # Earlier personal builds used a different comment for the disabled Phoenix plugin.
    for kext in p["Kernel"]["Add"]:
        if kext["BundlePath"] == "PhxBringup.kext" and not kext["Enabled"]:
            kext["Comment"] = ""
    return p


def convert(current, target):
    public = canonical(current)
    source = next((m for m in DESKTOP_MODES if public == canonical(template(m))), None)
    require(source is not None, "配置有额外变更或不是本项目的日常版本，保留原文件")
    require(target in DESKTOP_MODES, "目标无效")
    new = copy.deepcopy(current)
    if source != target:
        args = template(target)["NVRAM"]["Add"][APPLE]["boot-args"]
        new["NVRAM"]["Add"][APPLE]["boot-args"] = args
        if source == "poll8":
            new["Kernel"]["Patch"].pop()
        if target == "poll8":
            new["Kernel"]["Patch"].append(poll8.patch())
    require(canonical(new) == canonical(template(target)), "目标配置校验失败")
    require(new["PlatformInfo"] == current["PlatformInfo"], "机型信息发生变化")
    return source, new


def export(oc, target, output):
    original = (oc / "config.plist").read_bytes()
    source, result = convert(plistlib.loads(original), target)
    if target == "poll8":
        files = {key: (oc / key.removeprefix("EFI/OC/")).read_bytes()
                 for key in (poll8.BINARY, poll8.INFO)}
        poll8.verify_driver(files)
    require(not output.parent.is_symlink(), "本地目录不允许是符号链接")
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    saved = output / "original.plist"
    dest = output / "config.plist"
    with saved.open("xb") as stream:
        stream.write(original)
    require(saved.read_bytes() == original, "备份回读失败")
    with dest.open("xb") as stream:
        plistlib.dump(result, stream, sort_keys=False)
    data = dest.read_bytes()
    require(plistlib.loads(data) == result, "输出文件回读失败")
    return source, hashlib.sha256(data).hexdigest()


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=DESKTOP_MODES)
    parser.add_argument("--oc", type=Path, required=True, help="备份中的 EFI/OC 目录")
    args = parser.parse_args()
    dest = LOCAL / ("switch-" + args.target)
    mode, checksum = export(args.oc, args.target, dest)
    print(mode, "→", args.target, "已生成", dest.name, "中的 config.plist")
    print("SHA-256", checksum)
    print("原配置已另存为 original.plist。两个文件都可能包含私人身份，请勿上传。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, plistlib.InvalidFileException) as error:
        sys.exit("停止。 " + str(error))
