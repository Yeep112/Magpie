"""電腦版視窗：貼上網址 → 下載到 文件\\Magpie\\downloads。

下載在背景執行（Worker），視窗不會卡住；可以連續貼好幾個網址排隊。
沒網路時一樣會把連結記進離線佇列；視窗開著時每 60 秒看一次，有網路就自動補下載
（按「補下載」或下載任何東西也會順便補抓）。
"""
import os
import queue as _queue
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import __version__, cli, config, desktop, history, network, paths, queue as linkqueue, sites, updater
from .legal import DISCLAIMER, PRIVACY

QUALITY = (("最高畫質", "best"), ("1080p", "1080"), ("720p", "720"), ("480p", "480"))
AUTO_QUEUE_MS = 60 * 1000          # 每 60 秒看一次：有網路、離線佇列有東西，就自動補下載
AUTO_QUEUE_FIRST_MS = 3 * 1000     # 打開視窗 3 秒後先看一次（v0.5.4：從 Yeep Hub 按「開啟」就會補下載，不用等 1 分鐘）
COLORS = {"sub": "#4b4b4b", "ok": "#1b7f3b", "err": "#b3261e", "info": "#3a5a8c"}     # 小字和底色至少 4.5:1（tests/test_launch.py 量）
CURSOR_END_CLASSES = ("TEntry", "Entry", "TCombobox", "TSpinbox", "Spinbox")


def install_cursor_end(root):
    """所有文字輸入框：點進去（得到焦點）時游標放在文字最後、不全選，方便接著改或加字。

    用 bind_class 一次套到每一種輸入框（之後新增的輸入框也適用）；add="+" 不蓋掉 Tk 原本的行為。
    """
    def to_end(event):
        w = event.widget

        def move():
            try:
                w.selection_clear()
                w.icursor("end")
                w.xview_moveto(1.0)
            except Exception:                        # 視窗已經關掉、或這個元件不支援
                pass
        try:
            w.after_idle(move)                       # 等 Tk 自己處理完點擊（會把游標放在點的位置）再移到最後
        except Exception:
            pass
    for cls in CURSOR_END_CLASSES:
        root.bind_class(cls, "<FocusIn>", to_end, add="+")


def install_enter(root):
    """只用鍵盤（v0.7.0）：Tab 走到按鈕、勾選框、下拉按鈕之後，Enter 也能按（Tk 本來只認空白鍵）。"""
    def press(event):
        event.widget.event_generate("<space>")
        return "break"
    for cls in ("TButton", "TCheckbutton", "TMenubutton"):
        for key in ("<Return>", "<KP_Enter>"):
            root.bind_class(cls, key, press)


def subtitle_wrap(width, reserved=0):
    """副標題的換行寬度：跟著視窗寬度（扣掉圖示和左右邊界），放大字體（125%）也不會被切掉。"""
    return max(200, int(width) - int(reserved))


def open_link(url):
    """用預設瀏覽器打開寫死在程式裡的連結（cookiehelp 的匯出工具、登入頁、教學）。"""
    import webbrowser
    webbrowser.open(url)


def cookie_menu_items(opener=None, folder_opener=None):
    """「登入用 cookies」選單的項目：(文字, 動作)；文字是 None 代表分隔線。"""
    from . import cookiehelp, sites
    go = opener or open_link
    folder = folder_opener or open_folder
    items = [("打開 cookies 資料夾（匯出的檔案放這裡）", lambda: folder(paths.cookies_dir())),
             (None, None),
             (f"安裝匯出工具 {cookiehelp.EXPORT_TOOL}（Chrome / Edge）", lambda: go(cookiehelp.EXPORT_CHROME)),
             (f"安裝匯出工具（Firefox）", lambda: go(cookiehelp.EXPORT_FIREFOX)),
             ("看教學：怎麼匯出 cookies", lambda: go(cookiehelp.GUIDE)),
             (None, None)]
    for s in sites.SITES:
        page = cookiehelp.login_page(s.key)
        if page:
            items.append((f"打開 {s.label} 登入頁", (lambda p=page: go(p))))
    return items


def open_folder(path):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform.startswith("win"):
        os.startfile(str(path))                     # noqa: S606（打開檔案總管）
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


class Worker:
    """背景下載。一次做一件事，訊息丟進 messages 給畫面顯示；不碰 tkinter，可以單獨測試。"""

    def __init__(self, engines=None, is_online=None):
        self.jobs = _queue.Queue()
        self.messages = _queue.Queue()
        self.engines = engines
        self.is_online = is_online
        self.pending = 0
        self._auto_seen = set()            # 自動補下載試過的連結；斷線過就清掉，網路回來再試一次
        self.checking = False              # 正在背景看有沒有網路（自動補下載）：狀態列不顯示「下載中」
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    @property
    def busy(self):
        return self.pending > 0

    def submit(self, kind, payload=None, cfg=None):
        with self._lock:
            self.pending += 1
        self.jobs.put((kind, payload, cfg))

    def say(self, msg):
        self.messages.put(("log", str(msg)))

    def auto_queue(self, cfg=None):
        """視窗每 60 秒呼叫一次（有別的工作在跑就不排）。真的有東西補下載才會在畫面上顯示。"""
        if self.busy:
            return False
        self.checking = True                            # 先看網路：狀態列還是「待命中」
        self.submit("auto-queue", cfg=cfg)
        return True

    def _auto_queue(self, cfg):
        """有網路、離線佇列有還沒自動試過的連結 → 補下載；回傳 None = 什麼都沒做（不在畫面上顯示）。"""
        try:
            urls = linkqueue.due()
            if not urls:
                return None
            online = self.is_online or (lambda: network.online(timeout=1.5))
            if not online():
                self._auto_seen.clear()                 # 斷線了：等網路回來，所有連結再自動試一次
                return None
            if all(u in self._auto_seen for u in urls):
                return None                             # 這次連線已經自動試過（失敗的留給「補下載」按鈕）
        finally:
            self.checking = False
        self._auto_seen.update(urls)
        self.say(f"↻ 有網路了：自動補下載離線時記下的 {len(urls)} 個連結")
        return cli.cmd_grab(urls, is_online=self.is_online, engines=self.engines, out=self.say, cfg=cfg)

    def _loop(self):
        while True:
            kind, payload, cfg = self.jobs.get()
            self.messages.put(("start", kind))
            code = 1
            quiet = False
            try:
                if kind == "auto-queue":
                    code = self._auto_queue(cfg)
                    quiet = code is None
                    code = code or 0
                elif kind == "grab":
                    code = cli.cmd_grab([payload], is_online=self.is_online, engines=self.engines,
                                        out=self.say, cfg=cfg)
                elif kind == "queue":
                    urls = linkqueue.due()
                    if urls:
                        code = cli.cmd_grab(urls, is_online=self.is_online, engines=self.engines,
                                            out=self.say, cfg=cfg)
                    else:
                        self.say("離線佇列是空的")
                        code = 0
                elif kind == "engines":
                    ok = updater.upgrade_engines(log=self.say)
                    self.say("✓ 下載引擎已經是最新版" if ok else "✗ 下載引擎更新失敗（有網路嗎？）")
                    code = 0 if ok else 1
            except Exception as e:                      # 不讓背景執行緒死掉
                self.say(f"✗ 程式錯誤：{type(e).__name__}: {e}")
            finally:
                with self._lock:
                    self.pending -= 1
                self.messages.put(("idle" if quiet else "done", code))

    def wait(self, timeout=30.0):
        end = time.time() + timeout
        while self.busy and time.time() < end:
            time.sleep(0.05)
        return not self.busy


class App:
    def __init__(self, root, worker=None, check_updates=False):
        import tkinter as tk
        from tkinter import font as tkfont
        from tkinter import ttk
        self.tk, self.ttk = tk, ttk
        self.root = root
        self.worker = worker or Worker()
        self.cfg = config.load()
        self._last_clip = ""
        self._icon = None

        root.title(f"Magpie v{__version__}")
        root.geometry("980x640")
        root.minsize(720, 480)
        self._set_icon()

        families = set(tkfont.families())
        for name in ("Microsoft JhengHei UI", "PingFang TC", "Noto Sans CJK TC", "Noto Sans TC"):
            if name in families:
                for fname in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
                    tkfont.nametofont(fname).configure(family=name)
                break
        tkfont.nametofont("TkDefaultFont").configure(size=10)
        base = tkfont.nametofont("TkDefaultFont").actual("family")
        self.family = base
        style = ttk.Style(root)
        style.configure("Title.TLabel", font=(base, 18, "bold"))
        style.configure("Sub.TLabel", foreground=COLORS["sub"])
        style.configure("Big.TButton", font=(base, 11, "bold"), padding=(16, 6))

        root.columnconfigure(0, weight=1)
        root.rowconfigure(3, weight=1)
        self._build_header()
        self._build_url_row()
        self._build_options()
        self._build_log()
        self._build_bottom()

        self.log(f"Magpie v{__version__}：貼上網址按「下載」，檔案會存到 {paths.downloads()}", "info")
        missing = desktop.engines_missing()
        if missing:
            self.log(f"⚠ 還沒安裝 {'、'.join(missing)}：按下面的「更新下載引擎」安裝（需要網路）", "err")
        self._refresh_queue()
        install_cursor_end(root)
        install_enter(root)
        if check_updates:
            # 其他使用者的電腦（不是 git 資料夾）：每天在背景檢查一次你發佈的新版
            threading.Thread(target=updater.startup_check, args=(self.cfg, network.online, self.worker.say),
                             daemon=True).start()
        root.after(150, self._poll)
        root.after(400, self.autofill_clipboard)
        root.after(AUTO_QUEUE_FIRST_MS, self._auto_queue_tick)
        root.bind("<FocusIn>", lambda e: self.autofill_clipboard())

    # ---- 畫面 ----
    def _set_icon(self):
        tk = self.tk
        try:
            if sys.platform.startswith("win") and desktop.ICON_ICO.exists():
                self.root.iconbitmap(default=str(desktop.ICON_ICO))
            if desktop.ICON_PNG.exists():
                self._icon = tk.PhotoImage(file=str(desktop.ICON_PNG))
                self.root.iconphoto(True, self._icon)
        except tk.TclError:
            pass

    def _build_header(self):
        ttk = self.ttk
        f = ttk.Frame(self.root, padding=(16, 12, 16, 4))
        f.grid(row=0, column=0, sticky="ew")
        self.logo = None
        if self._icon is not None:
            self.logo = self._icon.subsample(4)
            ttk.Label(f, image=self.logo).grid(row=0, column=0, rowspan=2, padx=(0, 12))
        ttk.Label(f, text="Magpie", style="Title.TLabel").grid(row=0, column=1, sticky="w")
        f.columnconfigure(1, weight=1)
        self.subtitle = ttk.Label(f, text="貼上網址，下載 Instagram、Facebook、Threads、Weverse、YouTube、Pinterest 的照片和影片",
                                  style="Sub.TLabel", wraplength=subtitle_wrap(640))
        self.subtitle.grid(row=1, column=1, sticky="w")
        self.header = f
        f.bind("<Configure>", lambda e: self._wrap_subtitle(e.width))

    def _wrap_subtitle(self, width):
        """視窗變寬變窄、放大字體時，副標題跟著換行（不寫死寬度，720 寬 125% 也不會被切掉）。"""
        reserved = 32                                         # 左右邊界
        if self.logo is not None:
            reserved += self.logo.width() + 12
        wrap = subtitle_wrap(width, reserved)
        if int(str(self.subtitle.cget("wraplength")) or 0) != wrap:
            self.subtitle.configure(wraplength=wrap)

    def _build_url_row(self):
        tk, ttk = self.tk, self.ttk
        f = ttk.Frame(self.root, padding=(16, 8))
        f.grid(row=1, column=0, sticky="ew")
        f.columnconfigure(0, weight=1)
        self.url_var = tk.StringVar()
        self.url_entry = ttk.Entry(f, textvariable=self.url_var, font=(self.family, 12))
        self.url_entry.grid(row=0, column=0, sticky="ew", ipady=4)
        self.url_entry.bind("<Return>", lambda e: self.download())
        self.paste_btn = ttk.Button(f, text="貼上", command=self.paste)
        self.paste_btn.grid(row=0, column=1, padx=(8, 0))
        self.download_btn = ttk.Button(f, text="下載", style="Big.TButton", command=self.download)
        self.download_btn.grid(row=0, column=2, padx=(8, 0))

    def _build_options(self):
        tk, ttk = self.tk, self.ttk
        f = ttk.Frame(self.root, padding=(16, 0, 16, 8))
        f.grid(row=2, column=0, sticky="ew")
        f.columnconfigure(5, weight=1)
        ttk.Label(f, text="畫質").grid(row=0, column=0, padx=(0, 6))
        labels = [q[0] for q in QUALITY]
        current = next((q[0] for q in QUALITY if q[1] == self.cfg.get("quality")), labels[0])
        self.quality_var = tk.StringVar(value=current)
        self.quality_box = ttk.Combobox(f, textvariable=self.quality_var, values=labels, state="readonly", width=10)
        self.quality_box.grid(row=0, column=1)
        self.quality_box.bind("<<ComboboxSelected>>", lambda e: self._save_options())
        self.audio_var = tk.BooleanVar(value=bool(self.cfg.get("audio_only")))
        self.audio_chk = ttk.Checkbutton(f, text="只要聲音", variable=self.audio_var, command=self._save_options)
        self.audio_chk.grid(row=0, column=2, padx=(16, 0))
        self.status = ttk.Label(f, text="待命中", style="Sub.TLabel", anchor="e")      # v0.7.0：從最下面移上來，窄視窗放大字時「還有 N 件」才不會被切掉
        self.status.grid(row=0, column=5, sticky="e", padx=(16, 12))
        self.folder_btn = ttk.Button(f, text="開啟下載資料夾", command=lambda: open_folder(paths.downloads()))
        self.folder_btn.grid(row=0, column=6, sticky="e")

    def _build_log(self):
        tk, ttk = self.tk, self.ttk
        f = ttk.Frame(self.root, padding=(16, 0))
        f.grid(row=3, column=0, sticky="nsew")
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self.text = tk.Text(f, wrap="word", height=10, relief="solid", borderwidth=1, padx=8, pady=6,
                            font=(self.family, 10), state="disabled")
        self.text.grid(row=0, column=0, sticky="nsew")
        self.scroll = ttk.Scrollbar(f, orient="vertical", command=self.text.yview)
        self.scroll.grid(row=0, column=1, sticky="ns")
        self.text.configure(yscrollcommand=self.scroll.set)
        self.text.tag_configure("ok", foreground=COLORS["ok"])
        self.text.tag_configure("err", foreground=COLORS["err"])
        self.text.tag_configure("info", foreground=COLORS["info"])
        self.text.tag_configure("head", font=(self.family, 10, "bold"))

    def _build_bottom(self):
        tk, ttk = self.tk, self.ttk
        f = ttk.Frame(self.root, padding=(16, 8, 16, 12))
        f.grid(row=4, column=0, sticky="ew")
        f.columnconfigure(5, weight=1)
        self.history_btn = ttk.Button(f, text="最近下載", command=self.show_history)
        self.history_btn.grid(row=0, column=0, padx=(0, 8))
        self.queue_btn = ttk.Button(f, text="補下載離線連結", command=self.run_queue)
        self.queue_btn.grid(row=0, column=1)
        self.engines_btn = ttk.Button(f, text="更新下載引擎", command=self.update_engines)
        self.engines_btn.grid(row=0, column=2, padx=(8, 0))
        # 登入用 cookies：一個下拉選單，資料夾、匯出工具、各網站登入頁、教學都在這裡
        self.cookies_btn = ttk.Menubutton(f, text="登入用 cookies ▾")
        self.cookies_menu = tk.Menu(self.cookies_btn, tearoff=0)
        for label, action in cookie_menu_items():
            if label is None:
                self.cookies_menu.add_separator()
            else:
                self.cookies_menu.add_command(label=label, command=action)
        self.cookies_btn["menu"] = self.cookies_menu
        self.cookies_btn.grid(row=0, column=3, padx=(8, 0))
        self.legal_btn = ttk.Button(f, text="聲明、隱私", command=self.show_disclaimer)
        self.legal_btn.grid(row=0, column=4, padx=(8, 0))

    # ---- 動作 ----
    def log(self, msg, tag=None):
        if tag is None:
            s = str(msg).lstrip()
            tag = "ok" if s.startswith("✓") else "err" if s.startswith(("✗", "🔒", "⚠")) else \
                "info" if s.startswith(("◷", "→", "⇪", "·", "↻")) else "head" if s.startswith("[") else None
        self.text.configure(state="normal")
        self.text.insert("end", str(msg) + "\n", (tag,) if tag else ())
        self.text.configure(state="disabled")
        self.text.see("end")

    def _save_options(self):
        q = dict(QUALITY).get(self.quality_var.get(), "best")
        self.cfg = config.set_values(config.load(), [f"quality={q}", f"audio_only={self.audio_var.get()}"])
        config.save(self.cfg)

    def paste(self):
        try:
            text = self.root.clipboard_get()
        except self.tk.TclError:
            text = ""
        urls = sites.extract_urls(text)
        if urls:
            have = sites.extract_urls(self.url_var.get())          # 可以一直貼：接在已經貼上的後面
            merged = have + [u for u in urls if u not in have]
            self.url_var.set(" ".join(merged))
            self.url_entry.icursor("end")
            if len(merged) > 1:
                self.log(f"共 {len(merged)} 個網址，按「下載」一次全部下載", "info")
        else:
            self.log("剪貼簿裡沒有網址", "err")

    def autofill_clipboard(self):
        """視窗一出現、或切回視窗時：剪貼簿有新的網址、輸入框又是空的，就自動填好。"""
        if self.url_var.get().strip():
            return
        try:
            text = self.root.clipboard_get()
        except self.tk.TclError:
            return
        urls = sites.extract_urls(text)
        if urls and urls[0] != self._last_clip:
            self._last_clip = urls[0]
            self.url_var.set(" ".join(urls))

    def download(self):
        text = self.url_var.get().strip()
        urls = sites.extract_urls(text)
        if not urls:
            self.log("沒有找到網址：把 Instagram、YouTube…的網址貼到上面再按下載", "err")
            return
        self._last_clip = urls[0]
        self.url_var.set("")
        if len(urls) > 1:
            self.log(f"一次下載 {len(urls)} 個網址", "info")
        self.worker.submit("grab", " ".join(urls), cfg=config.load())
        self._refresh_status()

    def run_queue(self):
        self.worker.submit("queue", cfg=config.load())
        self._refresh_status()

    def _auto_queue_tick(self):
        """每 60 秒：離線佇列有東西、沒有別的下載在跑，就交給背景看有沒有網路、有就自動補下載。"""
        try:
            if linkqueue.due():
                self.worker.auto_queue(cfg=config.load())
        except Exception:
            pass
        finally:
            self.root.after(AUTO_QUEUE_MS, self._auto_queue_tick)

    def update_engines(self):
        self.log("更新下載引擎（yt-dlp、gallery-dl）…", "info")
        self.worker.submit("engines")
        self._refresh_status()

    def grab_clipboard(self):
        """工作列右鍵「下載剪貼簿裡的網址」。"""
        try:
            text = self.root.clipboard_get()
        except self.tk.TclError:
            text = ""
        urls = sites.extract_urls(text)
        if not urls:
            self.log("剪貼簿裡沒有網址：先複製 Instagram、YouTube…的網址", "err")
            return
        self.url_var.set(" ".join(urls))
        self.download()

    def show_history(self):
        """最近下載的視窗：雙擊一列打開那個檔案所在的資料夾。"""
        tk, ttk = self.tk, self.ttk
        if getattr(self, "history_win", None) is not None and self.history_win.winfo_exists():
            self.history_win.lift()
            self._fill_history()
            return
        win = tk.Toplevel(self.root)
        win.title("最近下載")
        win.geometry("760x420")
        win.minsize(520, 300)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)
        cols = ("time", "status", "site", "files")
        tree = ttk.Treeview(win, columns=cols, show="headings", selectmode="browse")
        for col, title, width in (("time", "時間", 130), ("status", "結果", 90), ("site", "網站", 90),
                                  ("files", "檔案 / 網址", 420)):
            tree.heading(col, text=title)
            tree.column(col, width=width, stretch=(col == "files"), anchor="w")
        tree.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        sb = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
        sb.grid(row=0, column=1, sticky="ns", pady=12, padx=(0, 12))
        tree.configure(yscrollcommand=sb.set)
        bar = ttk.Frame(win, padding=(12, 0, 12, 12))
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        bar.columnconfigure(0, weight=1)
        ttk.Label(bar, text="雙擊一列（或按 Enter）：打開檔案所在的資料夾", style="Sub.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(bar, text="重新整理", command=self._fill_history).grid(row=0, column=1)
        tree.bind("<Double-1>", self._open_history_item)
        tree.bind("<Return>", self._open_history_item)
        win.bind("<Escape>", lambda e: win.destroy())
        self.history_win, self.history_tree, self.history_scroll = win, tree, sb
        self._fill_history()
        rows = tree.get_children()
        if rows:                                      # 打開就可以用 ↑ ↓ 選、Enter 打開，不用先拿滑鼠點一下
            tree.selection_set(rows[0])
            tree.focus(rows[0])
        tree.focus_set()

    def _fill_history(self):
        tree = self.history_tree
        tree.delete(*tree.get_children())
        self._history_items = history.recent(300)
        for i, it in enumerate(self._history_items):
            files = it.get("files") or []
            shown = "、".join(Path(f).name for f in files[:3]) + ("…" if len(files) > 3 else "")
            tree.insert("", "end", iid=str(i), values=(it.get("time", ""),
                                                        history.STATUS_TEXT.get(it.get("status"), it.get("status", "")),
                                                        it.get("site", ""), shown or it.get("url", "")))

    def _open_history_item(self, _event=None):
        sel = self.history_tree.selection()
        if not sel:
            return
        it = self._history_items[int(sel[0])]
        files = [Path(f) for f in it.get("files") or []]
        folder = next((f.parent for f in files if f.exists()), paths.downloads() / it.get("site", ""))
        open_folder(folder)

    def handle_command(self, command):
        """另一個 Magpie（雙擊圖示、工作列右鍵選單）傳來的動作：視窗跳到最前面，再做那件事。"""
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(300, lambda: self.root.attributes("-topmost", False))
            self.root.focus_force()
        except Exception:
            pass
        if command == "grab-clipboard":
            self.grab_clipboard()
        elif command == "run-queue":
            self.run_queue()
        elif command == "history":
            self.show_history()

    def show_disclaimer(self):
        from tkinter import messagebox
        messagebox.showinfo("免責聲明、你的資料", DISCLAIMER + "\n\n" + PRIVACY, parent=self.root)

    def _refresh_queue(self):
        n = len(linkqueue.load())
        self.queue_btn.configure(text=f"補下載離線連結（{n}）" if n else "補下載離線連結")

    def _refresh_status(self):
        n = self.worker.pending - (1 if self.worker.checking else 0)    # 背景看網路不算「下載中」
        self.status.configure(text=f"下載中…（還有 {n} 件）" if n else "待命中")

    def _poll(self):
        try:
            while True:
                kind, data = self.worker.messages.get_nowait()
                if kind == "log":
                    self.log(data)
                elif kind == "done":
                    self._refresh_queue()
                    self.log("")
                self._refresh_status()
        except _queue.Empty:
            pass
        self.root.after(150, self._poll)

    # ---- 自我檢查（雲端測試用）----
    def layout_problems(self):
        """重要的元件有沒有被切掉（超出視窗）或沒顯示。回傳有問題的元件名稱。"""
        self.root.update_idletasks()
        rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
        rw, rh = self.root.winfo_width(), self.root.winfo_height()
        names = ("subtitle", "url_entry", "paste_btn", "download_btn", "quality_box", "audio_chk", "folder_btn",
                 "text", "scroll", "history_btn", "queue_btn", "engines_btn", "cookies_btn", "legal_btn", "status")
        bad = []
        for name in names:
            w = getattr(self, name)
            x, y = w.winfo_rootx() - rx, w.winfo_rooty() - ry
            if not w.winfo_ismapped() or w.winfo_width() < 2 or x < 0 or y < 0 \
                    or x + w.winfo_width() > rw + 1 or y + w.winfo_height() > rh + 1:
                bad.append(name)
        return bad


def main(flags=()):
    import tkinter as tk
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(desktop.APP_ID)  # 工作列用自己的圖示
            ctypes.windll.shcore.SetProcessDpiAwareness(1)                                   # 高解析度螢幕字不糊
        except Exception:
            pass
        if not desktop.shortcuts_ok():
            # 舊版建的捷徑沒有程式 ID（釘選到工作列會壞）或被刪掉了：在背景默默重建
            threading.Thread(target=desktop.create_shortcuts, kwargs={"out": lambda *_: None},
                             daemon=True).start()
    import queue as _queue
    from . import single
    command = single.command_from_flags(flags)
    if single.send(command):
        return 0                                     # 已經有 Magpie 視窗開著：交給它，不開第二個
    root = tk.Tk()
    app = App(root, check_updates=True)
    from . import __version__ as _ver
    from . import yeepstatus
    yeepstatus.mark_running(_ver)                    # v0.6.0：Yeep Hub 卡片的「開著」
    threading.Thread(target=yeepstatus.write, daemon=True).start()   # Yeep Hub 卡片的即時數據（離線佇列、最近下載）
    inbox = _queue.Queue()
    try:
        server = single.Server(inbox.put)
    except OSError:
        server = None                                # 開不了也沒關係：只是不能合併視窗

    def poll_commands():
        while True:
            try:
                app.handle_command(inbox.get_nowait())
            except _queue.Empty:
                break
        root.after(300, poll_commands)
    root.after(300, poll_commands)
    # 工作列右鍵選單（Jump List）帶進來的動作
    if command != "show":
        root.after(600, lambda: app.handle_command(command))
    try:
        root.mainloop()
    finally:
        if server:
            server.close()
    return 0


class _SelfTestEngine:
    NAME = "ytdlp"

    @staticmethod
    def available():
        return True, "selftest"

    @staticmethod
    def download(job):
        from .engines import Download
        p = Path(job.workdir) / "selftest clip [abc].mp4"
        p.write_bytes(b"selftest")
        return [Download(path=p, title="selftest")]


def keyboard_problems(app, root):
    """自我檢查（v0.7.0）：從網址框一直按 Tab，每個按鈕都要走得到；Enter 按得下去；下拉選單以外不用滑鼠。"""
    want = ("url_entry", "paste_btn", "download_btn", "quality_box", "audio_chk", "folder_btn",
            "history_btn", "queue_btn", "engines_btn", "cookies_btn", "legal_btn")
    seen, w = [], app.url_entry
    for _ in range(60):
        if str(w) in seen:
            break
        seen.append(str(w))
        w = w.tk_focusNext()
    problems = [f"只用 Tab 走不到：{n}" for n in want if str(getattr(app, n)) not in seen]
    before = app.audio_var.get()
    app.audio_chk.focus_force()
    root.update()
    app.audio_chk.event_generate("<Return>")
    root.update()
    if app.audio_var.get() == before:
        problems.append("走到「只要聲音」按 Enter 沒有反應")
    app.audio_var.set(before)
    app._save_options()
    return problems


def cursor_end_problems(app, root):
    """自我檢查：網址框點進去（得到焦點）時，游標要在文字最後、不全選。"""
    entry = app.url_entry
    text = "https://youtu.be/selftest-cursor"
    app.url_var.set(text)
    entry.icursor(0)
    entry.selection_range(0, "end")
    app.download_btn.focus_set()
    root.update()
    entry.event_generate("<FocusIn>")
    root.update()
    problems = []
    if entry.index("insert") != len(text) or entry.selection_present():
        problems.append(f"網址框點進去時游標沒有在最後（在 {entry.index('insert')}，全長 {len(text)}）")
    app.url_var.set("")
    return problems


def selftest(screenshot=None, out=print):
    """雲端測試用：開視窗 → 兩種大小、125% 縮放都檢查排版 → 用假的引擎下載一次 → 截圖 → 關閉、清掉暫存資料。"""
    import gc
    import shutil
    import tempfile
    import tkinter as tk
    tmp = tempfile.mkdtemp(prefix="magpie_gui_")
    old_home = os.environ.get("MAGPIE_HOME")
    os.environ["MAGPIE_HOME"] = tmp
    problems = []
    root = None
    try:
        engines = {"ytdlp": _SelfTestEngine, "gallerydl": _SelfTestEngine, "ogmeta": _SelfTestEngine}
        for scale in (1.25, None):
            root = tk.Tk()
            if scale:                                # 建畫面之前就要設，字才會真的變大（v0.7.0 以前設了沒有作用）
                root.tk.call("tk", "scaling", scale * 96 / 72)
            app = App(root, Worker(engines=engines, is_online=lambda: True))
            for size in ("980x640", "720x480"):
                root.geometry(size)
                root.update()
                time.sleep(0.2)
                root.update()
                bad = app.layout_problems()
                if bad:
                    problems.append(f"{size}{' ×' + str(scale) if scale else ''} 被切掉：{', '.join(bad)}")
                wrap = int(str(app.subtitle.cget("wraplength")))
                if wrap > root.winfo_width():
                    problems.append(f"{size} 副標題換行寬度 {wrap} 比視窗寬（{root.winfo_width()}）")
            if scale:
                root.destroy()
                app = root = None                    # 在主執行緒收乾淨：留給背景執行緒收的話，Mac 的 Tcl 會直接中止整個程式
                gc.collect()
        problems.extend(cursor_end_problems(app, root))
        problems.extend(keyboard_problems(app, root))
        from unittest import mock
        with mock.patch("magpie.updater.maybe_auto_update", return_value=None):
            app.url_var.set("看看這個 https://youtu.be/selftest")
            app.download()
            app.worker.wait(20)
        for _ in range(5):
            root.update()
            time.sleep(0.1)
        app.handle_command("show")                   # 另一個 Magpie 傳來「跳到最前面」
        app.handle_command("history")                # 工作列右鍵選單的「最近下載」
        root.update()
        time.sleep(0.2)
        root.update()
        if not app.history_tree.get_children():
            problems.append("最近下載是空的（應該有剛才那一筆）")
        if not app.history_tree.selection():
            problems.append("最近下載打開時沒有先選第一筆（只用鍵盤的人要先拿滑鼠點）")
        hw = app.history_win
        for w, name in ((app.history_tree, "history_tree"), (app.history_scroll, "history_scroll")):
            if not w.winfo_ismapped() or w.winfo_rootx() + w.winfo_width() > hw.winfo_rootx() + hw.winfo_width() + 1:
                problems.append(f"最近下載視窗被切掉：{name}")
        hw.destroy()
        log = app.text.get("1.0", "end")
        if "✓" not in log:
            problems.append("下載沒有成功：\n" + log[-800:])
        if not list((paths.downloads() / "youtube").glob("*.mp4")):
            problems.append("檔案沒有存到 downloads/youtube")
        if screenshot:
            root.tk.call("tk", "scaling", 96 / 72)
            root.geometry("980x640+40+40")
            root.lift()
            root.update()
            time.sleep(0.8)
            root.update()
            try:
                from PIL import ImageGrab
                x, y = root.winfo_rootx(), root.winfo_rooty()
                Path(screenshot).parent.mkdir(parents=True, exist_ok=True)
                ImageGrab.grab(bbox=(x, y, x + root.winfo_width(), y + root.winfo_height())).save(screenshot)
                out(f"截圖：{screenshot}")
            except Exception as e:
                out(f"（沒有截圖：{e}）")
    finally:
        if root is not None:
            root.destroy()
        if old_home is None:
            os.environ.pop("MAGPIE_HOME", None)
        else:
            os.environ["MAGPIE_HOME"] = old_home
        shutil.rmtree(tmp, ignore_errors=True)
    if problems:
        for p in problems:
            out(f"✗ {p}")
        return 1
    out("✓ 視窗自我檢查通過")
    return 0
