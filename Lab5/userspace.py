#!/usr/bin/env python3
"""Custom userspace CPU frequency governor (schedutil-style).

next_freq = 1.25 * max_freq * util / max   (frequency-invariant form)

Run with root:  sudo python3 userspace_governor.py
"""
import os
import signal
import sys
import time

CPUFREQ = "/sys/devices/system/cpu/cpu0/cpufreq/"
INTERVAL = 0.5        # seconds; lab requires <= 1 s
COEFF = 1.25          # coefficient from the LKML schedutil description


def read_file(name):
    with open(CPUFREQ + name) as f:
        return f.read().strip()


def write_file(name, value):
    with open(CPUFREQ + name, "w") as f:
        f.write(str(value))


def read_stat():
    """Return {cpuN: (idle_ticks, total_ticks)} for every core."""
    stats = {}
    with open("/proc/stat") as f:
        for line in f:
            if line.startswith("cpu") and line[3].isdigit():
                p = line.split()
                v = list(map(int, p[1:9]))  # user nice system idle iowait irq softirq steal
                idle = v[3] + v[4]          # idle + iowait
                stats[p[0]] = (idle, sum(v))
    return stats


def available_freqs():
    """Allowed frequencies in kHz, sorted. Falls back to min/max if no list exists."""
    try:
        return sorted(int(x) for x in read_file("scaling_available_frequencies").split())
    except FileNotFoundError:
        return [int(read_file("cpuinfo_min_freq")), int(read_file("cpuinfo_max_freq"))]


def main():
    if os.geteuid() != 0:
        sys.exit("Run with sudo/root.")

    freqs = available_freqs()
    fmin, fmax = freqs[0], freqs[-1]
    old_governor = read_file("scaling_governor")

    def cleanup(*_):
        # Restore the original governor so the Pi isn't stuck at a fixed freq.
        write_file("scaling_governor", old_governor)
        print(f"\nRestored governor: {old_governor}")
        sys.exit(0)

    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    write_file("scaling_governor", "userspace")
    print(f"Available freqs (kHz): {freqs}")
    print(f"{'util':>6} {'next_freq':>10} {'target':>8}")

    prev = read_stat()
    while True:
        time.sleep(INTERVAL)
        cur = read_stat()

        # Highest utilization across all cores (the Pi has one shared clock).
        util = 0.0
        for cpu in cur:
            d_idle = cur[cpu][0] - prev[cpu][0]
            d_total = cur[cpu][1] - prev[cpu][1]
            if d_total > 0:
                util = max(util, 1.0 - d_idle / d_total)
        prev = cur

        next_freq = COEFF * fmax * util
        next_freq = min(max(next_freq, fmin), fmax)             # clamp
        target = min(freqs, key=lambda f: abs(f - next_freq))   # nearest allowed
        write_file("scaling_setspeed", target)

        print(f"{util:6.2f} {next_freq:10.0f} {target:8d}", flush=True)


if __name__ == "__main__":
    main()