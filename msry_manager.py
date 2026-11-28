"""
Msry Manager - برنامج تحميل بسيط
التشغيل: python msry_manager.py   (من غير أي مكتبات زيادة)
"""
import os
import threading
import time
import tkinter as tk
import urllib.parse
import urllib.request
from tkinter import messagebox, simpledialog, ttk

DOWNLOAD_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "MsryManager")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def human(n):
    n = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024


def unique_path(name):
    base, ext = os.path.splitext(name)
    path = os.path.join(DOWNLOAD_DIR, name)
    i = 1
    while os.path.exists(path):
        path = os.path.join(DOWNLOAD_DIR, f"{base} ({i}){ext}")
        i += 1
    return path


class Download:
    def __init__(self, url):
        self.url = url
        name = os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(url).path)) or "file"
        self.path = unique_path(name)
        self.total = 0
        self.done = 0
        self.speed = 0
        self.status = "Queued"
        self.stop_flag = threading.Event()
        self.thread = None

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.stop_flag.clear()
        self.status = "Downloading"
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def pause(self):
        self.stop_flag.set()

    def run(self):
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            if self.done > 0:
                headers["Range"] = f"bytes={self.done}-"
            req = urllib.request.Request(self.url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                if self.done > 0 and r.status == 206:
                    mode = "ab"
                else:
                    mode = "wb"
                    self.done = 0
                length = int(r.headers.get("Content-Length", 0))
                self.total = self.done + length if length else 0
                last_t, last_b = time.time(), self.done
                with open(self.path, mode) as f:
                    while True:
                        if self.stop_flag.is_set():
                            self.status = "Paused"
                            self.speed = 0
                            return
                        chunk = r.read(64 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        self.done += len(chunk)
                        now = time.time()
                        if now - last_t >= 1:
                            self.speed = (self.done - last_b) / (now - last_t)
                            last_t, last_b = now, self.done
            self.status = "Complete"
            self.speed = 0
        except Exception:
            self.status = "Error"
            self.speed = 0


class App:
    def __init__(self, root):
        self.root = root
        self.downloads = {}
        self.counter = 0
        root.title("Msry Manager")
        root.geometry("760x380")

        bar = tk.Frame(root)
        bar.pack(fill="x", padx=8, pady=6)
        for text, cmd in (("➕ Add URL", self.add), ("▶ Resume", self.resume),
                          ("⏸ Pause", self.pause), ("🗑 Remove", self.remove),
                          ("📁 Open Folder", self.open_folder)):
            tk.Button(bar, text=text, command=cmd, padx=8).pack(side="left", padx=3)

        cols = ("name", "size", "progress", "status", "speed")
        self.tree = ttk.Treeview(root, columns=cols, show="headings", selectmode="browse")
        for col, title, width in (("name", "File Name", 300), ("size", "Size", 90),
                                  ("progress", "Progress", 80), ("status", "Status", 100),
                                  ("speed", "Speed", 100)):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width)
        self.tree.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.refresh()

    def add(self):
        initial = ""
        try:
            clip = self.root.clipboard_get()
            if clip.startswith("http"):
                initial = clip
        except tk.TclError:
            pass
        url = simpledialog.askstring("Add URL", "حط رابط التحميل:", initialvalue=initial)
        if not url or not url.startswith("http"):
            return
        d = Download(url.strip())
        self.counter += 1
        iid = str(self.counter)
        self.downloads[iid] = d
        self.tree.insert("", "end", iid=iid, values=("", "", "", "", ""))
        d.start()

    def selected(self):
        sel = self.tree.selection()
        return self.downloads.get(sel[0]) if sel else None

    def resume(self):
        d = self.selected()
        if d and d.status in ("Paused", "Error"):
            d.start()

    def pause(self):
        d = self.selected()
        if d and d.status == "Downloading":
            d.pause()

    def remove(self):
        sel = self.tree.selection()
        if not sel:
            return
        d = self.downloads.pop(sel[0])
        d.pause()
        self.tree.delete(sel[0])
        if d.status != "Complete" and os.path.exists(d.path):
            if messagebox.askyesno("Remove", "تمسح الملف الناقص كمان؟"):
                try:
                    os.remove(d.path)
                except OSError:
                    pass

    def open_folder(self):
        os.startfile(DOWNLOAD_DIR)

    def refresh(self):
        for iid, d in self.downloads.items():
            pct = f"{d.done * 100 // d.total}%" if d.total else "-"
            speed = f"{human(d.speed)}/s" if d.speed else ""
            self.tree.item(iid, values=(os.path.basename(d.path),
                                        human(d.total) if d.total else human(d.done),
                                        pct, d.status, speed))
        self.root.after(500, self.refresh)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
