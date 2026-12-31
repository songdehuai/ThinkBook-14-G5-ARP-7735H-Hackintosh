#!/bin/zsh -f
emulate -L zsh
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
setopt PIPE_FAIL
umask 077
cd "${0:A:h:h}" || exit 1
die() { print -u2 -- "停止。$*"; exit 1; }
[[ "$(uname -m)" == x86_64 && "$EUID" != 0 ]] || die '请在目标笔记本的普通用户终端运行。'
[[ ! -L local ]] || die 'local 不能是符号链接。'
mkdir -p local || die '无法创建 local。'
bin=$(mktemp -d local/motion.XXXXXXXX) || die '不能创建临时目录。'
trap 'rm -f "$bin/motion"; rmdir "$bin"' EXIT
/usr/bin/clang -O2 scripts/motion.c -framework CoreGraphics -o "$bin/motion" || die '请检查 Xcode 命令行工具。'
report=$(mktemp "local/Touch-$(date +%Y%m%d-%H%M%S).XXXXXX") || die '不能保存报告。'
{
    print "系统 $(sw_vers -buildVersion)"
    sysctl -n kern.boottime | awk -v t="$(date +%s)" '{print "uptime_s="t-$4}'
    if [[ "$(sysctl -n kern.bootargs)" == *-vi2c-force-polling* ]]; then
        print 'force_polling=1'
    else
        print 'force_polling=0'
    fi
    pmset -g batt | head -1
    ioreg -r -n TPD0 -l -w0 | grep -E '"(Interrupt Mode|GPIO Pin|QuietTimeAfterTyping)" =' | cut -c1-130
    "$bin/motion" || exit 1
    /usr/bin/log show --last 10m --style compact \
        --predicate 'process == "kernel" AND (eventMessage CONTAINS[c] "VoodooI2C" OR eventMessage CONTAINS[c] "VoodooGPIO" OR eventMessage CONTAINS[c] "VoodooInput" OR eventMessage CONTAINS[c] "outstanding buffers" OR eventMessage CONTAINS[c] "TPD0")' 2>/dev/null |
        awk '{x=tolower($0);if(x~/outstanding buffers/)b++;if(x~/timeout|timed out/)t++;if(x~/error|failed|failure|overrun/)f++}
          END{print "buffers="b+0,"timeout="t+0,"failed="f+0}' || print 'log_unavailable'
} 2>&1 | tee "$report" || die '测量未完成。'
[[ $(grep -c '^round=' "$report") == 2 ]] || die '数据不完整。'
print "本机报告 $report"
