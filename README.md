# xUSB

## Overview

xUSB is a portable development environment that runs directly
from a USB drive without requiring system-wide installation or
administrator privileges.

## Features

- Pick a USB drive in a small Tkinter window and install onto it
- Portable Python (with pip)
- Portable Git
- Notepad++ (portable mode)
- Portable web browser (ungoogled Chromium)
- C/C++ toolchain installed by default: gcc, g++, make, gdb (w64devkit)
- Add CMake, Ninja, Java, Node.js, Go and Rust later with `getpkg`
- Separate Repo / Package Terminal for cloning repos and installing packages
- One-click update for tools; `getpkg --update` for packages
- System information

## Quick start

1. Run `bin/xUSB.exe` on any Windows PC.
2. Choose your USB drive, tick the tools you want and press **Install**.
   Everything goes into a `xUSB` folder on the drive; nothing else on
   the drive is touched.
3. From then on run `xUSB.exe` from the USB to launch the tools.

The default selection is Python, Git, Notepad++, the browser and the
C/C++ toolchain. CMake, Ninja, Java, Node.js, Go and Rust are optional:
tick them in the installer window or add them later with `getpkg`.

## Disk space

The installer window shows how much room the ticked tools need and how
much the chosen drive has, and will not start if it is not enough. Rough
sizes once installed:

| Tool                       | Installed |
| -------------------------- | --------- |
| Python (with pip)          | 0.15 GB   |
| Git                        | 1.6 GB    |
| Notepad++                  | 0.05 GB   |
| Browser                    | 0.45 GB   |
| C/C++ toolchain            | 0.8 GB    |
| CMake / Ninja              | 0.2 GB    |
| Java (JDK 21)              | 0.4 GB    |
| Node.js                    | 0.15 GB   |
| Go                         | 0.3 GB    |
| Rust (clippy, rustfmt)     | 1.2 GB    |

A tool is downloaded to a temporary file first, so leave about 0.3 GB
extra. `getpkg` and **Update tools** make the same check before they
download anything. Use a drive of 8 GB or more for everything.

## Repo / Package Terminal

The **Repo / Package Terminal** button opens a separate console (or run
`terminal.cmd`, double-click works too) with every installed tool on `PATH`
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
getpkg --tool cmake ninja java
getpkg --tool rust
getpkg --update
```

Tool names:

| Name                                   | Installs                                      |
| -------------------------------------- | --------------------------------------------- |
| `gcc`, `g++`, `make`, `gdb`, `mingw`   | C/C++ toolchain (w64devkit)                   |
| `cmake`, `ninja`                       | CMake, Ninja                                  |
| `java`, `javac`, `jdk`                 | Eclipse Temurin JDK 21                        |
| `node`, `npm`, `nodejs`                | Node.js LTS with npm                          |
| `go`, `golang`                         | Go                                            |
| `rust`, `cargo`, `rustc`, `rustup`     | Rust (rustup, GNU toolchain, with clippy and rustfmt) |
| `git`, `npp`, `browser`                | Git, Notepad++, the browser                   |

Rust uses the GNU toolchain so it links with the bundled gcc; install the
C/C++ toolchain first. Nothing is added to the PC's `PATH` or registry:
`JAVA_HOME`, `CARGO_HOME`, `GOPATH` and the npm folders all point into
`xUSB/`. A Rust update runs `rustup update`. xUSB writes `cargo/config.toml` so `cargo build` links without extra setup.

Notes:

- Python packages go into the Python on the USB only. `PYTHONNOUSERSITE`
  is set so the PC's own Python packages are never read or changed.
- A tool update downloads the latest release and swaps it in only when it
  is newer than the installed one. Notepad++ keeps its settings and plugins.
  Python itself is pinned to one version; update its packages instead.
- Repos cloned into `workspace/` are marked as safe for Git, because
  exFAT does not record file owners.

## Logins

Logins made inside xUSB stay on the drive, so they follow it to other PCs:

- **Git:** `data/home/.gitconfig` makes Git use its `store` helper, so
  your username and token are kept in `data/home/.git-credentials`
  instead of the PC's Credential Manager. Log in once on the USB.
- **npm:** `npm login` writes to `data/npmrc`.
- **Cargo and Go:** their settings live under `bin/rust` and `data/go`.

Two things to know:

- The credentials file is plain text on the drive. Anyone who has the USB
  can read it, so use a token with the fewest rights and remove
  `data/home/.git-credentials` before lending the drive.
- The browser's saved passwords and cookies do **not** carry to another
  PC: Chromium encrypts them with the Windows account of the PC they
  were saved on. Use a password manager extension for logins you need everywhere.

## Updating

- **Tools:** press **Update tools** in the launcher, or run
  `getpkg --update --tool`.
- **Python packages:** `getpkg --update --python`.
- **xUSB itself:** replace `xUSB.exe` on the drive with a newer
  build. The terminal script and `getpkg` refresh themselves on the next start.

## Folder layout on the USB

```
xUSB/
  xUSB.exe        launcher
  terminal.cmd    Repo / Package Terminal
  lib/            helper scripts used by getpkg
  bin/            python, git, notepadpp, browser, mingw, cmake, ninja,
                  java, node, go, rust
  data/           settings, Git config, pip, npm and Go caches
  workspace/      your repos and projects
```

## Building the exe

```
build.bat
```

Needs Python with Tkinter and `pip install pyinstaller`. The result is
`dist/xUSB.exe`; copy it to `bin/` to keep the repo's copy current.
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
xusb:~$ echo "cool"
cool
```
