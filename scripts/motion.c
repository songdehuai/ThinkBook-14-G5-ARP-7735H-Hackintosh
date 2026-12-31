// Pointer activity counts only. No event taps, key events or coordinates.
#include <CoreGraphics/CoreGraphics.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>

static long long now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return 1000LL * t.tv_sec + t.tv_nsec / 1000000;
}

static uint32_t total(void) {
    return CGEventSourceCounterForEventType(kCGEventSourceStateCombinedSessionState,
                                             kCGEventMouseMoved);
}

static void measure(int round) {
    printf("第 %d 轮，开始画小圈，持续 5 秒…\n", round);
    long long start = now_ms(), previous = start, first_ms = -1, peak = 0;
    uint32_t first = total(), last = first;
    while (now_ms() - start < 5000) {
        usleep(5000);
        uint32_t next = total();
        long long t = now_ms();
        if (next == last) continue;
        if (first_ms < 0) first_ms = t - start;
        else if (t - previous > peak) peak = t - previous;
        last = next;
        previous = t;
    }
    puts(">>> 抬手，保持不动 4 秒 <<<");
    long long stop = now_ms(), tail = 0;
    uint32_t snap = last, after500 = 0, after1000 = 0;
    while (now_ms() - stop < 4000) {
        usleep(5000);
        uint32_t cur = total();
        long long t = now_ms() - stop;
        if (cur == snap) continue;
        if (t > 500) after500 += cur - snap;
        if (t > 1000) after1000 += cur - snap;
        tail = t;
        snap = cur;
    }
    printf("round=%d moved=%u first_after_cue_ms=%lld gap_ms=%lld last_after_cue_ms=%lld "
           "events_after_500ms=%u events_after_1s=%u\n",
           round, last - first, first_ms, peak, tail, after500, after1000);
    if (last == first) puts("本轮未检出移动，数据无效。");
}

int main(void) {
    setbuf(stdout, NULL);
    puts("请勿触碰外接鼠标，不按键、不点击。");
    puts("每轮单指画小圈，看到「抬手」后立即离开触摸板。共两轮。");
    sleep(3);
    measure(1);
    measure(2);
    puts("时间包含人的反应与系统调度，仅供对照。");
    return 0;
}
