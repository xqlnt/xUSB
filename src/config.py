"""Paths and saved settings. Everything is relative to the USB drive."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin"
DATA = ROOT / "data"
WORKSPACE = ROOT / "workspace"
CONFIG_FILE = DATA / "config.json"

# Tool key -> (display name, executable relative to BIN)
TOOLS = {
    "python": ("Portable Python", "python/python.exe"),
    "git": ("Portable Git", "git/git-bash.exe"),
    "vscode": ("Portable VS Code", "vscode/Code.exe"),
    "browser": ("Web Browser", "browser/chrome.exe"),
}


def tool_path(key):
    return BIN / TOOLS[key][1]


def is_installed(key):
    return tool_path(key).is_file()


def load():
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(settings):
    DATA.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")
