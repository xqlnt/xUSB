"""Downloads the portable tools into bin/. No administrator rights needed."""
import json
import platform
import shutil
import subprocess
import urllib.request
import zipfile

import config

PYTHON_VERSION = "3.13.5"
HEADERS = {"User-Agent": "DEV-USB"}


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
    if key == "vscode":
        return "https://update.code.visualstudio.com/latest/win32-x64-archive/stable"
    return github_asset("ungoogled-software/ungoogled-chromium-windows",
                        "windows_x64.zip")


def download(url, destination):
    with open_url(url) as response, open(destination, "wb") as file:
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        while chunk := response.read(1024 * 256):
            file.write(chunk)
            done += len(chunk)
            progress = f"{done * 100 // total}%" if total else f"{done >> 20} MB"
            print(f"\r  Downloading... {progress}", end="", flush=True)
    print()
    if total and done != total:
        raise RuntimeError("Download was incomplete")


def extract(archive, target):
    if archive.name.endswith(".exe"):  # PortableGit is a self-extracting archive
        subprocess.run([str(archive), f"-o{target}", "-y"], check=True)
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


def install(key):
    name = config.TOOLS[key][0]
    if config.is_installed(key):
        print(f"{name} is already installed.")
        return True

    print(f"Installing {name}")
    downloads = config.BIN / "_downloads"
    target = config.BIN / key
    staging = config.BIN / f"_{key}"
    archive = downloads / (f"{key}.7z.exe" if key == "git" else f"{key}.zip")
    try:
        downloads.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir()
        download(download_url(key), archive)
        print("  Extracting...")
        extract(archive, staging)
        if key == "vscode":
            (staging / "data").mkdir(exist_ok=True)  # turns on portable mode
        shutil.rmtree(target, ignore_errors=True)
        staging.rename(target)
        if not config.is_installed(key):
            raise RuntimeError(f"{config.tool_path(key).name} was not found")
    except Exception as error:  # one failed tool must not stop the others
        print(f"  Failed: {error}")
        return False
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(downloads, ignore_errors=True)
    print("  Done.")
    return True


def setup(keys):
    if platform.system() != "Windows":
        print("Setup currently supports Windows only.")
        return False
    config.WORKSPACE.mkdir(parents=True, exist_ok=True)
    results = [install(key) for key in keys]
    installed = [key for key in config.TOOLS if config.is_installed(key)]
    if installed or not keys:
        config.save({"setup_done": True})
    return all(results)
