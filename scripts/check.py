"""Check tracked data, never print identity values. Run from any working directory."""
import plistlib
import re
import subprocess
from build import APPLE, BLANK, MODES, OC, POLL, ROOT, require, template

ALLOWED = {".gitignore", ".github/workflows/check.yml", "README.md", "docs/UPSTREAM-LICENSE",
           "docs/INSTALL.md", "docs/COMPONENTS.md", "scripts/panel.c",
           "scripts/build.py", "scripts/check.py", "profiles/install.plist", "profiles/daily.plist"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def check_identity(p):
    info = p["PlatformInfo"]
    require(info["Automatic"] and set(info).isdisjoint({"SMBIOS", "DataHub", "PlatformNVRAM"}),
            "存在额外的机型覆盖字段")
    g = info["Generic"]
    require(g["SystemProductName"] == "MacBookPro16,1", "机型已改变")
    require(all(g.get(k) == v for k, v in BLANK.items()), "发现非空 SMBIOS 身份")
    s = p["Misc"]["Security"]
    require(not any(s[k] for k in ("ApECID", "PasswordHash", "PasswordSalt")), "发现私有安全字段")
    a = p["NVRAM"]["Add"]
    require(not any(a[APPLE].get("bluetoothInternalControllerInfo", b"")), "蓝牙控制器数据未清空")
    require(a[OC]["revcpuname"] == "AMD Ryzen 7 7735H with Radeon 680M Graphics", "CPU 名称错误")
    require(not any(set(n).intersection(BLANK) for n in a.values()), "NVRAM 含身份字段")


def check_profiles():
    for mode in MODES:
        p = template(mode)
        check_identity(p)
        args = p["NVRAM"]["Add"][APPLE]["boot-args"].split()
        active = [k["BundlePath"] for k in p["Kernel"]["Add"] if k["Enabled"]]
        daily = mode in ("daily", "polling")
        require("xhcinudge=1" in args and "XhciNudge.kext" in active, "缺少 USB 修复")
        require(("RembrandtGPU.kext" in active) == daily, "显卡加载阶段错误")
        require(("VoodooHDA_BL.kext" in active) == daily, "声音加载阶段错误")
        require(not {"MechrevoFan.kext", "PhxBringup.kext"}.intersection(active), "混入其他机型的驱动")
        require((POLL in args) == (mode != "daily"), "触摸板配置错误")
        require(p["NVRAM"]["Add"][APPLE]["csr-active-config"] ==
                (bytes(4) if mode == "install" else bytes.fromhex("6f020000")), "SIP 配置变化")
        require(not p["Misc"]["Debug"]["SysReport"] and not p["Misc"]["Debug"]["Target"], "日志开关变化")
        if daily:
            require(active[:2] == ["Lilu.kext", "RembrandtGPU.kext"], "插件顺序错误")
            require({"rbgpufbatymb=32", "-rbgpunoextdisp", "-rbgpufbhidpi"} <= set(args), "内屏参数错误")
            patches = [x for x in p["ACPI"]["Patch"] if x["Enabled"] and b"THPD" in x["Find"]]
            require(len(patches) == 1, "触摸板补丁数量错误")
            k = patches[0]
            require((k["TableSignature"], k["TableLength"], k["OemTableId"], k["Count"]) ==
                    (b"DSDT", 68213, b"CB-01   ", 6), "触摸板限定条件变化")
            require(k["Replace"] == k["Find"].replace(b"TPOS\x0a\x60", b"TPOS\x0a\x00"), "补丁内容错误")
    print("OK · install / prepare / daily / polling")


def check_index():
    paths = {p.decode() for p in git("ls-files", "-z").split(b"\0") if p}
    require(paths == ALLOWED, "仓库文件清单异常，请检查 git ls-files 和 ALLOWED")
    for name in sorted(paths):
        path = ROOT / name
        require(not path.is_symlink(), "不允许符号链接")
        blob = git("show", ":" + name)
        require(blob == path.read_bytes(), "索引与文件不一致，请重新检查暂存内容")
        text = blob.decode("utf-8")
        require(not re.search(r"/(?:Users)/[^/\s]+/|/(?:Volumes)/|-----B[E]GIN .*PRIVATE KEY-----|(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}", text), "发现本机路径或令牌")
        require(not re.search(r"(?i)\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b", text), "发现网络地址")
        if name.endswith(".plist"):
            check_identity(plistlib.loads(blob))
    print("OK ·", len(paths), "个公开文件，序列号、MLB、UUID 和 ROM 为空或全零")


if __name__ == "__main__":
    try:
        check_index()
        check_profiles()
    except (ValueError, KeyError, OSError) as e:
        raise SystemExit("检查失败。 " + str(e))
