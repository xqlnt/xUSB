"""Downloads the portable tools into bin/. No administrator rights needed."""
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

import config

PYTHON_VERSION = "3.13.5"
GET_PIP_URL = "https://bootstrap.pypa.io/get-pip.py"
HEADERS = {"User-Agent": "DEV-USB"}
NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # no console flash from the GUI


def emit(message):
    print(message)


def on_progress(done, total):
    shown = f"{done * 100 // total}%" if total else f"{done >> 20} MB"
    print(f"\r  Downloading... {shown}", end="", flush=True)


def open_url(url):
    request = urllib.request.Request(url, headers=HEADERS)
    return urllib.request.urlopen(request, timeout=60)


def github_asset(repo, suffix):
    """Return the download URL of the latest release asset ending in suffix."""
    with open_url(f"https://api.github.com/repos/{repo}/releases/latest") as response:
        release = json.load(response)
    for asset in release["assets"]:
        if asset["name"].endswith(suffix):
            return asset["browser_download_url"]
    raise RuntimeError(f"No '{suffix}' file in the latest release of {repo}")


def download_url(key):
    if key == "python":
        return (f"https://www.python.org/ftp/python/{PYTHON_VERSION}/"
                f"python-{PYTHON_VERSION}-embed-amd64.zip")
    if key == "git":
        return github_asset("git-for-windows/git", "64-bit.7z.exe")
    if key == "notepadpp":
        return github_asset("notepad-plus-plus/notepad-plus-plus", "portable.x64.zip")
    return github_asset("ungoogled-software/ungoogled-chromium-windows",
                        "windows_x64.zip")


def download(url, destination):
    with open_url(url) as response, open(destination, "wb") as file:
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        while chunk := response.read(1024 * 256):
            file.write(chunk)
            done += len(chunk)
            on_progress(done, total)
    if total and done != total:
        raise RuntimeError("Download was incomplete")


def extract(archive, target):
    if archive.name.endswith(".exe"):  # PortableGit is a self-extracting archive
        subprocess.run([str(archive), f"-o{target}", "-y"], check=True,
                       creationflags=NO_WINDOW)
        return
    with zipfile.ZipFile(archive) as zipped:
        zipped.extractall(target)
    # Some zips wrap everything in one folder; move its contents up.
    entries = list(target.iterdir())
    if len(entries) == 1 and entries[0].is_dir():
        inner = entries[0].rename(target / "_inner")
        for item in list(inner.iterdir()):
            item.rename(target / item.name)
        inner.rmdir()


def enable_pip(downloads):
    """The embeddable Python ships without pip, so add it."""
    folder = config.BIN / "python"
    for pth in folder.glob("python*._pth"):
        pth.write_text(pth.read_text().replace("#import site", "import site"))
    script = downloads / "get-pip.py"
    download(GET_PIP_URL, script)
    emit("  Installing pip...")
    subprocess.run([str(config.tool_path("python")), str(script),
                    "--no-warn-script-location"], check=True, cwd=folder,
                   creationflags=NO_WINDOW, stdout=subprocess.DEVNULL)


def after_install(key, downloads):
    if key == "notepadpp":  # keeps settings next to the exe
        (config.BIN / "notepadpp" / "doLocalConf.xml").touch()
    elif key == "python":
        try:
            enable_pip(downloads)
        except Exception as error:  # Python itself is fine without pip
            emit(f"  pip could not be installed: {error}")


def install(key):
    name = config.TOOLS[key][0]
    if config.is_installed(key):
        emit(f"{name} is already installed.")
        return True

    emit(f"Installing {name}")
    downloads = config.BIN / "_downloads"
    target = config.BIN / key
    staging = config.BIN / f"_{key}"
    archive = downloads / (f"{key}.7z.exe" if key == "git" else f"{key}.zip")
    try:
        downloads.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir()
        download(download_url(key), archive)
        emit("  Extracting...")
        extract(archive, staging)
        shutil.rmtree(target, ignore_errors=True)
        staging.rename(target)
        if not config.is_installed(key):
            raise RuntimeError(f"{config.tool_path(key).name} was not found")
        after_install(key, downloads)
    except Exception as error:  # one failed tool must not stop the others
        emit(f"  Failed: {error}")
        return False
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(downloads, ignore_errors=True)
    emit("  Done.")
    return True


def setup(keys):
    if sys.platform != "win32":
        emit("Setup currently supports Windows only.")
        return False
    config.WORKSPACE.mkdir(parents=True, exist_ok=True)
    results = [install(key) for key in keys]
    if config.has_install():
        config.save({"setup_done": True})
    return all(results)
