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
RUSTUP_URL = ("https://static.rust-lang.org/rustup/dist/"
              "x86_64-pc-windows-gnu/rustup-init.exe")
HEADERS = {"User-Agent": "xUSB"}
NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # no console flash from the GUI


def emit(message):
    print(message)


def on_progress(done, total):
    shown = f"{done * 100 // total}%" if total else f"{done >> 20} MB"
    print(f"\r  Downloading... {shown}", end="", flush=True)


def open_url(url):
    request = urllib.request.Request(url, headers=HEADERS)
    return urllib.request.urlopen(request, timeout=60)


def github_asset(repo, suffix, prefix=""):
    """Return the download URL of the latest release asset ending in suffix."""
    with open_url(f"https://api.github.com/repos/{repo}/releases/latest") as response:
        release = json.load(response)
    for asset in release["assets"]:
        if asset["name"].startswith(prefix) and asset["name"].endswith(suffix):
            return asset["browser_download_url"]
    raise RuntimeError(f"No '{prefix}*{suffix}' file in the latest release of {repo}")


def json_from(url):
    with open_url(url) as response:
        return json.load(response)


def java_url():
    """Latest Temurin 21 JDK zip, as a stable GitHub release link."""
    releases = json_from("https://api.adoptium.net/v3/assets/latest/21/hotspot"
                         "?architecture=x64&image_type=jdk&os=windows")
    for release in releases:
        link = release["binary"]["package"]["link"]
        if link.endswith(".zip"):
            return link
    raise RuntimeError("No Temurin JDK 21 zip found")


def node_url():
    for release in json_from("https://nodejs.org/dist/index.json"):
        if release.get("lts") and "win-x64-zip" in release["files"]:
            version = release["version"]
            return f"https://nodejs.org/dist/{version}/node-{version}-win-x64.zip"
    raise RuntimeError("No Node.js LTS release found")


def go_url():
    for release in json_from("https://go.dev/dl/?mode=json"):
        for file in release["files"]:
            if (file["os"], file["arch"], file["kind"]) == ("windows", "amd64", "archive"):
                return "https://go.dev/dl/" + file["filename"]
    raise RuntimeError("No Go release found")


def download_url(key):
    if key == "python":
        return (f"https://www.python.org/ftp/python/{PYTHON_VERSION}/"
                f"python-{PYTHON_VERSION}-embed-amd64.zip")
    if key == "git":
        return github_asset("git-for-windows/git", "64-bit.7z.exe")
    if key == "notepadpp":
        return github_asset("notepad-plus-plus/notepad-plus-plus", "portable.x64.zip")
    if key == "mingw":
        return github_asset("skeeto/w64devkit", ".7z.exe", prefix="w64devkit-x64-")
    if key == "cmake":
        return github_asset("Kitware/CMake", "windows-x86_64.zip")
    if key == "ninja":
        return github_asset("ninja-build/ninja", "ninja-win.zip")
    if key == "java":
        return java_url()
    if key == "node":
        return node_url()
    if key == "go":
        return go_url()
    if key == "rust":
        return RUSTUP_URL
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
    if archive.name.endswith(".exe"):  # Git and w64devkit are self-extracting 7z
        subprocess.run([str(archive), f"-o{target}", "-y"], check=True,
                       creationflags=NO_WINDOW)
    else:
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
    env = dict(os.environ, PYTHONNOUSERSITE="1")
    subprocess.run([str(config.tool_path("python")), str(script),
                    "--no-warn-script-location"], check=True, cwd=folder, env=env,
                   creationflags=NO_WINDOW, stdout=subprocess.DEVNULL)


def after_install(key, downloads):
    if key == "notepadpp":  # keeps settings next to the exe
        (config.BIN / "notepadpp" / "doLocalConf.xml").touch()
    elif key == "python":
        try:
            enable_pip(downloads)
        except Exception as error:  # Python itself is fine without pip
            emit(f"  pip could not be installed: {error}")


# Files and folders kept when a tool is updated (its own settings).
KEEP = {
    "notepadpp": ["config.xml", "shortcuts.xml", "session.xml", "stylers.xml",
                  "contextMenu.xml", "userDefineLang.xml", "plugins", "backup"],
}


def copy_keep(key, old, new):
    for name in KEEP.get(key, []):
        source = old / name
        if source.is_dir():
            shutil.copytree(source, new / name, dirs_exist_ok=True)
        elif source.is_file():
            shutil.copy2(source, new / name)


def remember(key, url):
    settings = config.load()
    settings.setdefault("versions", {})[key] = url
    settings["setup_done"] = True
    config.save(settings)


MB = 1024 * 1024


def space_needed(keys):
    """Bytes the drive needs to install these tools, margin included."""
    keys = [k for k in keys if not config.is_installed(k)]
    if not keys:
        return 0
    installed = sum(config.SIZES[k][1] for k in keys)
    biggest_download = max(config.SIZES[k][0] for k in keys)
    return (installed + biggest_download + config.SPACE_MARGIN_MB) * MB


def free_space():
    folder = config.ROOT
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    return shutil.disk_usage(folder).free


def enough_space(keys):
    """Report and return False when the drive cannot hold the tools."""
    need, free = space_needed(keys), free_space()
    if need > free:
        emit(f"  Not enough space: about {need / 1024 / MB:.1f} GB needed, "
             f"{free / 1024 / MB:.1f} GB free on {config.ROOT.anchor}")
        return False
    return True


def enough_space_to_replace(key):
    """An update keeps the old copy until the new one is ready."""
    need = (config.SIZES[key][0] + config.SIZES[key][1] + config.SPACE_MARGIN_MB) * MB
    if need > free_space():
        emit(f"  Not enough space to update {config.TOOLS[key][0]}: "
             f"about {need / 1024 / MB:.1f} GB needed, "
             f"{free_space() / 1024 / MB:.1f} GB free")
        return False
    return True


def run_logged(command, env=None, cwd=None):
    """Run a program and pass its output lines to emit()."""
    process = subprocess.Popen(command, env=env, cwd=cwd, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               creationflags=NO_WINDOW)
    for line in process.stdout:
        line = line.rstrip()
        if line:
            emit("  " + line)
    return process.wait()


def rust_env():
    folder = config.BIN / "rust"
    return dict(os.environ, RUSTUP_HOME=str(folder / "rustup"),
                CARGO_HOME=str(folder / "cargo"),
                PATH=os.pathsep.join([str(folder / "cargo" / "bin"),
                                      str(config.BIN / "mingw" / "bin"),
                                      os.environ.get("PATH", "")]))


CARGO_CONFIG = """# Written by xUSB: link with Rust's own MinGW libraries, so the
# w64devkit gcc is enough (it has no libgcc_eh).
[target.x86_64-pc-windows-gnu]
rustflags = ["-C", "link-self-contained=yes"]
"""


def write_cargo_config():
    path = config.BIN / "rust" / "cargo" / "config.toml"
    if not path.exists():  # never overwrite the user's own settings
        path.write_text(CARGO_CONFIG, encoding="utf-8")


def install_rust(installed, update):
    """rustup installs into bin/rust; nothing is added to the PC's PATH or registry."""
    rustup = config.BIN / "rust" / "cargo" / "bin" / "rustup.exe"
    try:
        if installed:
            emit("Updating Rust")
            ok = run_logged([str(rustup), "update"], env=rust_env()) == 0
        else:
            emit("Installing Rust with clippy and rustfmt (GNU toolchain; needs the C/C++ toolchain to link)")
            downloads = config.BIN / "_downloads"
            downloads.mkdir(parents=True, exist_ok=True)
            setup_exe = downloads / "rustup-init.exe"
            try:
                download(RUSTUP_URL, setup_exe)
                (config.BIN / "rust").mkdir(exist_ok=True)
                ok = run_logged([str(setup_exe), "-y", "--default-host",
                                 "x86_64-pc-windows-gnu", "--profile", "minimal",
                                 "-c", "clippy", "-c", "rustfmt",
                                 "--no-modify-path"], env=rust_env()) == 0
            finally:
                shutil.rmtree(downloads, ignore_errors=True)
        ok = ok and config.is_installed("rust")
        if ok:
            write_cargo_config()
    except Exception as error:
        emit(f"  Failed: {error}")
        return False
    emit("  Done." if ok else "  Failed: rustup reported an error")
    return ok


def install(key, update=False):
    name = config.TOOLS[key][0]
    installed = config.is_installed(key)
    if installed and not update:
        emit(f"{name} is already installed.")
        return True
    if installed and key == "python":
        emit("Python is pinned to one version. Update its packages with "
             "getpkg --update --python")
        return True

    if not enough_space([key] if not installed else []) or (
            installed and not enough_space_to_replace(key)):
        return False
    if key == "rust":
        return install_rust(installed, update)

    emit(f"{'Updating' if installed else 'Installing'} {name}")
    downloads = config.BIN / "_downloads"
    target = config.BIN / key
    staging = config.BIN / f"_{key}"
    old = config.BIN / f"_{key}_old"
    try:
        url = download_url(key)
        if installed and config.load().get("versions", {}).get(key) == url:
            emit("  Already up to date.")
            return True
        archive = downloads / (f"{key}.7z.exe" if url.lower().endswith(".exe")
                               else f"{key}.zip")
        downloads.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir()
        download(url, archive)
        emit("  Extracting...")
        extract(archive, staging)
        if installed:
            copy_keep(key, target, staging)
        shutil.rmtree(old, ignore_errors=True)
        if target.exists():
            target.rename(old)  # fails if the tool is running; nothing is lost
        try:
            staging.rename(target)
        except OSError:
            if old.exists():
                old.rename(target)
            raise
        shutil.rmtree(old, ignore_errors=True)
        if not config.is_installed(key):
            raise RuntimeError(f"{config.tool_path(key).name} was not found")
        remember(key, url)
        after_install(key, downloads)
    except Exception as error:  # one failed tool must not stop the others
        emit(f"  Failed: {error}")
        return False
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(downloads, ignore_errors=True)
    emit("  Done.")
    return True


def setup(keys, update=False):
    if sys.platform != "win32":
        emit("Setup currently supports Windows only.")
        return False
    config.WORKSPACE.mkdir(parents=True, exist_ok=True)
    results = [install(key, update) for key in keys]
    return all(results)
