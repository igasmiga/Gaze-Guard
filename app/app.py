"""GazeGuard window (tkinter): pages, calibration, study session, report, accuracy test."""
import csv
import ctypes
import random
import re
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageOps, ImageTk

import memes
from attention import Attention, career, mmss
from camera import Camera
from gaze import Calibration, classify, fit_gain, median_gaze, screen_zone
from sound import Sound

PAPER, INK, SOFT, LINE = "#edf3ee", "#13251c", "#50645a", "#bfcec4"
GO, YELLOW, RED, CARD = "#1b7446", "#ffd60a", "#d91f2b", "#ffffff"
STATE_COLORS = {"screen": GO, "notes": "#4b9be0", "away": RED}
MODES = {"Normal: 5, 15, 30 seconds": (5, 15, 30), "Strict: 3, 8, 15 seconds": (3, 8, 15),
         "Demo: 2, 5, 9 seconds": (2, 5, 9)}
LEVEL_BG = [PAPER, "#fff3b8", "#c9c9c9", RED]
WALL_ALPHA = [0, .55, .95, 1]
TITLES = ["GazeGuard", "Hey. Back to work", "Your CV is shrinking", "UNEMPLOYED"]


def now_ms():
    return time.perf_counter() * 1000


def reduced_motion():
    """True when animations are switched off in Windows settings."""
    if sys.platform != "win32":
        return False
    on = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
    return not on.value


class App:
    def __init__(self, camera_index=0):
        if sys.platform == "win32":
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except OSError:
                pass
        self.root = root = tk.Tk()
        self.s = root.winfo_fpixels("1i") / 96
        root.title(TITLES[0])
        root.configure(bg=PAPER)
        root.geometry(f"{self.px(1000)}x{self.px(740)}")
        root.minsize(self.px(880), self.px(680))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Escape>", self.on_escape)
        root.report_callback_exception = self.on_error
        self.style()

        self.camera = Camera(camera_index, self.px(168))
        self.sound = Sound()
        self.cal = None
        self.own = []
        self.flow = None
        self.page = None
        self.on_frame = None
        self.seen = 0
        self.att = None
        self.paused = False
        self.level = 0
        self.shout_t = 0
        self.acc_rows = []
        self.still = reduced_motion()

        self.build_wall()
        self.pages = {}
        for build in (self.build_start, self.build_ready, self.build_session, self.build_report,
                      self.build_accres, self.build_cal, self.build_acc):
            build()
        self.show("start")
        self.poll()

    def run(self):
        self.root.mainloop()

    def close(self):
        self.flow = None
        self.sound.close()
        self.camera.close()
        self.root.destroy()

    def on_error(self, *exc):
        import traceback
        traceback.print_exception(*exc)
        self.sound.siren = False
        messagebox.showerror("GazeGuard", f"Something went wrong: {exc[1]}")

    # ---------- widgets ----------
    def px(self, n):
        return round(n * self.s)

    def font(self, size, weight="normal"):
        return "Segoe UI", -self.px(size), weight

    def big(self, size):
        return "Impact", -self.px(size)

    def style(self):
        st = ttk.Style()
        st.theme_use("clam")
        st.configure("TCombobox", padding=self.px(8), fieldbackground="#fff", foreground=INK)
        st.map("TCombobox", fieldbackground=[("readonly", "#fff")], foreground=[("readonly", INK)],
               selectbackground=[("readonly", "#fff")], selectforeground=[("readonly", INK)])
        self.root.option_add("*TCombobox*Listbox.font", self.font(16))
        st.configure("Treeview", font=self.font(16), rowheight=self.px(32), background=PAPER,
                     fieldbackground=PAPER, foreground=INK, borderwidth=0)
        st.configure("Treeview.Heading", font=self.font(15, "bold"), background=PAPER,
                     foreground=INK, relief="flat", padding=self.px(6))

    def label(self, parent, text="", size=17, weight="normal", fg=INK, big=False, **kw):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=fg, justify="left", anchor="w",
                        font=self.big(size) if big else self.font(size, weight), **kw)

    def button(self, parent, text, command, alt=False):
        bg, fg = (parent["bg"], INK) if alt else (INK, "#fff")
        b = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, font=self.font(17, "bold"),
                      activebackground=LINE if alt else "#2b4a3a", activeforeground=fg,
                      disabledforeground="#9aa8a0", relief="solid" if alt else "flat",
                      bd=self.px(2) if alt else 0, padx=self.px(20), pady=self.px(8), cursor="hand2",
                      highlightthickness=self.px(3), highlightbackground=parent["bg"],
                      highlightcolor=GO)
        b.bind("<Return>", lambda e: b.invoke())
        return b

    def row(self, parent, *buttons, top=20):
        """buttons: (text, command) tuples; the first one is the main one."""
        f = tk.Frame(parent, bg=parent["bg"])
        f.pack(anchor="w", pady=(self.px(top), 0))
        made = [self.button(f, text, cmd, alt=i > 0) for i, (text, cmd) in enumerate(buttons)]
        for b in made:
            b.pack(side="left", padx=(0, self.px(12)))
        return made

    def field(self, grid, r, c, title, widget):
        """widget: function(parent) -> widget"""
        f = tk.Frame(grid, bg=grid["bg"])
        f.grid(row=r, column=c, sticky="new", padx=(0, self.px(18)), pady=self.px(8))
        self.label(f, title, 15, "bold").pack(fill="x", pady=(0, self.px(5)))
        w = widget(f)
        w.pack(fill="x", ipady=self.px(7) if isinstance(w, tk.Entry) and not isinstance(w, ttk.Entry) else 0)
        return w

    def entry(self, var):
        return lambda p: tk.Entry(p, textvariable=var, font=self.font(17), fg=INK, relief="solid", bd=1,
                                  highlightthickness=self.px(2), highlightcolor=GO, highlightbackground=PAPER)

    def choice(self, var, values):
        return lambda p: ttk.Combobox(p, textvariable=var, values=values, state="readonly",
                                      font=self.font(16))

    def new_page(self, name, full=False):
        f = tk.Frame(self.root, bg=PAPER)
        place = dict(x=0, y=0, relwidth=1, relheight=1) if full else dict(relx=.5, rely=.5, anchor="center")
        self.pages[name] = f, place
        if not full:
            tk.Frame(f, bg=PAPER, width=self.px(820)).pack()  # fixed page width
        return f

    def show(self, name):
        for f, _ in self.pages.values():
            f.place_forget()
        f, place = self.pages[name]
        f.place(**place)
        self.page = name
        self.root.attributes("-fullscreen", name in ("cal", "acc"))
        self.root.focus_set()

    # ---------- steps that wait: generators instead of async functions ----------
    # A flow yields a number (sleep for that many ms) or a function that receives a "resume" callback.
    def start_flow(self, gen):
        self.flow = gen
        self.advance(gen)

    def advance(self, gen, value=None):
        if self.flow is not gen:  # cancelled
            return
        try:
            wait = gen.send(value)
        except StopIteration:
            if self.flow is gen:
                self.flow = None
            return
        except Exception:
            self.flow = None
            self.start_button["state"] = "normal"
            raise
        if callable(wait):
            wait(lambda v: self.advance(gen, v))
        else:
            self.root.after(int(wait), lambda: self.advance(gen))

    def collect(self, ms):
        out, t = [], now_ms()
        while now_ms() - t < ms:
            if self.camera.latest:
                out.append(self.camera.latest)
            yield 70
        return out

    def on_escape(self, _event=None):
        if self.page in ("cal", "acc"):
            self.flow = None
            self.start_button["state"] = "normal"
            self.show("ready" if self.cal else "start")

    # ---------- start ----------
    def build_start(self):
        p = self.new_page("start")
        self.label(p, "GazeGuard", 100, big=True).pack(anchor="w")
        self.label(p, "Study in front of your webcam. Look away for too long and your future career "
                      "starts to collapse, loudly.", wraplength=self.px(640)).pack(anchor="w", pady=self.px(10))
        g = tk.Frame(p, bg=PAPER)
        g.pack(fill="x", pady=self.px(14))
        g.columnconfigure((0, 1), weight=1, uniform="f")
        self.name = tk.StringVar(value="Iga")
        self.name.trace_add("write", lambda *_: len(self.name.get()) > 20 and self.name.set(self.name.get()[:20]))
        self.mode = tk.StringVar(value=next(iter(MODES)))
        self.field(g, 0, 0, "Your name", self.entry(self.name))
        self.field(g, 0, 1, "Patience", self.choice(self.mode, list(MODES)))
        volume = self.field(g, 1, 0, "Alarm volume", lambda f: tk.Scale(
            f, from_=0, to=100, orient="horizontal", bg=PAPER, fg=INK, troughcolor="#dce6df",
            activebackground=GO, highlightthickness=0, bd=0, font=self.font(13),
            command=lambda v: setattr(self.sound, "volume", float(v) / 100)))
        volume.set(45)
        self.files_button = self.field(g, 1, 1, "Add your own memes", lambda f: self.button(
            f, "Choose pictures", self.choose_files, alt=True))
        self.start_button, = self.row(p, ("Turn on camera and calibrate", lambda: self.start_flow(self.turn_on())))
        self.msg = self.label(p, "", 15, fg=SOFT, wraplength=self.px(800))
        self.msg.pack(anchor="w", pady=(self.px(10), 0))
        self.label(p, "Video is processed on this computer. It is never recorded or uploaded.",
                   15, fg=SOFT).pack(anchor="w", pady=self.px(6))

    def choose_files(self):
        paths = filedialog.askopenfilenames(
            parent=self.root, title="Your memes",
            filetypes=[("Pictures", "*.png *.jpg *.jpeg *.webp *.gif *.bmp"), ("All files", "*.*")])
        if not paths:
            return
        self.own, bad = [], 0
        for path in paths[:12]:
            try:
                with Image.open(path) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    im.thumbnail((900, 900))
                    self.own.append(im)
            except (OSError, ValueError):
                bad += 1
        self.files_button["text"] = f"{len(self.own)} added" + (f", {bad} unreadable" if bad else "")

    def turn_on(self):
        self.start_button["state"] = "disabled"
        self.sound.start()
        self.msg.config(text="Loading face tracking. This can take a moment.", fg=SOFT)
        if self.camera.state in ("off", "error"):
            self.camera.start()
        while self.camera.state == "starting":
            yield 100
        self.start_button["state"] = "normal"
        if self.camera.state == "error":
            self.msg.config(text=self.camera.error, fg=RED)
            return
        self.msg["text"] = ""
        yield from self.calibrate()

    # ---------- calibration ----------
    def build_cal(self):
        p = self.new_page("cal", full=True)
        self.dot = tk.Canvas(p, bg=PAPER, highlightthickness=0)
        self.dot.place(x=0, y=0, relwidth=1, relheight=1)
        mid = tk.Frame(p, bg=PAPER)
        mid.place(relx=.5, rely=.3, anchor="center")
        self.cal_title = self.label(mid, "", 38, big=True)
        self.cal_title.pack()
        self.cal_text = self.label(mid, "", wraplength=self.px(620))
        self.cal_text.configure(justify="center")
        self.cal_text.pack(pady=self.px(10))
        self.cal_buttons = tk.Frame(mid, bg=PAPER)
        self.cal_buttons.pack()
        self.label(p, "Esc: cancel", 14, fg=SOFT).place(relx=.5, rely=.98, anchor="s")

    def say(self, title, text=""):
        self.cal_title["text"], self.cal_text["text"] = title, text

    def ask(self, title, text, *buttons):
        """Flow step: shows (label, value) buttons and returns the value of the clicked one."""
        self.say(title, text)

        def clear():
            for b in self.cal_buttons.winfo_children():
                b.destroy()
            self.cal_buttons.configure(width=1, height=1)

        def wait(resume):
            clear()
            for i, (caption, value) in enumerate(buttons):
                b = self.button(self.cal_buttons, caption, lambda v=value: (clear(), resume(v)), alt=i > 0)
                b.pack(side="left", padx=self.px(6))
                if i == 0:
                    b.focus_set()
        return (yield wait)

    def place_dot(self, x=None, y=None):
        self.dot.delete("all")
        if x is None:
            return
        cx, cy = self.dot.winfo_width() * x / 100, self.dot.winfo_height() * y / 100
        for r, color in ((26, "#c3daca"), (17, GO), (4, "#fff")):
            r = self.px(r)
            self.dot.create_oval(cx - r, cy - r, cx + r, cy + r, fill=color, outline="")

    def calibrate(self):
        self.show("cal")
        while True:
            self.place_dot()
            yield from self.ask("Sit the way you study", "You need light on your face and both eyes visible. "
                                "Calibration takes about 20 seconds.", ("Begin", 1))
            self.place_dot(50, 62)
            self.say("Keep your eyes on the dot",
                     "Now slowly turn your head left and right, about 20 degrees each way.")
            yield 700
            gain = fit_gain((yield from self.collect(5000)))
            self.say("Follow the dot with your eyes")
            points, total = [], 0
            for x, y in ((50, 50), (6, 8), (94, 8), (94, 92), (6, 92)):
                self.place_dot(x, y)
                yield 900
                s = yield from self.collect(1100)
                total += len(s)
                if s:
                    points.append(median_gaze(s, gain))
            self.place_dot()
            if len(points) == 5 and total >= 10:
                break
            if not (yield from self.ask("I could not see your face",
                                        "Add some light in front of you, move closer and try again.",
                                        ("Try again", 1), ("Back", 0))):
                self.show("ready" if self.cal else "start")
                return
        cal = Calibration(gain, screen_zone(points))
        if (yield from self.ask("Do you use paper notes?", "If you do, looking at them will count as studying.",
                                ("Yes, calibrate them", 1), ("No notes", 0))):
            self.say("Look at your notes now", "Keep looking until you hear the beep.")
            yield 1500
            s = yield from self.collect(2500)
            self.sound.beep(880, .15)
            if len(s) > 3:
                cal.notes = median_gaze(s, gain)
            else:
                yield from self.ask("I lost your face when you looked down",
                                    "Raise your notes a little or tilt the camera down. For now, only the "
                                    "screen counts.", ("Continue", 1))
        self.cal = cal
        self.cal_info["text"] = (f"Screen zone: {cal.screen[1] - cal.screen[0]:.0f}° wide. "
                                 f"Notes: {'included' if cal.notes else 'not included'}. "
                                 "Look away and the countdown starts.")
        self.show("ready")

    def build_ready(self):
        p = self.new_page("ready")
        self.label(p, "Calibration done", 38, big=True).pack(anchor="w")
        self.cal_info = self.label(p, "", wraplength=self.px(800))
        self.cal_info.pack(anchor="w", pady=self.px(10))
        self.row(p, ("Start studying", self.start_session), ("Run accuracy test", self.open_accuracy),
                 ("Calibrate again", lambda: self.start_flow(self.calibrate())))

    # ---------- meme wall ----------
    def build_wall(self):
        self.wall = tk.Canvas(self.root, bg=PAPER, highlightthickness=0)
        self.wall.place(x=0, y=0, relwidth=1, relheight=1)
        self.news = tk.Canvas(self.root, bg=RED, highlightthickness=0, height=self.px(62))
        self.lanes, self.lane_photos, self.lane_items = [], {}, []
        self.wall_size = None
        self.wall_t = self.news_t = 0
        self.last_tick = now_ms()

    def make_lanes(self):
        """Draws the cards; done when a session starts and after the window changes size."""
        self.wall_size = self.root.winfo_width(), self.root.winfo_height()
        h = (self.wall_size[1] - self.px(62)) // 3 - self.px(14)
        h = max(self.px(150), min(self.px(300), h))
        name = self.name.get().strip() or "Student"
        self.lanes = [memes.lane(i, name, self.own, h, self.s) for i in range(3)]
        self.lane_photos = {}
        self.draw_wall()

    def draw_wall(self):
        """Puts the lanes for the current alarm level on the canvas."""
        self.wall.delete("all")
        self.wall.configure(bg=LEVEL_BG[self.level])
        self.lane_items = []
        if not self.level or not self.lanes:
            return
        if self.level not in self.lane_photos:
            photos = []
            for img, mask in self.lanes:
                base = Image.new("RGB", img.size, LEVEL_BG[self.level])
                photos.append(ImageTk.PhotoImage(Image.composite(
                    Image.blend(base, img, WALL_ALPHA[self.level]), base, mask)))
            self.lane_photos[self.level] = photos
        width, height = self.wall_size
        for i, photo in enumerate(self.lane_photos[self.level]):
            y = (height - self.px(62)) * (i + .5) / 3
            copies = width // photo.width() + 2
            self.lane_items.append((photo.width(), [
                self.wall.create_image(0, y, image=photo, anchor="w") for _ in range(copies)]))
        self.move_wall()

    def move_wall(self):
        for (width, items), seconds in zip(self.lane_items, (46, -58, 46)):
            shift = self.wall_t / seconds % 1 * width
            for k, item in enumerate(items):
                self.wall.coords(item, k * width - shift, self.wall.coords(item)[1])

    def show_news(self, on):
        if not on:
            self.news.place_forget()
            return
        n, h = self.news, self.px(62)
        n.delete("all")
        self.ticker = n.create_text(0, h / 2, anchor="w", fill="#fff", font=self.big(30),
                                    text=memes.news(self.name.get().strip() or "Student"))
        badge = n.create_text(self.px(20), h / 2, anchor="w", text="BREAKING", fill="#111", font=self.big(30))
        box = n.bbox(badge)
        self.badge_w = box[2] + self.px(20)
        n.create_rectangle(0, 0, self.badge_w, h, fill=YELLOW, outline="")
        n.tag_raise(badge)
        box = n.bbox(self.ticker)
        self.ticker_w, self.news_t = box[2] - box[0], 0
        n.place(x=0, rely=1, anchor="sw", relwidth=1)
        self.move_news()

    def move_news(self):
        start = self.root.winfo_width() * .6
        x = self.badge_w + self.px(20)
        if not self.still:
            x = self.badge_w + start - self.news_t / 26 % 1 * (start + self.ticker_w + self.badge_w)
        self.news.coords(self.ticker, x, self.px(62) / 2)

    # ---------- session ----------
    def build_session(self):
        p = tk.Frame(self.root, bg=INK)
        self.pages["session"] = p, dict(relx=.5, rely=.47, anchor="center")
        self.border = p
        self.desk = d = tk.Frame(p, bg=CARD, padx=self.px(34), pady=self.px(26))
        d.pack(padx=self.px(2), pady=self.px(2))
        tk.Frame(d, bg=CARD, width=self.px(750)).pack()
        top = tk.Frame(d, bg=CARD)
        top.pack(fill="x")
        self.preview = tk.Label(top, bg="#cfdcd3", bd=0)
        self.preview.pack(side="right", anchor="n")
        self.preview_photo = None
        left = tk.Frame(top, bg=CARD)
        left.pack(side="left", anchor="n")
        self.status = self.label(left, "", 20, "bold")
        self.status.pack(anchor="w")
        self.shout = self.label(left, "", 46, big=True, wraplength=self.px(550))
        self.clock = self.label(left, "00:00", 140, big=True)
        self.clock.pack(anchor="w")
        tk.Frame(d, bg=LINE, height=self.px(2)).pack(fill="x", pady=self.px(14))
        self.job = self.label(d, "")
        self.job.pack(anchor="w")
        bar = tk.Frame(d, bg="#dce6df", height=self.px(10))
        bar.pack(fill="x", pady=(self.px(8), 0))
        self.job_bar = tk.Frame(bar, bg=GO)
        _, self.pause_button = self.row(d, ("Finish and see report", self.finish),
                                        ("Take a break", self.toggle_pause))

    def start_session(self):
        self.flow = None
        self.show("session")
        if sys.platform == "win32":
            self.root.state("zoomed")
        self.root.update_idletasks()
        self.make_lanes()
        self.att = Attention(MODES[self.mode.get()])
        self.paused = False
        self.pause_button["text"] = "Take a break"
        self.status["text"] = "Focused"
        self.clock["text"] = "00:00"
        self.on_frame = self.session_frame

    def session_frame(self, f, preview, now):
        if preview is not None:
            self.show_preview(preview)
        if self.paused:
            self.att.suspend(now)
            return
        a = self.att
        a.step(classify(f, self.cal), now)
        self.set_level(a.level, now)
        self.clock["text"] = mmss(a.focus)
        seconds = int(a.away_ms // 1000)
        self.status["text"] = {"screen": "Focused on the screen", "notes": "Focused on your notes"}.get(
            a.state, f"Looking away: {seconds} s" if f else f"Nobody at the desk: {seconds} s")
        job, progress = self.career()
        self.job["text"] = f"Career outlook: {job}{['', '', ' (frozen)', ' (cancelled)'][a.level]}"
        self.job_bar.place(relwidth=progress, relheight=1)

    def career(self):
        return career(self.att.focus, demo=self.mode.get().startswith("Demo"))

    def show_preview(self, array):
        img = Image.fromarray(array)
        if self.level >= 2:
            img = ImageOps.grayscale(img).convert("RGB")
        if self.preview_photo is None:
            self.preview_photo = ImageTk.PhotoImage(img)
            self.preview["image"] = self.preview_photo
        else:
            self.preview_photo.paste(img)

    def set_level(self, level, now=0):
        if level and (level != self.level or now - self.shout_t > 6000):
            self.shout["text"] = random.choice(memes.SHOUT[level])
            self.shout_t = now
        if level == self.level:
            return
        if level > self.level:
            self.sound.beep(520 if level == 1 else 380, .35)
        self.sound.siren = level == 3
        self.level = level
        self.root.title(TITLES[level])
        self.draw_wall()
        self.show_news(level == 3)
        self.paint(self.desk, YELLOW if level == 3 else CARD)
        self.desk.pack(padx=self.px(6 if level == 3 else 2), pady=self.px(6 if level == 3 else 2))
        self.job_bar["bg"] = GO if level < 2 else "#8d9992"
        self.clock["font"] = self.big(64 if level else 140)
        if level:
            self.shout.pack(anchor="w", pady=(self.px(8), 0), before=self.clock)
        else:
            self.shout.pack_forget()

    def paint(self, widget, bg):
        """Changes the card colour, leaving the coloured parts alone."""
        if widget["bg"] in (CARD, YELLOW):
            widget["bg"] = bg
        if isinstance(widget, tk.Button):
            widget["highlightbackground"] = bg
        for child in widget.winfo_children():
            self.paint(child, bg)

    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_button["text"] = "Back to work" if self.paused else "Take a break"
        if self.paused:
            self.set_level(0)
            self.att.suspend(now_ms())
            self.status["text"] = "On a break. Nobody is judging you."

    def finish(self):
        self.on_frame = None
        self.set_level(0)
        a, (job, _) = self.att, self.career()
        pct = int(a.focus / a.total * 100 + .5) if a.total else 0
        self.verdict["text"] = (f"Hired: {job}" if pct >= 85 else
                                "Shortlisted, with concerns" if pct >= 60 else "The pigeon got the job")
        self.verdict2["text"] = f"You studied for {mmss(a.focus)} out of {mmss(a.total)}."
        for w, text in zip(self.stats, (mmss(a.focus), f"{pct}%", mmss(a.best), str(len(a.lapses)))):
            w["text"] = text
        self.lapse_table.delete(*self.lapse_table.get_children())
        for l in a.lapses:
            self.lapse_table.insert("", "end", values=(
                mmss(l.at), f"{l.ms / 1000:.0f} s", ["", "Warning", "CV shrinking", "Unemployed"][l.level]))
        if not a.lapses:
            self.lapse_table.insert("", "end", values=("No alarms.", "", "Your parents are proud."))
        self.show("report")
        self.draw_strip()

    # ---------- report ----------
    def build_report(self):
        p = self.new_page("report")
        self.verdict = self.label(p, "", 38, big=True)
        self.verdict.pack(anchor="w")
        self.verdict2 = self.label(p)
        self.verdict2.pack(anchor="w", pady=self.px(8))
        g = tk.Frame(p, bg=PAPER)
        g.pack(fill="x", pady=self.px(12))
        self.stats = []
        for i, text in enumerate(("focused", "of session time", "longest streak", "alarms")):
            g.columnconfigure(i, weight=1, uniform="s")
            n = self.label(g, "", 50, big=True)
            n.grid(row=0, column=i, sticky="w")
            self.label(g, text).grid(row=1, column=i, sticky="w")
            self.stats.append(n)
        self.strip = tk.Canvas(p, bg="#dce6df", height=self.px(44), highlightthickness=0)
        self.strip.pack(fill="x")
        self.strip.bind("<Configure>", lambda e: self.draw_strip())
        key = tk.Frame(p, bg=PAPER)
        key.pack(fill="x", pady=self.px(8))
        for state, text in (("screen", "Screen"), ("notes", "Notes"), ("away", "Away")):
            tk.Frame(key, bg=STATE_COLORS[state], width=self.px(14), height=self.px(14)).pack(side="left")
            self.label(key, text, 15, fg=SOFT).pack(side="left", padx=(self.px(6), self.px(14)))
        self.strip_info = self.label(key, "", 15, fg=SOFT)
        self.strip_info.pack(side="right")
        t = tk.Frame(p, bg=PAPER)
        t.pack(fill="x", pady=self.px(8))
        self.lapse_table = self.table(t, ("Drifted at", "For", "Alarm level"), 5)
        scroll = ttk.Scrollbar(t, command=self.lapse_table.yview)
        self.lapse_table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.lapse_table.pack(side="left", fill="x", expand=True)
        self.row(p, ("Study again", self.start_session), ("Download report (CSV)", self.save_session), top=10)

    def table(self, parent, columns, height):
        t = ttk.Treeview(parent, columns=columns, show="headings", height=height, selectmode="none")
        for c in columns:
            t.heading(c, text=c, anchor="w")
            t.column(c, anchor="w", width=self.px(180))
        return t

    def draw_strip(self):
        self.strip.delete("all")
        self.strip_info["text"] = ""
        if not self.att or not self.att.total:
            return
        k, h = self.strip.winfo_width() / self.att.total, self.px(44)
        for s in self.att.segs:
            item = self.strip.create_rectangle(s.at * k, 0, (s.at + s.ms) * k, h, width=0,
                                               fill=STATE_COLORS[s.state])
            info = f"{mmss(s.at)} {s.state}, {s.ms / 1000:.0f} s"
            self.strip.tag_bind(item, "<Enter>", lambda e, text=info: self.strip_info.config(text=text))

    def save_csv(self, name, rows):
        path = filedialog.asksaveasfilename(parent=self.root, initialfile=name, defaultextension=".csv",
                                            filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows(rows)
        except OSError as e:
            messagebox.showerror("GazeGuard", f"The file could not be saved: {e.strerror}")

    def save_session(self):
        self.save_csv("gazeguard-session.csv", [("start_s", "state", "duration_s")] + [
            (f"{s.at / 1000:.1f}", s.state, f"{s.ms / 1000:.1f}") for s in self.att.segs])

    # ---------- accuracy test ----------
    def build_acc(self):
        p = self.new_page("acc", full=True)
        mid = tk.Frame(p, bg=PAPER)
        mid.place(relx=.5, rely=.36, anchor="center")
        self.acc_title = self.label(mid, "", 38, big=True)
        self.acc_title.pack()
        self.acc_text = self.label(mid, "", wraplength=self.px(620))
        self.acc_text.configure(justify="center")
        self.acc_text.pack(pady=self.px(10))
        self.acc_form = f = tk.Frame(mid, bg=PAPER)
        g = tk.Frame(f, bg=PAPER)
        g.pack()
        self.pid, self.glasses = tk.StringVar(value="P01"), tk.StringVar(value="no")
        self.light = tk.StringVar(value="good")
        self.field(g, 0, 0, "Participant", self.entry(self.pid))
        self.field(g, 0, 1, "Glasses", self.choice(self.glasses, ["no", "yes"]))
        self.field(g, 0, 2, "Light", self.choice(self.light, ["good", "dim"]))
        self.row(f, ("Start test", lambda: self.start_flow(self.accuracy_test())), ("Cancel", self.on_escape))

    def open_accuracy(self):
        self.acc_title["text"] = "How accurate is it?"
        self.acc_text["text"] = ("You will be asked to look at different places. It takes about a minute. "
                                 "Keep your phone ready.")
        self.acc_form.pack()
        self.show("acc")

    def accuracy_test(self):
        self.acc_form.pack_forget()
        kinds = ["screen", "notes", "away"] if self.cal.notes else ["screen", "away"]
        order = kinds * 4
        random.shuffle(order)
        texts = {"screen": ("Look at the screen", "Read this sentence slowly, then read it again until the beep."),
                 "notes": ("Look at your notes", "Keep looking until the beep."),
                 "away": ("Look at your phone", "Hold it where you normally do. Keep looking until the beep.")}
        res = []
        for i, kind in enumerate(order):
            self.acc_title["text"] = texts[kind][0]
            self.acc_text["text"] = f"{texts[kind][1]} ({i + 1} of {len(order)})"
            self.sound.beep(500, .1)
            yield 2000
            t = now_ms()
            while now_ms() - t < 3000:
                if self.camera.state == "ready":  # a disconnected camera is not a wrong answer
                    res.append((kind, classify(self.camera.latest, self.cal)))
                yield 80
            self.sound.beep(900, .15)
            yield 500
        self.show_accuracy(res, kinds)

    def show_accuracy(self, res, kinds):
        pid = re.sub(r"[^\w-]", "", self.pid.get())[:12]
        self.acc_rows = [("participant", "glasses", "light", "true", "predicted", "samples")]
        t = self.acc_table
        t.delete(*t.get_children())
        t.configure(displaycolumns=["true"] + kinds)
        for a in kinds:
            n = [sum(r == (a, b) for r in res) for b in kinds]
            self.acc_rows += [(pid, self.glasses.get(), self.light.get(), a, b, c) for b, c in zip(kinds, n)]
            cells = {b: f"{c / (sum(n) or 1) * 100:.0f}%" for b, c in zip(kinds, n)}
            t.insert("", "end", values=(a, *(cells.get(b, "") for b in ("screen", "notes", "away"))))
        ok = sum((a == "away") == (b == "away") for a, b in res) / (len(res) or 1)
        self.acc_sum["text"] = (f"Studying or not studying was judged correctly in {ok * 100:.0f}% of {len(res)} "
                                "samples. Rows show what you did, columns show what the program thought.")
        self.show("accres")

    def build_accres(self):
        p = self.new_page("accres")
        self.label(p, "Accuracy test", 38, big=True).pack(anchor="w")
        self.acc_sum = self.label(p, "", wraplength=self.px(640))
        self.acc_sum.pack(anchor="w", pady=self.px(10))
        self.acc_table = self.table(p, ("true", "screen", "notes", "away"), 3)
        self.acc_table.heading("true", text="")
        self.acc_table.pack(fill="x", pady=self.px(10))
        self.row(p, ("Download results (CSV)", lambda: self.save_csv("gazeguard-accuracy.csv", self.acc_rows)),
                 ("Back", lambda: self.show("ready")))

    # ---------- main loop ----------
    def poll(self):
        """About 30 times a second: hand new camera frames to the session, move the memes."""
        try:
            now = now_ms()
            dt, self.last_tick = (now - self.last_tick) / 1000, now
            number, f, preview = self.camera.result
            if self.on_frame and self.camera.state in ("lost", "error"):
                self.set_level(0)
                self.att.suspend(now)
                self.status["text"] = "Camera disconnected. The clock is stopped."
            elif self.on_frame and number != self.seen:
                self.seen = number
                self.on_frame(f, preview, now)
            if self.page == "session":
                if self.wall_size != (self.root.winfo_width(), self.root.winfo_height()):
                    self.make_lanes()
                if self.level and not self.still:
                    self.wall_t += dt
                    self.move_wall()
                if self.level == 3:
                    self.news_t += dt
                    self.move_news()
        finally:
            self.root.after(33, self.poll)
