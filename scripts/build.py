"""Offline ThinkBook EFI assembly. Never mounts disks or executes archive content."""
from pathlib import Path, PurePosixPath
import argparse
import getpass
import hashlib
import io
import os
import plistlib
import re
import secrets
import tempfile
import uuid
import zipfile

import poll8

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "local"
BASE = "5634eb9c604d8e419491645a620312d62dc6d2df917b1ff4b2912271d2a900a9"
GPU = "d66cbd916cafcf4c2adaae37dedc1aab6a1d688d6ceb44ed1a4579a56e62848a"
APPLE = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
OC = "4D1FDA02-38C7-4A6A-9CC6-4BCCA8B30102"
BLANK = dict(MLB="", SystemSerialNumber="", ROM=bytes(6), SystemUUID=str(uuid.UUID(int=0)))
DESKTOP_MODES = ("daily", "polling", "poll8")
MODES = ("install", "prepare") + DESKTOP_MODES
CONFIG = "EFI/OC/config.plist"
POLL = "-vi2c-force-polling"


def require(condition, why):
    if not condition:
        raise ValueError(why)


def template(mode):
    require(mode in MODES, "无此配置")
    base = "install" if mode in ("install", "prepare") else "daily"
    data = plistlib.loads((ROOT / "profiles" / (base + ".plist")).read_bytes())
    generic = data["PlatformInfo"]["Generic"]
    require(all(generic[k] == v for k, v in BLANK.items()), "公开模板含设备标识")
    nv = data["NVRAM"]["Add"][APPLE]
    if mode == "prepare":
        nv["csr-active-config"] = bytes.fromhex("6f020000")
    if mode in ("polling", "poll8"):
        args = nv["boot-args"].split()
        args.insert(args.index("-no_compat_check"), POLL)
        nv["boot-args"] = " ".join(args)
    if mode == "poll8":
        require(not any(k["Identifier"] == poll8.BUNDLE for k in data["Kernel"]["Patch"]),
                "模板已含触摸板补丁，请先复核")
        data["Kernel"]["Patch"].append(poll8.patch())
    return data


def validate_identity(record):
    require(set(record) == set(BLANK), "身份文件字段不符")
    require(re.fullmatch("[A-HJ-NP-Z0-9]{12}", record["SystemSerialNumber"]), "序列号格式有误")
    require(re.fullmatch("[A-HJ-NP-Z0-9]{17}", record["MLB"]), "MLB 格式有误")
    require(uuid.UUID(record["SystemUUID"]).int != 0, "UUID 不能为零")
    rom = record["ROM"]
    require(isinstance(rom, bytes) and len(rom) == 6 and any(rom) and not rom[0] & 1,
            "ROM 必须是 6 字节非零单播地址")


def init_identity():
    LOCAL.mkdir(mode=0o700, exist_ok=True)
    path = LOCAL / "identity.plist"
    require(not path.exists(), "本地身份已存在，未覆盖")
    print("使用自己为 MacBookPro16,1 生成的序列号和 MLB。输入不回显。")
    serial = getpass.getpass("SystemSerialNumber > ").strip().upper()
    board = getpass.getpass("MLB > ").strip().upper()
    record = dict(SystemSerialNumber=serial, MLB=board, SystemUUID=str(uuid.uuid4()).upper(),
                  ROM=bytes([2]) + secrets.token_bytes(5))
    validate_identity(record)
    with path.open("xb") as fp:
        plistlib.dump(record, fp)
    print("已保存 local/identity.plist，全部配置共用。请勿分享 local 目录。")


def checked_archive(path, expected):
    require(path and path.is_file() and path.stat().st_size < 64 * 1024**2, "找不到所需 ZIP 或体积异常")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, "ZIP 与实测版本不匹配，请核对来源及版本")
    return zipfile.ZipFile(io.BytesIO(raw))


def collect(files, path, expected, prefix, target):
    with checked_archive(path, expected) as z:
        for info in z.infolist():
            if info.is_dir() or not info.filename.startswith(prefix):
                continue
            rel = target + info.filename[len(prefix):]
            if rel == CONFIG or rel.startswith(CONFIG + "."):
                continue
            parts = PurePosixPath(rel).parts
            require(parts[0] == "EFI" and ".." not in parts and rel not in files, "异常归档路径")
            files[rel] = z.read(info)


def validate_files(data, files):
    require("EFI/BOOT/bootx64.efi" in files and "EFI/OC/OpenCore.efi" in files, "缺少引导文件")
    for section, name, folder in (("ACPI", "Add", "ACPI"), ("UEFI", "Drivers", "Drivers"),
                                  ("Misc", "Tools", "Tools")):
        for item in data[section][name]:
            if item["Enabled"]:
                require("EFI/OC/" + folder + "/" + item["Path"] in files, "缺少 " + item["Path"])
    for kext in data["Kernel"]["Add"]:
        if kext["Enabled"]:
            for key in ("PlistPath", "ExecutablePath"):
                if kext[key]:
                    rel = "EFI/OC/Kexts/" + kext["BundlePath"] + "/" + kext[key]
                    require(rel in files, "缺少 " + rel)


def build(mode, base, gpu, identity, output):
    require(not output.exists() and not output.is_symlink(), "输出目录已存在，未覆盖")
    data = template(mode)
    if identity is not None:
        validate_identity(identity)
        data["PlatformInfo"]["Generic"].update(identity)
    files = {}
    collect(files, base, BASE, "EFI/", "EFI/")
    if mode in DESKTOP_MODES:
        collect(files, gpu, GPU, "Radeonized-2.0.1/RembrandtGPU.kext/",
                "EFI/OC/Kexts/RembrandtGPU.kext/")
    if mode == "poll8":
        poll8.verify_driver(files)
    files[CONFIG] = plistlib.dumps(data, sort_keys=False)
    validate_files(data, files)
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        for name, payload in files.items():
            f = Path(temp) / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(payload)
            require(f.read_bytes() == payload, "回读失败")
        output.mkdir()
        (Path(temp) / "EFI").rename(output / "EFI")
    return len(files)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("identity",) + MODES)
    parser.add_argument("--base", type=Path)
    parser.add_argument("--gpu", type=Path)
    parser.add_argument("--blank", action="store_true", help="仅供检查，不注入设备身份")
    args = parser.parse_args()
    require(not LOCAL.is_symlink(), "local 不允许是符号链接")
    if args.mode == "identity":
        return init_identity()
    identity = None
    if not args.blank:
        require((LOCAL / "identity.plist").is_file(), "请先执行 identity 或使用 --blank 做离线检查")
        identity = plistlib.loads((LOCAL / "identity.plist").read_bytes())
    output = LOCAL / (args.mode + ("-blank" if args.blank else ""))
    count = build(args.mode, args.base, args.gpu, identity, output)
    print(output.relative_to(ROOT) / "EFI", count, "个文件")
    print("空身份，仅供检查。" if args.blank else "包含专用身份，请勿上传。")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, zipfile.BadZipFile, plistlib.InvalidFileException) as err:
        raise SystemExit("停止。 " + str(err))
