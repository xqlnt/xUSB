"""getpkg: install and update Python packages and developer tools on the USB.

    getpkg requests                 Python package (or a tool, if the name is one)
    getpkg --python requests flask  Python packages
    getpkg --tool cmake java        tools: cmake, ninja, gcc / make, java, node, go, rust,
                                    git, npp, browser
    getpkg --update                 update every package and tool
    getpkg --update --python        update Python packages only
    getpkg --update --tool cmake    update one tool
    getpkg --list                   show what is installed
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["PYTHONNOUSERSITE"] = "1"  # never touch the PC's own Python packages

import config
import installer

ALIASES = {
    "gcc": "mingw", "g++": "mingw", "make": "mingw", "gdb": "mingw", "mingw": "mingw",
    "cmake": "cmake", "ninja": "ninja", "git": "git",
    "npp": "notepadpp", "notepad++": "notepadpp", "notepadpp": "notepadpp",
    "browser": "browser", "chromium": "browser",
    "java": "java", "javac": "java", "jdk": "java",
    "node": "node", "nodejs": "node", "npm": "node",
    "go": "go", "golang": "go",
    "rust": "rust", "rustc": "rust", "cargo": "rust", "rustup": "rust",
}


def pip(*args, capture=False):
    python = config.tool_path("python")
    if not python.is_file():
        sys.exit("Python is not installed on this drive.")
    command = [str(python), "-m", "pip", *args]
    if capture:
        return subprocess.run(command, capture_output=True, text=True)
    return subprocess.run(command).returncode


def install_python(names):
    return pip("install", "--no-warn-script-location", *names) == 0


def install_tools(names, update=False):
    ok = True
    for name in names:
        key = ALIASES.get(name.lower())
        if not key:
            print(f"Unknown tool '{name}'. Choose from: " + ", ".join(sorted(ALIASES)))
            ok = False
        else:
            ok = installer.install(key, update=update) and ok
    return ok


def update_python(names):
    if not names:
        result = pip("list", "--outdated", "--format=json", capture=True)
        try:
            names = [item["name"] for item in json.loads(result.stdout)]
        except ValueError:
            names = []
        if not names:
            print("All Python packages are up to date.")
            return True
    return pip("install", "--upgrade", "--no-warn-script-location", *names) == 0


def update_tools(names):
    if names:
        return install_tools(names, update=True)
    keys = [k for k in config.TOOLS if k != "python" and config.is_installed(k)]
    return all([installer.install(k, update=True) for k in keys])


def show_list():
    print("Tools:", flush=True)
    versions = config.load().get("versions", {})
    for key, (name, _) in config.TOOLS.items():
        if config.is_installed(key):
            build = versions.get(key, "").rsplit("/", 1)[-1]
            print(f"  {name:<30}{build}", flush=True)
    print("\nPython packages:", flush=True)
    pip("list")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="getpkg", description="Install and update packages and tools on the USB.")
    kind = parser.add_mutually_exclusive_group()
    kind.add_argument("--python", action="store_true", help="treat names as Python packages")
    kind.add_argument("--tool", action="store_true", help="treat names as developer tools")
    parser.add_argument("--update", "-u", action="store_true",
                        help="update instead of install (all, when no names are given)")
    parser.add_argument("--list", "-l", action="store_true", help="show what is installed")
    parser.add_argument("names", nargs="*")
    args = parser.parse_args(argv)

    if args.list:
        show_list()
        return 0
    if args.update:
        if args.python:
            return 0 if update_python(args.names) else 1
        if args.tool:
            return 0 if update_tools(args.names) else 1
        if args.names:  # a mix: tools by name, everything else through pip
            tools = [n for n in args.names if n.lower() in ALIASES]
            packages = [n for n in args.names if n.lower() not in ALIASES]
            ok = update_tools(tools) if tools else True
            return 0 if (update_python(packages) if packages else True) and ok else 1
        ok = update_python([])
        return 0 if update_tools([]) and ok else 1
    if not args.names:
        parser.print_help()
        return 1
    if args.tool:
        return 0 if install_tools(args.names) else 1
    if args.python:
        return 0 if install_python(args.names) else 1
    tools = [n for n in args.names if n.lower() in ALIASES]
    packages = [n for n in args.names if n.lower() not in ALIASES]
    ok = install_tools(tools) if tools else True
    return 0 if (install_python(packages) if packages else True) and ok else 1


if __name__ == "__main__":
    sys.exit(main())
