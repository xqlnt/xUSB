"""Starts the portable tools, keeping their settings on the drive."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import config

NEW_CONSOLE = 0x00000010 if os.name == "nt" else 0

TERMINAL_SCRIPT = r"""@echo off
rem Double-clicking runs this with cmd /c, which closes the window at the end.
rem Reopen in a window that stays (cmd /k) and keeps the doskey commands.
if not "%DEVUSB_TERMINAL%"=="1" (
    set "DEVUSB_TERMINAL=1"
    start "DEV-USB Terminal" cmd /k "%~f0"
    exit /b
)
title DEV-USB Terminal
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"
set "DEVUSB_ROOT=%ROOT%"
set "PATH=%ROOT%\bin\python;%ROOT%\bin\python\Scripts;%ROOT%\bin\git\cmd;%ROOT%\bin\mingw\bin;%ROOT%\bin\cmake\bin;%ROOT%\bin\ninja;%PATH%"
set "HOME=%ROOT%\data\home"
set "PYTHONNOUSERSITE=1"
set "PIP_CACHE_DIR=%ROOT%\data\pip-cache"
if not exist "%HOME%" mkdir "%HOME%"
if not exist "%ROOT%\workspace" mkdir "%ROOT%\workspace"
rem exFAT does not record file owners, so trust the repos cloned into workspace.
set "JAVA_HOME=%ROOT%\bin\java"
set "RUSTUP_HOME=%ROOT%\bin\rust\rustup"
set "CARGO_HOME=%ROOT%\bin\rust\cargo"
set "GOPATH=%ROOT%\data\go"
set "GOCACHE=%ROOT%\data\go-cache"
set "NPM_CONFIG_PREFIX=%ROOT%\data\npm"
set "NPM_CONFIG_CACHE=%ROOT%\data\npm-cache"
set "PATH=%ROOT%\data\npm;%PATH%"
set "GROOT=%ROOT:\=/%"
set "GIT_CONFIG_COUNT=1"
set "GIT_CONFIG_KEY_0=safe.directory"
set "GIT_CONFIG_VALUE_0=%GROOT%/workspace/*"
cd /d "%ROOT%\workspace"
doskey getrepo=git clone $*
doskey getpkg=python "%ROOT%\lib\getpkg.py" $*
doskey pkgs=python "%ROOT%\lib\getpkg.py" --list
echo.
echo  DEV-USB Terminal - repos, packages and build tools
echo.
echo    getrepo ^<url^>              clone a repo into workspace
echo    getpkg ^<name^>              install a Python package or a tool
echo    getpkg --python ^<name^>     install a Python package
echo    getpkg --tool ^<name^>       install a tool: cmake, ninja, java, node, go, rust
echo    getpkg --update [name]      update packages and tools
echo    getpkg --list               show what is installed
echo.
"""


def source_dir():
    """Folder holding this program's .py files (bundled inside the exe)."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "src"
    return Path(__file__).resolve().parent


def prepare():
    """Write terminal.cmd and copy the helper scripts that getpkg needs."""
    config.ROOT.mkdir(parents=True, exist_ok=True)
    path = config.ROOT / "terminal.cmd"
    path.write_bytes(TERMINAL_SCRIPT.replace("\n", "\r\n").encode("ascii"))
    lib = config.ROOT / "lib"
    lib.mkdir(exist_ok=True)
    for script in source_dir().glob("*.py"):
        shutil.copy2(script, lib / script.name)
    return path


def environment():
    env = os.environ.copy()
    paths = [config.BIN / folder for folder in config.PATH_DIRS]
    env["PATH"] = os.pathsep.join([str(p) for p in paths] + [env.get("PATH", "")])
    home = config.DATA / "home"
    home.mkdir(parents=True, exist_ok=True)
    env["HOME"] = str(home)  # Git settings stay on the drive
    env["PYTHONNOUSERSITE"] = "1"  # never touch the PC's own Python packages
    env.update(JAVA_HOME=str(config.BIN / "java"),
               RUSTUP_HOME=str(config.BIN / "rust" / "rustup"),
               CARGO_HOME=str(config.BIN / "rust" / "cargo"),
               GOPATH=str(config.DATA / "go"), GOCACHE=str(config.DATA / "go-cache"),
               NPM_CONFIG_PREFIX=str(config.DATA / "npm"),
               NPM_CONFIG_CACHE=str(config.DATA / "npm-cache"))
    env["GIT_CONFIG_COUNT"] = "1"
    env["GIT_CONFIG_KEY_0"] = "safe.directory"
    env["GIT_CONFIG_VALUE_0"] = config.WORKSPACE.as_posix() + "/*"
    return env


def open_terminal():
    """A separate console for cloning repos and installing packages."""
    script = prepare()
    env = dict(os.environ, DEVUSB_TERMINAL="1")  # already a console that stays open
    subprocess.Popen(f'cmd.exe /k "{script}"', cwd=config.ROOT, env=env,
                     creationflags=NEW_CONSOLE)


def launch(key, inline=False):
    """Start a tool. inline=True runs the Python shell in the current console."""
    name = config.TOOLS[key][0]
    if key == "python" and not config.is_installed(key) \
            and not getattr(sys, "frozen", False):
        command = [sys.executable]
    elif config.is_installed(key):
        command = [str(config.tool_path(key))]
    else:
        return f"{name} is not installed."

    config.WORKSPACE.mkdir(parents=True, exist_ok=True)
    if key == "git":
        command.append(f"--cd={config.WORKSPACE}")
    elif key == "browser":
        command.append(f"--user-data-dir={config.DATA / 'browser'}")

    try:
        if key == "python" and inline:
            subprocess.run(command, cwd=config.WORKSPACE, env=environment())
        else:
            flags = NEW_CONSOLE if key == "python" else 0
            subprocess.Popen(command, cwd=config.WORKSPACE, env=environment(),
                             creationflags=flags)
        return f"{name} started."
    except OSError as error:
        return f"Could not start {name}: {error}"
