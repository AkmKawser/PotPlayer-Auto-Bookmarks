"""PotPlayer Helper: one window that runs the two scripts."""
import os
import pathlib
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, ttk

from auto_bookmarks import VIDEO_TYPES

HERE = pathlib.Path(__file__).resolve().parent
PYTHON = pathlib.Path(sys.executable).with_name("python.exe")
LANGUAGES = {"Detect automatically": None, "Bangla": "bn", "Hindi": "hi", "English": "en"}


class App:
    def __init__(self, root):
        self.root, self.proc, self.lines = root, None, queue.Queue()
        root.title("PotPlayer Helper")
        root.geometry("760x600")
        root.minsize(620, 520)
        ttk.Style().configure("Big.TButton", font=("Segoe UI", 11, "bold"), padding=8)
        main = ttk.Frame(root, padding=16)
        main.pack(fill="both", expand=True)

        box = ttk.LabelFrame(main, text=" 1. Add bookmarks to videos ", padding=12)
        box.pack(fill="x")
        box.columnconfigure(1, weight=1)
        self.folder, self.language = tk.StringVar(), tk.StringVar(value="Detect automatically")
        self.selected = []  # videos picked one by one, when there are several
        ttk.Label(box, text="Videos").grid(row=0, column=0, sticky="w")
        ttk.Entry(box, textvariable=self.folder).grid(row=0, column=1, sticky="ew", padx=8)
        row = ttk.Frame(box)
        row.grid(row=0, column=2)
        self.browse = ttk.Button(row, text="Folder...", command=self.choose)
        self.browse.pack(side="left")
        self.browse_file = ttk.Button(row, text="Videos...", command=self.choose_files)
        self.browse_file.pack(side="left", padx=(6, 0))
        ttk.Label(box, text="Language").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Combobox(box, textvariable=self.language, values=list(LANGUAGES), state="readonly", width=22).grid(
            row=1, column=1, sticky="w", padx=8, pady=(8, 0))
        row = ttk.Frame(box)
        row.grid(row=2, column=0, columnspan=3, sticky="w", pady=(12, 0))
        self.start = ttk.Button(row, text="Add bookmarks", style="Big.TButton", command=self.bookmarks)
        self.start.pack(side="left")
        self.stop_button = ttk.Button(row, text="Stop", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=8)

        box = ttk.LabelFrame(main, text=" 2. PotPlayer settings ", padding=12)
        box.pack(fill="x", pady=12)
        ttk.Label(box, text="Turns off A-B repeat, sets the bookmark options, and hides 'Playback paused / resumed'.\n"
                            "If PotPlayer is open, the rest is applied when you close it.").pack(anchor="w")
        row = ttk.Frame(box)
        row.pack(anchor="w", pady=(10, 0))
        self.apply = ttk.Button(row, text="Apply settings", style="Big.TButton",
                                command=lambda: self.run("apply_settings.py"))
        self.apply.pack(side="left")
        self.undo = ttk.Button(row, text="Undo", command=lambda: self.run("apply_settings.py", "--undo"))
        self.undo.pack(side="left", padx=8)

        self.now, self.total = tk.StringVar(value="Ready"), tk.StringVar(value="All videos")
        ttk.Label(main, textvariable=self.now).pack(anchor="w")
        self.now_bar = ttk.Progressbar(main, maximum=100)
        self.now_bar.pack(fill="x", pady=(2, 8))
        ttk.Label(main, textvariable=self.total).pack(anchor="w")
        self.total_bar = ttk.Progressbar(main, maximum=100)
        self.total_bar.pack(fill="x", pady=(2, 8))
        self.log = tk.Text(main, height=8, wrap="word", state="disabled", font=("Nirmala UI", 9))
        self.log.pack(fill="both", expand=True)

        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poll()

    def choose(self):
        folder = filedialog.askdirectory(title="Choose the folder with your videos")
        if folder:
            self.selected = []
            self.folder.set(folder)

    def choose_files(self):
        types = " ".join("*" + t for t in sorted(VIDEO_TYPES))
        videos = filedialog.askopenfilenames(title="Choose one or more videos (hold Ctrl or Shift)",
                                             filetypes=[("Videos", types)])
        if videos:
            self.selected = list(videos)
            self.folder.set(videos[0] if len(videos) == 1 else self.summary())

    def summary(self):
        return f"{len(self.selected)} videos selected in {os.path.dirname(self.selected[0])}"

    def bookmarks(self):
        folder = self.folder.get().strip().strip('"')
        if not folder:
            self.choose()
            folder = self.folder.get()
        if folder:
            code = LANGUAGES[self.language.get()]
            # if the box was edited by hand, what it says now counts, not the earlier selection
            several = len(self.selected) > 1 and folder == self.summary()
            self.run("auto_bookmarks.py", "--stdin", *(["--lang", code] if code else []),
                     paths=self.selected if several else [folder])

    def run(self, script, *args, paths=()):
        if self.proc:
            return
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.now_bar["value"] = self.total_bar["value"] = 0
        self.now.set("Starting...")
        self.total.set("All videos")
        self.busy(True)
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", POTPLAYER_HELPER="1")
        self.proc = subprocess.Popen([str(PYTHON), str(HERE / script), *args], env=env, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                                     errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
        threading.Thread(target=self.read, args=(self.proc,), daemon=True).start()
        try:
            self.proc.stdin.write("".join(p + "\n" for p in paths))
            self.proc.stdin.close()
        except OSError:
            pass  # it already ended; its message is shown in the log

    def read(self, proc):
        for line in proc.stdout:
            self.lines.put(line.rstrip())
        proc.wait()
        self.lines.put(None)

    def poll(self):
        while not self.lines.empty():
            line = self.lines.get()
            if line is None:
                self.finished()
            else:
                self.handle(line)
        self.root.after(100, self.poll)

    def handle(self, line):
        m = re.search(r"\]\s+(\d+)%\s+(.*)", line)
        if m and line.startswith("~"):
            self.now_bar["value"] = int(m[1])
            self.now.set(f"{m[1]}%  {m[2]}")
        elif m and line.startswith("Total"):
            self.total_bar["value"] = int(m[1])
            self.total.set(f"All videos: {m[1]}%  {m[2]}")
        elif line:
            self.log.config(state="normal")
            self.log.insert("end", line + "\n")
            self.log.see("end")
            self.log.config(state="disabled")

    def finished(self):
        refused = self.proc.returncode and "apply_settings.py" in self.proc.args[1]
        self.proc = None
        self.busy(False)
        if self.now.get() != "Stopped":
            self.now.set("Not applied, see below" if refused else "Finished")
            self.now_bar["value"] = 0 if refused else 100

    def busy(self, on):
        for b in (self.start, self.browse, self.browse_file, self.apply, self.undo):
            b.config(state="disabled" if on else "normal")
        self.stop_button.config(state="normal" if on else "disabled")

    def stop(self):
        if self.proc:
            self.now.set("Stopped")
            # /T also ends the helpers this run started, such as ffmpeg
            subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
            if "auto_bookmarks.py" in self.proc.args[1]:
                self.lines.put("Stopped. Finished videos keep their bookmarks; click Add bookmarks to continue.")
            else:
                self.lines.put("Stopped. The settings were not changed.")

    def close(self):
        self.stop()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
