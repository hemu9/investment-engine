"""Self-review reproduction (2026-11-02, after cf82ffb): the prepared live clock stops while macOS sleeps (LC-1).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview4.py
Network blocked. pipeline.py as committed at cf82ffb is read with `git show` (not imported). What can be shown
without putting the machine to sleep is shown: the live I/O of cf82ffb measures elapsed time with time.monotonic, and
on this platform time.monotonic is mach_absolute_time(), which Apple documents as not advancing while the system is
asleep (unlike clock_gettime(CLOCK_MONOTONIC)). A live session spanning a system sleep would therefore under-count
its elapsed time against the approved 2-hour threshold. No sleep is simulated; the defect is in configuration.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "cf82ffb"
sys.path.insert(0, HERE)
import netblock  # noqa: E402,F401


def main():
    src = subprocess.run(["git", "-C", REPO, "show", f"{COMMIT}:diagnostics/comparison_metadata_snapshot/pipeline.py"],
                         capture_output=True, check=True, text=True).stdout
    live = src[src.index("def live_io"):].split("\n\n", 1)[0]
    uses_monotonic = "time.monotonic" in live
    info = time.get_clock_info("monotonic")
    stops_in_sleep = sys.platform == "darwin" and info.implementation.startswith("mach_absolute_time")
    lines = [f"Self-review reproduction LC-1 against pipeline.py at {COMMIT} (read from git). Network blocked.", "",
             f"cf82ffb live_io: {' '.join(live.split())}",
             f"platform {sys.platform}; time.monotonic implementation: {info.implementation}",
             f"{'REPRODUCED' if uses_monotonic and stops_in_sleep else 'NOT REPRODUCED ON THIS PLATFORM'}  LC-1 the live "
             f"elapsed-time clock is time.monotonic, which on darwin is mach_absolute_time() and does not advance while "
             f"the system sleeps (Apple clock_gettime(3): CLOCK_UPTIME_RAW/mach time stop in sleep; CLOCK_MONOTONIC "
             f"continues)", "",
             "Not simulated: a real system sleep. The repair (pipeline.live_clock) selects CLOCK_MONOTONIC on darwin and",
             "CLOCK_BOOTTIME on linux, refuses live execution elsewhere, and records the clock in each session_start."]
    sys.stdout.write("\n".join(lines) + "\n")
    return 0 if uses_monotonic and stops_in_sleep else 1


if __name__ == "__main__":
    sys.exit(main())
