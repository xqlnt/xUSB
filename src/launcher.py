"""Starts the portable tools, keeping their settings on the drive."""
import os
import subprocess
import sys

import config


def environment():
    env = os.environ.copy()
    paths = [config.BIN / "python", config.BIN / "git" / "cmd"]
    env["PATH"] = os.pathsep.join([str(p) for p in paths] + [env.get("PATH", "")])
    home = config.DATA / "home"
    home.mkdir(parents=True, exist_ok=True)
    env["HOME"] = str(home)  # Git settings stay on the drive
    return env


def launch(key):
    name = config.TOOLS[key][0]
    # The Python shell can fall back to the Python running this menu.
    if key == "python" and not config.is_installed(key):
        command = [sys.executable]
    elif config.is_installed(key):
        command = [str(config.tool_path(key))]
    else:
        print(f"{name} is not installed. Choose [6] Setup from the menu.")
        return

    config.WORKSPACE.mkdir(parents=True, exist_ok=True)
    if key == "vscode":
        command.append(str(config.WORKSPACE))
    elif key == "git":
        command.append(f"--cd={config.WORKSPACE}")
    elif key == "browser":
        command.append(f"--user-data-dir={config.DATA / 'browser'}")

    try:
        if key == "python":  # runs inside this window until exit()
            subprocess.run(command, cwd=config.WORKSPACE, env=environment())
        else:
            subprocess.Popen(command, cwd=config.WORKSPACE, env=environment())
            print(f"{name} started.")
    except OSError as error:
        print(f"Could not start {name}: {error}")
