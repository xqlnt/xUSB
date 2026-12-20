"""xUSB window: install onto a USB drive, then launch the tools from it."""
import ctypes
import os
import queue
import shutil
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

import config
import installer
import launcher
import system

FOLDER = "xUSB"
GB = 1024 ** 3


def list_drives(show_all):
    """Removable drives (and, if asked, other non-system drives) as dicts."""
    kernel = ctypes.windll.kernel32
    system_drive = os.environ.get("SystemDrive", "C:")[0].upper()
    mask = kernel.GetLogicalDrives()
    drives = []
    for index in range(26):
        letter = chr(65 + index)
        root = f"{letter}:\\"
        if not mask >> index & 1 or letter == system_drive:
            continue
        kind = kernel.GetDriveTypeW(root)  # 2 = removable, 3 = fixed
        if kind != 2 and not (show_all and kind == 3):
            continue
        total, free = ctypes.c_ulonglong(), ctypes.c_ulonglong()
        if not kernel.GetDiskFreeSpaceExW(root, ctypes.byref(free),
                                          ctypes.byref(total), None) or not total.value:
            continue  # empty card reader
        label = ctypes.create_unicode_buffer(261)
        kernel.GetVolumeInformationW(root, label, 261, None, None, None, None, 0)
        drives.append({
            "root": root, "free": free.value, "total": total.value,
            "text": f"{letter}:  {label.value or 'No label'}  -  "
                    f"{free.value / GB:.1f} GB free of {total.value / GB:.1f} GB",
        })
    return drives


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("xUSB")
        self.geometry("680x580")
        self.minsize(560, 460)
        self.events = queue.Queue()
        self.drives = []
        self.busy = False
        self.frame = None
        installer.emit = lambda text: self.events.put(("log", text))
        installer.on_progress = lambda done, total: self.events.put(("progress", done, total))
        self.after(100, self.poll)
        self.show_launcher() if config.has_install() else self.show_installer()

    # -- shared -------------------------------------------------------
    def switch(self):
        if self.frame:
            self.frame.destroy()
        self.frame = ttk.Frame(self, padding=14)
        self.frame.pack(fill="both", expand=True)
        ttk.Label(self.frame, text="xUSB",
                  font=("Segoe UI", 18, "bold")).pack(anchor="w")

    def poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "log":
                    self.write_log(event[1])
                elif event[0] == "progress":
                    self.set_progress(event[1], event[2])
                elif event[0] == "done":
                    self.install_done(event[1])
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def write_log(self, text):
        if getattr(self, "log", None) and self.log.winfo_exists():
            self.log.configure(state="normal")
            self.log.insert("end", text + "\n")
            self.log.see("end")
            self.log.configure(state="disabled")

    def set_progress(self, done, total):
        if getattr(self, "bar", None) and self.bar.winfo_exists():
            self.bar.configure(mode="determinate" if total else "indeterminate")
            if total:
                self.bar["value"] = done * 100 / total

    # -- installer ----------------------------------------------------
    def show_installer(self):
        self.switch()
        f = self.frame
        ttk.Label(f, text="Install onto a USB drive").pack(anchor="w", pady=(0, 10))

        row = ttk.Frame(f)
        row.pack(fill="x")
        self.drive_box = ttk.Combobox(row, state="readonly")
        self.drive_box.pack(side="left", fill="x", expand=True)
        self.drive_box.bind("<<ComboboxSelected>>", lambda event: self.update_space())
        ttk.Button(row, text="Refresh", command=self.refresh_drives).pack(side="left", padx=(6, 0))
        self.show_all = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Show other drives too (never the system drive)",
                        variable=self.show_all, command=self.refresh_drives
                        ).pack(anchor="w", pady=(4, 10))

        box = ttk.LabelFrame(f, text="Install", padding=8)
        box.pack(fill="x")
        self.choices = {}
        for number, (key, (name, _)) in enumerate(config.TOOLS.items()):
            self.choices[key] = tk.BooleanVar(value=key in config.DEFAULT)
            ttk.Checkbutton(box, text=name, variable=self.choices[key],
                            command=self.update_space).grid(
                row=number // 2, column=number % 2, sticky="w", padx=(0, 24))

        self.space_label = ttk.Label(f)
        self.space_label.pack(anchor="w", pady=(8, 0))
        self.install_button = ttk.Button(f, text="Install", command=self.start_install)
        self.install_button.pack(anchor="w", pady=10)
        self.bar = ttk.Progressbar(f, maximum=100)
        self.bar.pack(fill="x")
        self.log = tk.Text(f, height=10, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, pady=(8, 0))
        self.refresh_drives()

    def refresh_drives(self):
        self.drives = list_drives(self.show_all.get())
        self.drive_box["values"] = [d["text"] for d in self.drives]
        if self.drives:
            self.drive_box.current(0)
        else:
            self.drive_box.set("No USB drive found - plug one in and press Refresh")
        self.update_space()

    def selected_keys(self):
        return [key for key, var in self.choices.items() if var.get()]

    def update_space(self):
        """Show how much room the chosen tools need on the chosen drive."""
        index = self.drive_box.current()
        if not hasattr(self, "space_label") or not self.space_label.winfo_exists():
            return
        needed = sum(config.SIZES[k][1] for k in self.selected_keys()) \
            + config.SPACE_MARGIN_MB
        text = f"The selected tools need about {needed / 1024:.1f} GB"
        if 0 <= index < len(self.drives):
            free = self.drives[index]["free"]
            text += f"; the drive has {free / GB:.1f} GB free"
            if needed * 1024 * 1024 > free:
                text += " - not enough, untick something"
        self.space_label.configure(text=text)

    def start_install(self):
        index = self.drive_box.current()
        keys = self.selected_keys()
        if index < 0 or not self.drives:
            messagebox.showwarning("xUSB", "Choose a USB drive first.")
            return
        if not keys:
            messagebox.showwarning("xUSB", "Choose at least one tool.")
            return
        drive = self.drives[index]
        need = sum(config.SIZES[k][1] for k in keys) + config.SPACE_MARGIN_MB
        if need * 1024 * 1024 > drive["free"]:
            messagebox.showwarning(
                "xUSB", f"The selected tools need about {need / 1024:.1f} GB but the "
                f"drive has {drive['free'] / GB:.1f} GB free. Untick some tools.")
            return
        target = Path(drive["root"]) / FOLDER
        if not messagebox.askyesno(
                "xUSB",
                f"Download and install the selected tools into\n{target}\n\n"
                "Nothing else on the drive is changed or deleted."):
            return
        self.busy = True
        self.install_button.configure(state="disabled")
        self.bar.configure(mode="determinate", value=0)
        config.set_root(target)
        threading.Thread(target=self.install_worker, args=(keys,), daemon=True).start()

    def install_worker(self, keys):
        try:
            ok = installer.setup(keys)
            launcher.prepare()
            if getattr(sys, "frozen", False):
                exe = Path(sys.executable).resolve()
                copy = config.ROOT / "xUSB.exe"
                if not copy.exists() or copy.resolve() != exe:
                    shutil.copy2(exe, copy)
                self.events.put(("log", "Copied xUSB.exe to the drive."))
        except Exception as error:
            self.events.put(("log", f"Failed: {error}"))
            ok = False
        self.events.put(("done", ok))

    def install_done(self, ok):
        self.busy = False
        self.install_button.configure(state="normal")
        self.bar["value"] = 100 if ok else 0
        if config.has_install():
            if messagebox.askyesno(
                    "xUSB",
                    ("Installed." if ok else "Some tools failed; the rest are installed.")
                    + "\n\nOpen the launcher now?"):
                self.show_launcher()
        else:
            messagebox.showerror("xUSB", "Nothing was installed. See the log.")

    # -- launcher -----------------------------------------------------
    def show_launcher(self):
        self.switch()
        try:
            launcher.prepare()  # keeps terminal.cmd and getpkg current
        except OSError:
            pass
        f = self.frame
        ttk.Label(f, text=str(config.ROOT)).pack(anchor="w", pady=(0, 10))
        grid = ttk.Frame(f)
        grid.pack(fill="x")
        buttons = [
            ("Notepad++", lambda: self.run("notepadpp")),
            ("Python Shell", lambda: self.run("python")),
            ("Git Terminal", lambda: self.run("git")),
            ("Web Browser", lambda: self.run("browser")),
            ("Repo / Package Terminal", self.open_terminal),
            ("System Information", self.show_info),
        ]
        for number, (text, command) in enumerate(buttons):
            ttk.Button(grid, text=text, command=command).grid(
                row=number // 2, column=number % 2, sticky="ew", padx=4, pady=4, ipady=8)
        grid.columnconfigure((0, 1), weight=1)

        actions = ttk.Frame(f)
        actions.pack(fill="x", pady=(8, 0))
        if [key for key in config.DEFAULT if not config.is_installed(key)]:
            ttk.Button(actions, text="Install missing tools",
                       command=self.install_missing).pack(side="left")
        ttk.Button(actions, text="Update tools",
                   command=self.update_tools).pack(side="left", padx=(6, 0))
        self.bar = ttk.Progressbar(f, maximum=100)
        self.bar.pack(fill="x", pady=(10, 0))
        self.log = tk.Text(f, height=10, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, pady=(8, 0))
        self.show_info()

    def say(self, text):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.write_log(text)

    def run(self, key):
        self.say(launcher.launch(key))

    def open_terminal(self):
        launcher.open_terminal()
        self.say("Terminal opened. Use getrepo <url> and getpkg <name>.")

    def show_info(self):
        self.say(system.info())

    def install_missing(self):
        keys = [key for key in config.DEFAULT if not config.is_installed(key)]
        self.say("")
        threading.Thread(target=self.tools_worker, args=(keys, False), daemon=True).start()

    def update_tools(self):
        keys = [key for key in config.TOOLS
                if key != "python" and config.is_installed(key)]
        self.say("")
        threading.Thread(target=self.tools_worker, args=(keys, True), daemon=True).start()

    def tools_worker(self, keys, update):
        installer.setup(keys, update=update)
        self.events.put(("log", "Finished. Python packages: getpkg --update --python"))


if __name__ == "__main__":
    App().mainloop()
