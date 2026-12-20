# DEV-USB

## Overview

DEV-USB is a portable development environment that runs directly
from a USB drive without requiring system-wide installation or
administrator privileges.

## Features

- Pick a USB drive in a small Tkinter window and install onto it
- Portable Python (with pip)
- Portable Git
- Notepad++ (portable mode)
- Portable web browser (ungoogled Chromium)
- C/C++ toolchain installed by default: gcc, g++, make, gdb (w64devkit)
- Add CMake, Ninja and more later with `getpkg`
- Separate Repo / Package Terminal for cloning repos and installing packages
- One-click update for tools; `getpkg --update` for packages
- System information

## Quick start

1. Run `bin/DEV-USB.exe` on any Windows PC.
2. Choose your USB drive, tick the tools you want and press **Install**.
   Everything goes into a `DEV-USB` folder on the drive; nothing else on
   the drive is touched.
3. From then on run `DEV-USB.exe` from the USB to launch the tools.

The default selection is Python, Git, Notepad++, the browser and the
C/C++ toolchain. CMake and Ninja are optional (see `getpkg` below).

## Repo / Package Terminal

The **Repo / Package Terminal** button opens a separate console (or run
`terminal.cmd`, double-click works too) with Python, Git, gcc, make, CMake and Ninja on `PATH`
and all settings kept on the drive.

| Command                       | What it does                                  |
| ----------------------------- | --------------------------------------------- |
| `getrepo <url>`               | Clone a repo into `workspace/`                |
| `getpkg <name>...`            | Install; tool names go to tools, the rest to pip |
| `getpkg --python <name>...`   | Install Python packages with pip              |
| `getpkg --tool <name>...`     | Install developer tools                       |
| `getpkg --update`             | Update all Python packages and all tools      |
| `getpkg --update --python [name]` | Update Python packages only               |
| `getpkg --update --tool [name]`   | Update tools only                         |
| `getpkg --list` (or `pkgs`)   | Show installed tools and Python packages      |

Examples:

```
getrepo https://github.com/xqlnt/xqlnt-Web.git
getpkg --python requests flask
getpkg --tool cmake ninja
getpkg --update
```

Tool names: `gcc`, `g++`, `make`, `gdb` (all the C/C++ toolchain),
`cmake`, `ninja`, `git`, `npp`, `browser`.

Notes:

- Python packages go into the Python on the USB only. `PYTHONNOUSERSITE`
  is set so the PC's own Python packages are never read or changed.
- A tool update downloads the latest release and swaps it in only when it
  is newer than the installed one. Notepad++ keeps its settings and plugins.
  Python itself is pinned to one version; update its packages instead.
- Repos cloned into `workspace/` are marked as safe for Git, because
  exFAT does not record file owners.

## Updating

- **Tools:** press **Update tools** in the launcher, or run
  `getpkg --update --tool`.
- **Python packages:** `getpkg --update --python`.
- **DEV-USB itself:** replace `DEV-USB.exe` on the drive with a newer
  build. The terminal script and `getpkg` refresh themselves on the next start.

## Folder layout on the USB

```
DEV-USB/
  DEV-USB.exe     launcher
  terminal.cmd    Repo / Package Terminal
  lib/            helper scripts used by getpkg
  bin/            python, git, notepadpp, browser, mingw, cmake, ninja
  data/           settings, Git config, pip cache
  workspace/      your repos and projects
```

## Building the exe

```
build.bat
```

Needs Python with Tkinter and `pip install pyinstaller`. The result is
`dist/DEV-USB.exe`; copy it to `bin/` to keep the repo's copy current.
`start.bat` runs a plain text menu instead of the window, using the
Python installed on the USB.

## Goals

- Portability
- Simplicity
- Minimal dependencies (Python standard library only)
- No administrator privileges required
- Offline development support once installed

## Platform Support

- Windows
- Linux (future)

## Project Status

Early development. Downloads come from python.org, pypa.io and GitHub over
HTTPS; they are not checksum-verified yet.

## Author

Developed by xqlnt.

---

```bash
dev-usb:~$ echo "cool"
cool
```
