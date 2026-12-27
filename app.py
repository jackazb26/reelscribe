import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "reel_transcriber.py")
DEFAULT_OUT = os.path.join(HERE, "transcripts")
MODELS = ["tiny", "base", "small", "medium", "large-v3"]
INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

jobs = queue.Queue()
msgs = queue.Queue()


def log(text):
    msgs.put(text)


def clean_name(name):
    return INVALID.sub("", name).strip().rstrip(".")


def python_console_exe():
    # Use python.exe (not pythonw.exe) so the child process has normal stdio.
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        exe = exe[:-len("pythonw.exe")] + "python.exe"
    return exe


def run_job(url, model, language, outdir, name):
    cmd = [python_console_exe(), SCRIPT, url, "--model", model, "--output", outdir]
    if language:
        cmd += ["--language", language]
    log("=== Starting: " + url)
    proc = subprocess.Popen(
        cmd,
        cwd=HERE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    saved = []
    for raw in proc.stdout:
        line = raw.rstrip()
        log(line)
        if line.startswith("  ") and line.strip().endswith(("reel.txt", "reel.srt")):
            saved.append(line.strip())
    if proc.wait() != 0:
        log("!!! Failed. See the messages above.")
        return
    if not saved:
        log("!!! Finished, but no output files were reported.")
        return
    folder = os.path.join(HERE, os.path.dirname(saved[0]))
    if name:
        for ext in (".txt", ".srt", ".mp4"):
            src = os.path.join(folder, "reel" + ext)
            if os.path.exists(src):
                os.replace(src, os.path.join(folder, name + ext))
        new_folder = os.path.join(os.path.dirname(folder), name)
        if not os.path.exists(new_folder):
            os.rename(folder, new_folder)
            folder = new_folder
        log("Saved as '" + name + "' in: " + folder)
    else:
        log("Saved in: " + folder)
    log("")


def worker():
    while True:
        job = jobs.get()
        try:
            run_job(*job)
        except Exception as exc:
            log("!!! Error: " + str(exc))
        finally:
            jobs.task_done()


class App:
    def __init__(self, root):
        self.root = root
        root.title("ReelScribe")
        root.geometry("780x640")

        frm = ttk.Frame(root, padding=12)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)
        frm.rowconfigure(5, weight=1)

        ttk.Label(frm, text="Reel links (one per line)").grid(row=0, column=0, sticky="nw", padx=(0, 8))
        self.links = tk.Text(frm, height=4, wrap="none")
        self.links.grid(row=0, column=1, sticky="ew")

        ttk.Label(frm, text="Save as (optional)").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        self.name = ttk.Entry(frm)
        self.name.grid(row=1, column=1, sticky="ew", pady=(8, 0))

        ttk.Label(frm, text="Model").grid(row=2, column=0, sticky="w", pady=(8, 0))
        opts = ttk.Frame(frm)
        opts.grid(row=2, column=1, sticky="w", pady=(8, 0))
        self.model = ttk.Combobox(opts, values=MODELS, width=10, state="readonly")
        self.model.set("small")
        self.model.pack(side="left")
        ttk.Label(opts, text="   Language (blank = auto-detect)").pack(side="left")
        self.lang = ttk.Entry(opts, width=6)
        self.lang.pack(side="left", padx=(6, 0))

        ttk.Label(frm, text="Output folder").grid(row=3, column=0, sticky="w", pady=(8, 0))
        outrow = ttk.Frame(frm)
        outrow.grid(row=3, column=1, sticky="ew", pady=(8, 0))
        outrow.columnconfigure(0, weight=1)
        self.outdir = ttk.Entry(outrow)
        self.outdir.insert(0, DEFAULT_OUT)
        self.outdir.grid(row=0, column=0, sticky="ew")
        ttk.Button(outrow, text="Browse...", command=self.browse).grid(row=0, column=1, padx=(6, 0))

        btns = ttk.Frame(frm)
        btns.grid(row=4, column=1, sticky="w", pady=10)
        ttk.Button(btns, text="Add to queue", command=self.enqueue).pack(side="left")
        ttk.Button(btns, text="Open output folder", command=self.open_out).pack(side="left", padx=6)
        self.status = ttk.Label(btns, text="Idle")
        self.status.pack(side="left", padx=10)

        self.log = tk.Text(frm, height=18, state="disabled", wrap="word")
        self.log.grid(row=5, column=0, columnspan=2, sticky="nsew", pady=(4, 0))

        root.bind("<Control-Return>", lambda event: self.enqueue())
        self.poll()

    def browse(self):
        folder = filedialog.askdirectory(initialdir=self.outdir.get() or HERE)
        if folder:
            self.outdir.delete(0, "end")
            self.outdir.insert(0, folder)

    def enqueue(self):
        urls = [u.strip() for u in self.links.get("1.0", "end").splitlines() if u.strip()]
        if not urls:
            return
        name = clean_name(self.name.get())
        outdir = self.outdir.get().strip() or DEFAULT_OUT
        model = self.model.get() or "small"
        lang = self.lang.get().strip()
        for i, url in enumerate(urls, 1):
            job_name = name
            if name and len(urls) > 1:
                job_name = name + "_" + str(i)
            jobs.put((url, model, lang, outdir, job_name))
        self.links.delete("1.0", "end")
        self.name.delete(0, "end")
        log("Queued " + str(len(urls)) + " link(s).")

    def open_out(self):
        path = self.outdir.get().strip() or DEFAULT_OUT
        os.makedirs(path, exist_ok=True)
        os.startfile(path)

    def poll(self):
        while not msgs.empty():
            line = msgs.get_nowait()
            self.log.configure(state="normal")
            self.log.insert("end", line + "\n")
            self.log.see("end")
            self.log.configure(state="disabled")
        pending = jobs.unfinished_tasks
        self.status.configure(text=("Working: " + str(pending) + " in queue") if pending else "Idle")
        self.root.after(200, self.poll)


if __name__ == "__main__":
    threading.Thread(target=worker, daemon=True).start()
    root = tk.Tk()
    App(root)
    root.mainloop()
