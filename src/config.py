"""Paths and saved settings. Everything lives under one xUSB folder."""
import json
import os
import sys
from pathlib import Path

# Tool key -> (display name, executable relative to bin/)
TOOLS = {
    "python": ("Portable Python", "python/python.exe"),
    "git": ("Portable Git", "git/git-bash.exe"),
    "notepadpp": ("Notepad++", "notepadpp/notepad++.exe"),
    "browser": ("Web Browser", "browser/chrome.exe"),
    "mingw": ("C/C++ toolchain (gcc, make)", "mingw/bin/gcc.exe"),
    "cmake": ("CMake", "cmake/bin/cmake.exe"),
    "ninja": ("Ninja", "ninja/ninja.exe"),
    "java": ("Java (Temurin JDK 21)", "java/bin/java.exe"),
    "node": ("Node.js (with npm)", "node/node.exe"),
    "go": ("Go", "go/bin/go.exe"),
    "rust": ("Rust (rustup, GNU toolchain)", "rust/cargo/bin/cargo.exe"),
}

# Rough sizes in MB: (download, installed). The download is deleted after
# unpacking, but the drive needs room for both while a tool is being set up.
SIZES = {
    "python": (12, 150), "git": (70, 1600), "notepadpp": (8, 50),
    "browser": (180, 450), "mingw": (90, 800), "cmake": (50, 200),
    "ninja": (1, 1), "java": (205, 400), "node": (41, 150),
    "go": (80, 320), "rust": (250, 1200),
}
SPACE_MARGIN_MB = 300  # kept free for temporary files

# Installed by default; the rest come later with `getpkg --tool NAME`.
DEFAULT = ("python", "git", "notepadpp", "browser", "mingw")

# Folders (relative to bin/) that hold programs; they all go on PATH.
PATH_DIRS = ("python", "python/Scripts", "git/cmd", "mingw/bin", "cmake/bin", "ninja",
             "java/bin", "node", "go/bin", "rust/cargo/bin")

ROOT = BIN = DATA = WORKSPACE = CONFIG_FILE = None


def app_dir():
    """Folder of the exe (or of the project when run from source)."""
    if os.environ.get("XUSB_ROOT"):  # set by the Repo / Package Terminal
        return Path(os.environ["XUSB_ROOT"])
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def set_root(path):
    global ROOT, BIN, DATA, WORKSPACE, CONFIG_FILE
    ROOT = Path(path)
    BIN = ROOT / "bin"
    DATA = ROOT / "data"
    WORKSPACE = ROOT / "workspace"
    CONFIG_FILE = DATA / "config.json"


set_root(app_dir())


def tool_path(key):
    return BIN / TOOLS[key][1]


def is_installed(key):
    return tool_path(key).is_file()


def has_install():
    return any(is_installed(key) for key in TOOLS)


def load():
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(settings):
    DATA.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")
