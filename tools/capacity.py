#!/usr/bin/env python3
"""How many heavy helpers (builds, full test suites, renders, browser runs) this machine can take now.

Read-only. Standard library only. Prints one line, or JSON with --json.

    builders = min(free cores,
                   floor((available memory - reserve) / memory per builder),
                   floor((free disk - floor) / disk per builder),
                   cap)

Every number is a default you can change (flag or environment variable):
  FM_MEM_RESERVE_GB   memory kept for the system and the session (default 4)
  FM_BUILDER_GB       memory one heavy builder needs (default 2)
  FM_DISK_FLOOR_GB    free disk that must stay free (default 10)
  FM_BUILDER_DISK_GB  disk one builder may fill (default 3)
  FM_CAP              most heavy builders at once (default 3)

Disk usually binds first. A result of 0 means launch no heavy helper and say so in one line.
The flags --cores, --mem-gb and --disk-gb override what is measured (for tests and odd machines).

Usage:
    python3 -I tools/capacity.py [--path .] [--json]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys


def _env_float(name, default):
    try:
        return float(os.environ.get(name, "") or default)
    except ValueError:
        return float(default)


def free_cores():
    total = os.cpu_count() or 1
    try:
        load = os.getloadavg()[0]
    except (OSError, AttributeError):
        load = 0.0
    return max(0, int(total - load))


def available_mem_gb():
    """Available memory in GB, or None when it cannot be read."""
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / (1024 * 1024)
    except OSError:
        pass
    if sys.platform == "darwin":
        try:
            out = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.SubprocessError):
            return None
        size = re.search(r"page size of (\d+) bytes", out)
        page = int(size.group(1)) if size else 4096
        pages = 0
        for key in ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"):
            m = re.search(key + r":\s+(\d+)", out)
            if m:
                pages += int(m.group(1))
        return pages * page / (1024 ** 3) if pages else None
    return None


def measure(path=".", cores=None, mem_gb=None, disk_gb=None):
    reserve = _env_float("FM_MEM_RESERVE_GB", 4)
    per_mem = max(0.1, _env_float("FM_BUILDER_GB", 2))
    floor_gb = _env_float("FM_DISK_FLOOR_GB", 10)
    per_disk = max(0.1, _env_float("FM_BUILDER_DISK_GB", 3))
    cap = int(_env_float("FM_CAP", 3))
    cores = free_cores() if cores is None else cores
    mem = available_mem_gb() if mem_gb is None else mem_gb
    disk = shutil.disk_usage(path).free / (1024 ** 3) if disk_gb is None else disk_gb
    limits = {"cores": int(cores), "cap": cap,
              "disk": max(0, int((disk - floor_gb) // per_disk))}
    if mem is not None:
        limits["memory"] = max(0, int((mem - reserve) // per_mem))
    binding = min(limits, key=lambda k: limits[k])
    builders = max(0, limits[binding])
    alert = disk < floor_gb
    return {"builders": builders, "binding": binding, "limits": limits,
            "free_disk_gb": round(disk, 1), "available_mem_gb": None if mem is None else round(mem, 1),
            "disk_alert": alert}


def line(result):
    text = "capacity: %d heavy builder(s) now (bound by %s; free disk %.1f GB" % (
        result["builders"], result["binding"], result["free_disk_gb"])
    if result["available_mem_gb"] is not None:
        text += ", available memory %.1f GB" % result["available_mem_gb"]
    text += ")"
    if result["disk_alert"]:
        text += " DISK ALERT: below the free-disk floor, launch nothing heavy"
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--path", default=".")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--cores", type=int)
    ap.add_argument("--mem-gb", type=float)
    ap.add_argument("--disk-gb", type=float)
    a = ap.parse_args(argv)
    result = measure(a.path, a.cores, a.mem_gb, a.disk_gb)
    print(json.dumps(result) if a.json else line(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
