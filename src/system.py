"""System information."""
import os
import platform
import shutil

import config


def info():
    usage = shutil.disk_usage(config.ROOT if config.ROOT.exists() else config.ROOT.anchor)
    gb = 1024 ** 3
    lines = [
        f"OS:            {platform.system()} {platform.release()}",
        f"Machine:       {platform.machine()}",
        f"CPU cores:     {os.cpu_count()}",
        f"DEV-USB path:  {config.ROOT}",
        f"Drive space:   {usage.free / gb:.1f} GB free of {usage.total / gb:.1f} GB",
        "",
        "Tools:",
    ]
    for key, (name, _) in config.TOOLS.items():
        status = "installed" if config.is_installed(key) else "missing"
        lines.append(f"  {name:<18}{status}")
    return "\n".join(lines)


def show():
    print("System Information\n")
    print(info())
