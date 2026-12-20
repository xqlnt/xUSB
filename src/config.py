"""Paths and saved settings. Everything lives under one DEV-USB folder."""
import json
import sys
from pathlib import Path

# Tool key -> (display name, executable relative to bin/)
TOOLS = {
    "python": ("Portable Python", "python/python.exe"),
    "git": ("Portable Git", "git/git-bash.exe"),
    "notepadpp": ("Notepad++", "notepadpp/notepad++.exe"),
    "browser": ("Web Browser", "browser/chrome.exe"),
}

ROOT = BIN = DATA = WORKSPACE = CONFIG_FILE = None


def app_dir():
    """Folder of the exe (or of the project when run from source)."""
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
