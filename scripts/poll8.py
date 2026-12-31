"""OpenCore patch for the tested ELAN0662 stack. Never edit the kext itself."""
import hashlib
import plistlib

BUNDLE = "com.alexandred.VoodooI2CHID"
CONTENTS = "EFI/OC/Kexts/VoodooI2CHID.kext/Contents/"
BINARY = CONTENTS + "MacOS/VoodooI2CHID"
INFO = CONTENTS + "Info.plist"
BINARY_SHA = "41265cdd66c939f776e825491b436eee4a4766e36ce766ea7e37776dc04d8f9a"
INFO_SHA = "fc0299fce00c4d0e054ba3501f28a773c4cf3dc4d4684ae10fe4584b010b8f25"

# simulateInterrupt: threshold, idle interval, active interval and conditional move.
FIND = bytes.fromhex("49813e012f6859 b832000000 be02000000 0f43f0 488b07")
REPLACE = FIND[:8] + bytes([8]) + FIND[9:]


def patch():
    return dict(Arch="x86_64", Base="", Comment="ThinkBook ELAN0662 - VoodooI2CHID idle poll 8 ms",
                Count=1, Enabled=True, Find=FIND, Identifier=BUNDLE, Limit=0, Mask=b"",
                MaxKernel="25.99.99", MinKernel="25.0.0", Replace=REPLACE, ReplaceMask=b"", Skip=0)


def verify_driver(files):
    for key, expected in ((BINARY, BINARY_SHA), (INFO, INFO_SHA)):
        if key not in files or hashlib.sha256(files[key]).hexdigest() != expected:
            raise ValueError("VoodooI2CHID 版本与实测包不一致，停止生成 poll8")
    if plistlib.loads(files[INFO])["CFBundleIdentifier"] != BUNDLE:
        raise ValueError("VoodooI2CHID 标识不匹配")
    binary = files[BINARY]
    if binary.count(FIND) != 1 or REPLACE in binary:
        raise ValueError("要求原始指令恰好匹配一次，且尚未应用补丁")
