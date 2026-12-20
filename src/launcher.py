"""Starts the portable tools, keeping their settings on the drive."""
import os
import subprocess
import sys

import config

NEW_CONSOLE = 0x00000010 if os.name == "nt" else 0

TERMINAL_SCRIPT = r"""@echo off
title DEV-USB Terminal
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"
set "PATH=%ROOT%\bin\python;%ROOT%\bin\python\Scripts;%ROOT%\bin\git\cmd;%PATH%"
set "HOME=%ROOT%\data\home"
set "PIP_CACHE_DIR=%ROOT%\data\pip-cache"
if not exist "%HOME%" mkdir "%HOME%"
if not exist "%ROOT%\workspace" mkdir "%ROOT%\workspace"
rem exFAT does not record file owners, so trust the repos cloned into workspace.
set "GROOT=%ROOT:\=/%"
set "GIT_CONFIG_COUNT=1"
set "GIT_CONFIG_KEY_0=safe.directory"
set "GIT_CONFIG_VALUE_0=%GROOT%/workspace/*"
cd /d "%ROOT%\workspace"
doskey getrepo=git clone $*
doskey getpkg=python -m pip install $*
doskey pkgs=python -m pip list
echo.
echo  DEV-USB Terminal - download repos and packages
echo.
echo    getrepo ^<url^>   clone a repo into workspace
echo    getpkg  ^<name^>  install a Python package
echo    pkgs              list installed packages
echo.
"""


def write_terminal_script():
    config.ROOT.mkdir(parents=True, exist_ok=True)
    path = config.ROOT / "terminal.cmd"
    path.write_text(TERMINAL_SCRIPT.replace("\n", "\r\n"), encoding="ascii")
    return path


def environment():
    env = os.environ.copy()
    paths = [config.BIN / "python", config.BIN / "git" / "cmd"]
    env["PATH"] = os.pathsep.join([str(p) for p in paths] + [env.get("PATH", "")])
    home = config.DATA / "home"
    home.mkdir(parents=True, exist_ok=True)
    env["HOME"] = str(home)  # Git settings stay on the drive
    env["GIT_CONFIG_COUNT"] = "1"
    env["GIT_CONFIG_KEY_0"] = "safe.directory"
    env["GIT_CONFIG_VALUE_0"] = config.WORKSPACE.as_posix() + "/*"
    return env


def open_terminal():
    """A separate console for cloning repos and installing packages."""
    script = write_terminal_script()
    subprocess.Popen(f'cmd.exe /k "{script}"', cwd=config.ROOT,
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
