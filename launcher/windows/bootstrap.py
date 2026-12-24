"""Graphical per-user setup and lifecycle for the Windows launcher bundle."""

from hashlib import sha256
import http.client
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from threading import Thread
import time
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser

ROOT = Path(__file__).resolve().parents[2]
URL = "http://127.0.0.1:8765/"
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def health() -> dict | None:
    connection = http.client.HTTPConnection("127.0.0.1", 8765, timeout=.6)
    try:
        connection.request("GET", "/launch-health")
        with connection.getresponse() as response:
            if response.status == 200:
                value = json.loads(response.read(4096))
                if isinstance(value, dict) and value.get("app") == "LocalInferenceLab":
                    return value
    except (OSError, http.client.HTTPException, ValueError):
        pass
    finally:
        connection.close()
    return None


def source_version() -> str:
    marker = ROOT / "SOURCE_ID"
    if marker.is_file():
        value = marker.read_text().strip()
        if len(value) == 64 and all(character in "0123456789abcdef" for character in value):
            return value[:16]
    return sha256((ROOT / "pyproject.toml").read_bytes()).hexdigest()[:16]


def run_hidden(args, timeout):
    subprocess.run(
        args, cwd=ROOT, timeout=timeout, check=True, creationflags=HIDDEN,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


class Launcher:
    def __init__(self, window, runtime: Path):
        self.window = window
        self.runtime = runtime
        self.python = runtime / "Scripts" / "python.exe"
        self.marker = runtime / "ready"
        self.process = None
        self.events = Queue()
        self.status = tk.StringVar(value="Open or set up the local workspace.")
        window.title("LocalInferenceLab")
        window.minsize(460, 160)
        panel = ttk.Frame(window, padding=24)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, textvariable=self.status, wraplength=400).pack(fill="x")
        actions = ttk.Frame(panel)
        actions.pack(fill="x", pady=(18, 0))
        self.launch = ttk.Button(actions, text="Open Workspace", command=self.start)
        self.launch.pack(side="left")
        self.stop = ttk.Button(actions, text="Stop Workspace", command=self.shutdown, state="disabled")
        self.stop.pack(side="left", padx=8)
        window.after(50, self.start)
        window.after(100, self.poll)

    def start(self):
        if health():
            self.status.set("Local workspace is ready.")
            webbrowser.open(URL)
            return
        if not self.marker.is_file() or not self.python.is_file():
            if not messagebox.askokcancel("Set Up LocalInferenceLab", "Install the app dependencies for this Windows account? First setup uses the internet."):
                self.status.set("Setup paused. Choose Open Workspace to retry.")
                return
        self.launch.configure(state="disabled")
        self.status.set("Starting…")
        Thread(target=self.prepare, daemon=True).start()

    def prepare(self):
        try:
            if not self.marker.is_file() or not self.python.is_file():
                self.events.put(("status", "Installing local app dependencies…"))
                self.runtime.parent.mkdir(parents=True, exist_ok=True)
                run_hidden([sys.executable, "-m", "venv", str(self.runtime)], 120)
                run_hidden([str(self.python), "-m", "pip", "install", "--no-input",
                            "--disable-pip-version-check", ".[web]"], 300)
                self.marker.touch()
            self.events.put(("status", "Waiting for the local workspace…"))
            self.process = subprocess.Popen(
                [str(self.python), "-m", "localinferencelab", "serve"], cwd=ROOT,
                creationflags=HIDDEN, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            deadline = time.monotonic() + 40
            while self.process.poll() is None and time.monotonic() < deadline:
                if health():
                    self.events.put(("ready", "Local workspace is ready."))
                    return
                time.sleep(.25)
            if self.process.poll() is None:
                self.process.terminate()
            self.events.put(("error", "The workspace could not start. Check whether port 8765 is already in use, then retry."))
        except subprocess.TimeoutExpired:
            self.events.put(("error", "Dependency setup timed out. Check internet access and choose Open Workspace to retry. Saved runs were kept."))
        except subprocess.SubprocessError:
            self.events.put(("error", "Dependency setup failed. Check internet access and installation permissions, then choose Open Workspace to retry."))
        except OSError:
            self.events.put(("error", "Unable to start the local runtime. Extract the entire ZIP and check write access to Windows local app data."))

    def shutdown(self):
        info = health()
        if info and info.get("busy"):
            messagebox.showinfo("Workspace Busy", "Wait for the active task or request cancellation in the browser.")
            return
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
        self.stop.configure(state="disabled")
        self.status.set("Workspace stopped.")

    def poll(self):
        try:
            while True:
                kind, text = self.events.get_nowait()
                self.status.set(text)
                if kind in {"error", "ready"}:
                    self.launch.configure(state="normal")
                if kind == "ready":
                    self.stop.configure(state="normal")
                    webbrowser.open(URL)
        except Empty:
            pass
        self.window.after(100, self.poll)


def main():
    window = tk.Tk()
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    runtime = base / "LocalInferenceLab" / "runtime" / source_version()
    # Two native launchers must not write the same virtual environment together.
    import ctypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel.CreateMutexW(None, 0, "Local\\LocalInferenceLabLauncher")
    already_running = ctypes.get_last_error() == 183
    if not handle or already_running:
        if health():
            webbrowser.open(URL)
        else:
            messagebox.showinfo("LocalInferenceLab", "Setup is already open. Use the existing window.")
        return
    launcher = Launcher(window, runtime)
    window.mainloop()


if __name__ == "__main__":
    main()
