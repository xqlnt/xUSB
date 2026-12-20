"""DEV-USB menu."""
import os
import sys

# The embeddable Python does not add the script folder to the import path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
import installer
import launcher
import system

HEADER = "DEV-USB\nYour development environment.\n"

SETUP_MENU = """[1] Auto Setup
[2] Custom Setup
[0] Exit
"""

MAIN_MENU = """[1] Launch Notepad++
[2] Python Shell
[3] Git Terminal
[4] Web Browser
[5] System Information
[6] Setup
[7] Repo/Package Terminal
[0] Exit
"""

LAUNCHERS = {"1": "notepadpp", "2": "python", "3": "git", "4": "browser"}


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def custom_setup():
    keys = []
    for key, (name, _) in config.TOOLS.items():
        if input(f"Install {name}? [y/N] ").strip().lower() == "y":
            keys.append(key)
    if keys:
        installer.setup(keys)
    else:
        print("Nothing selected.")


def main():
    show_setup = not config.load().get("setup_done")

    while True:
        clear()
        print(HEADER)
        print(SETUP_MENU if show_setup else MAIN_MENU)
        choice = input("dev-usb > ").strip()

        if choice == "0":
            break
        if show_setup and choice == "1":
            installer.setup(list(config.DEFAULT))
        elif show_setup and choice == "2":
            custom_setup()
        elif not show_setup and choice in LAUNCHERS:
            print(launcher.launch(LAUNCHERS[choice], inline=True))
        elif not show_setup and choice == "5":
            system.show()
        elif not show_setup and choice == "7":
            launcher.open_terminal()
        elif not show_setup and choice == "6":
            show_setup = True
            continue
        else:
            print("Invalid option.")

        input("\nPress Enter to continue...")
        show_setup = not config.load().get("setup_done")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
