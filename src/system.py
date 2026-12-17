"""System information screen."""
import os
import platform
import shutil

import config


def show():
    usage = shutil.disk_usage(config.ROOT)
    gb = 1024 ** 3
    print("System Information\n")
    print(f"OS:            {platform.system()} {platform.release()}")
    print(f"Machine:       {platform.machine()}")
    print(f"CPU cores:     {os.cpu_count()}")
    print(f"Python:        {platform.python_version()}")
    print(f"DEV-USB path:  {config.ROOT}")
    print(f"Drive space:   {usage.free / gb:.1f} GB free of {usage.total / gb:.1f} GB")
    print("\nTools:")
    for key, (name, _) in config.TOOLS.items():
        status = "installed" if config.is_installed(key) else "missing"
        print(f"  {name:<18}{status}")
