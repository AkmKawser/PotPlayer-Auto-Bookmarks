"""PotPlayer Helper: one window that runs the two scripts."""
import os
import pathlib
import queue
import re
import subprocess
import sys
import threading
import time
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
        root.geometry("760x740")
        root.minsize(620, 640)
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

        self.now, self.now_percent, self.now_bar = self.progress_row(main, "Ready")
        self.total, self.total_percent, self.total_bar = self.progress_row(main, "All videos")
        self.done = self.count = 0
        self.started = time.time()

        frame = ttk.Frame(main)
        frame.pack(fill="both", expand=True, pady=(0, 8))
        self.table = ttk.Treeview(frame, columns=("video", "progress", "status"), show="headings", height=7,
                                  selectmode="none")
        for column, text, width in (("video", "Video", 330), ("progress", "Progress", 170), ("status", "Status", 200)):
            self.table.heading(column, text=text, anchor="w")
            self.table.column(column, width=width, stretch=column != "progress", anchor="w")
        self.table.tag_configure("ok", foreground="#15803d")
        self.table.tag_configure("skipped", foreground="#b45309")
        self.table.tag_configure("current", background="#dbeafe")
        scroll = ttk.Scrollbar(frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)

        self.log = tk.Text(main, height=5, wrap="word", state="disabled", font=("Nirmala UI", 9))
        self.log.pack(fill="x")

        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poll()

    def progress_row(self, parent, text):
        """A text on the left, a large percentage on the right, and a bar below them."""
        label, percent = tk.StringVar(value=text), tk.StringVar(value="0%")
        row = ttk.Frame(parent)
        row.pack(fill="x")
        ttk.Label(row, textvariable=label).pack(side="left")
        ttk.Label(row, textvariable=percent, font=("Segoe UI", 12, "bold")).pack(side="right")
        bar = ttk.Progressbar(parent, maximum=100)
        bar.pack(fill="x", pady=(0, 8))
        return label, percent, bar

    def set_row(self, number, percent=None, status=None, tag=""):
        row = str(number)
        if not self.table.exists(row):
            return
        if percent is not None:
            full = round(percent / 10)
            self.table.set(row, "progress", "\u25a0" * full + "\u25a1" * (10 - full) + f"  {percent}%")
        if status is not None:
            self.table.set(row, "status", status)
        self.table.item(row, tags=(tag,))

    def set_now(self, percent):
        self.now_bar["value"] = percent
        self.now_percent.set(f"{int(percent)}%")

    def set_total(self, current=0.0):
        """Finished videos plus the finished part (0 to 1) of the current one."""
        part = min(1.0, (self.done + current) / self.count) if self.count else 0.0
        self.total_bar["value"] = part * 100
        self.total_percent.set(f"{int(part * 100)}%")
        text = f"All videos: {self.done} of {self.count} done" if self.count else "All videos"
        elapsed = time.time() - self.started
        if 0 < part < 1 and elapsed > 20:
            left = int(elapsed / part - elapsed)
            text += f", about {left // 3600} h {left % 3600 // 60} min left" if left >= 3600 else f", about {left // 60 + 1} min left"
        self.total.set(text)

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
        self.table.delete(*self.table.get_children())
        self.done = self.count = 0
        self.started = time.time()
        self.set_now(0)
        self.set_total()
        self.now.set("Starting...")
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
        if line.startswith("@video\t"):
            number = len(self.table.get_children()) + 1
            self.table.insert("", "end", iid=str(number), values=(line.split("\t")[1], "", ""))
            self.set_row(number, 0, "Waiting")
        elif line.startswith("@result\t"):
            _, number, tag, status = line.split("\t", 3)
            self.set_row(number, 100 if tag == "ok" else None, status, tag)
        elif m and line.startswith("~"):
            self.set_now(int(m[1]))
            self.set_total(int(m[1]) / 100)
            video = re.match(r"video (\d+)/(\d+) (.*?)(?: ETA (.*))?$", m[2])
            self.now.set(f"Video {video[1]} of {video[2]}: {video[3]}" + (f", {video[4]} left" if video[4] else "")
                         if video else m[2])
            if video:
                left = f", {video[4]} left" if video[4] else ""
                self.set_row(video[1], int(m[1]), video[3].capitalize() + left, "current")
                if self.table.exists(video[1]) and video[3] == "starting":
                    self.table.see(video[1])
        elif m and line.startswith("Total"):
            self.done, self.count = map(int, re.search(r"\((\d+)/(\d+)", m[2]).groups())
            self.set_total()
        elif line:
            self.log.config(state="normal")
            self.log.insert("end", line + "\n")
            self.log.see("end")
            self.log.config(state="disabled")

    def finished(self):
        refused = self.proc.returncode and "apply_settings.py" in self.proc.args[1]
        self.proc = None
        self.busy(False)
        for row in self.table.get_children():
            if not {"ok", "skipped"} & set(self.table.item(row, "tags")):
                self.set_row(row, status="Not finished")
        if self.now.get() != "Stopped":
            self.now.set("Not applied, see below" if refused else "Finished")
            self.set_now(0 if refused else 100)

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
