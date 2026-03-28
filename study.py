# study.py

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import math
import random
import time
import datetime
import threading

#  CONSTANTS & THEME
BG        = "#0f172a"
SURFACE   = "#1e293b"
SURFACE2  = "#263248"
SURFACE3  = "#2e3f5c"
ACCENT    = "#38bdf8"
ACCENT2   = "#818cf8"
GREEN     = "#34d399"
RED       = "#f87171"
YELLOW    = "#fbbf24"
TEXT      = "#e2e8f0"
TEXT2     = "#94a3b8"
TEXT3     = "#64748b"
BORDER    = "#1e3352"

FONT_TITLE  = ("Segoe UI", 22, "bold")
FONT_H2     = ("Segoe UI", 15, "bold")
FONT_H3     = ("Segoe UI", 12, "bold")
FONT_BODY   = ("Segoe UI", 11)
FONT_SMALL  = ("Segoe UI", 9)
FONT_MONO   = ("Consolas", 28, "bold")
FONT_MONO_S = ("Consolas", 11)

DATA_FILE = os.path.join(os.path.expanduser("~"), "studyflow_data.json")

MOTIVATIONS = [
    "Deep focus unlocks genius. 🧠",
    "One session at a time. You've got this! ⚡",
    "The expert was once a beginner. 🌱",
    "Stay locked in. 🔒",
    "Every minute counts. Make it count. ⏱️",
    "Progress over perfection. 📈",
    "You're building something great. 🏗️",
    "Focus is a superpower. 🦸",
]

#  DATA LAYER
def default_db():
    return {
        "studyLog": {},
        "flashcards": [],
        "quizzes": [],
        "grades": [],
        "settings": {"sound": True, "autobreak": False, "quotes": True},
        "streak": 0,
        "lastStudyDate": None,
    }

def load_db():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return default_db()

def save_db(db):
    with open(DATA_FILE, "w") as f:
        json.dump(db, f, indent=2)

def fmt_min(m):
    h = int(m) // 60
    mins = int(m) % 60
    return f"{h}h {mins}m" if h > 0 else f"{mins}m"

def today_key():
    return datetime.date.today().isoformat()

def yesterday_key():
    return (datetime.date.today() - datetime.timedelta(days=1)).isoformat()

#  HELPERS
def styled_btn(parent, text, cmd, color=ACCENT, fg="#0f172a", font=FONT_BODY,
               padx=18, pady=8, radius=8, full=False):
    """Flat modern button with hover effect."""
    btn = tk.Label(
        parent, text=text, bg=color, fg=fg,
        font=font, cursor="hand2", padx=padx, pady=pady,
    )
    def on_enter(e):
        try:
            import colorsys
            r = int(color[1:3], 16) / 255
            g = int(color[3:5], 16) / 255
            b = int(color[5:7], 16) / 255
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            v2 = min(1.0, v + 0.12)
            r2, g2, b2 = colorsys.hsv_to_rgb(h, s, v2)
            hover = "#{:02x}{:02x}{:02x}".format(int(r2*255), int(g2*255), int(b2*255))
            btn.config(bg=hover)
        except Exception:
            pass
    def on_leave(e):
        btn.config(bg=color)
    btn.bind("<Button-1>", lambda e: cmd())
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    if full:
        btn.pack(fill="x", padx=0, pady=0)
    return btn

def card_frame(parent, **kwargs):
    f = tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER,
                 highlightthickness=1, **kwargs)
    return f

def section_label(parent, text):
    tk.Label(parent, text=text, bg=SURFACE, fg=TEXT3,
             font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 6))

def separator(parent):
    tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", pady=8)

def entry_field(parent, label_text, var=None, placeholder="", show=None):
    tk.Label(parent, text=label_text, bg=SURFACE, fg=TEXT2,
             font=FONT_SMALL).pack(anchor="w")
    e = tk.Entry(parent, bg=SURFACE2, fg=TEXT, insertbackground=TEXT,
                 font=FONT_BODY, relief="flat", bd=0,
                 highlightbackground=BORDER, highlightthickness=1,
                 textvariable=var)
    if show:
        e.config(show=show)
    e.pack(fill="x", ipady=6, pady=(2, 10))
    if placeholder:
        e.insert(0, placeholder)
        e.config(fg=TEXT3)
        def on_focus_in(event):
            if e.get() == placeholder:
                e.delete(0, "end")
                e.config(fg=TEXT)
        def on_focus_out(event):
            if not e.get():
                e.insert(0, placeholder)
                e.config(fg=TEXT3)
        e.bind("<FocusIn>", on_focus_in)
        e.bind("<FocusOut>", on_focus_out)
    return e

#  NOTIFICATION TOAST
class Toast:
    def __init__(self, root):
        self.root = root
        self._win = None

    def show(self, msg, duration=2800):
        if self._win:
            try: self._win.destroy()
            except: pass
        w = tk.Toplevel(self.root)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.configure(bg=SURFACE2)
        self._win = w
        lbl = tk.Label(w, text=msg, bg=SURFACE2, fg=TEXT,
                       font=FONT_BODY, padx=18, pady=10,
                       highlightbackground=BORDER, highlightthickness=1)
        lbl.pack()
        self.root.update_idletasks()
        rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
        rw = self.root.winfo_width()
        w.update_idletasks()
        tw = w.winfo_width()
        x = rx + rw - tw - 24
        y = ry + 24
        w.geometry(f"+{x}+{y}")
        self.root.after(duration, self._close)

    def _close(self):
        if self._win:
            try: self._win.destroy()
            except: pass
            self._win = None

#  SIDEBAR BUTTON
class SidebarBtn(tk.Label):
    def __init__(self, parent, emoji, tip, cmd, **kwargs):
        super().__init__(parent, text=emoji, bg=SURFACE, fg=TEXT3,
                         font=("Segoe UI", 18), cursor="hand2",
                         width=3, pady=10, **kwargs)
        self._cmd = cmd
        self._active = False
        self.bind("<Button-1>", lambda e: cmd())
        self.bind("<Enter>", self._hover)
        self.bind("<Leave>", self._leave)

    def set_active(self, v):
        self._active = v
        self.config(bg=SURFACE2 if v else SURFACE,
                    fg=ACCENT if v else TEXT3)

    def _hover(self, e):
        if not self._active:
            self.config(bg=SURFACE2, fg=TEXT)

    def _leave(self, e):
        if not self._active:
            self.config(bg=SURFACE, fg=TEXT3)

#  MAIN APPLICATION
class StudyFlow:
    def __init__(self):
        self.db = load_db()
        self.root = tk.Tk()
        self.root.title("StudyFlow — Study Productivity Suite")
        self.root.geometry("1100x720")
        self.root.minsize(900, 620)
        self.root.configure(bg=BG)
        self.toast = Toast(self.root)
        self._build_ui()
        self.show_page("dashboard")
        self.root.mainloop()

    # BUILD SHELL
    def _build_ui(self):
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)

        # Sidebar
        self.sidebar = tk.Frame(shell, bg=SURFACE, width=68,
                                highlightbackground=BORDER, highlightthickness=1)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo
        tk.Label(self.sidebar, text="📚", bg=SURFACE, fg=ACCENT,
                 font=("Segoe UI", 22)).pack(pady=(18, 14))

        pages = [
            ("🏠", "Dashboard",   "dashboard"),
            ("⏱️", "Timer",        "timer"),
            ("📊", "Stats",        "stats"),
            ("🧠", "Quiz",         "quiz"),
            ("🧾", "Flashcards",   "flashcards"),
            ("🎯", "Grades",       "grades"),
        ]
        self._nav_btns = {}
        for emoji, tip, key in pages:
            btn = SidebarBtn(self.sidebar, emoji, tip,
                             lambda k=key: self.show_page(k))
            btn.pack(fill="x")
            self._nav_btns[key] = btn

        tk.Frame(self.sidebar, bg=SURFACE).pack(fill="y", expand=True)

        settings_btn = SidebarBtn(self.sidebar, "⚙️", "Settings",
                                  lambda: self.show_page("settings"))
        settings_btn.pack(fill="x", pady=(0, 10))
        self._nav_btns["settings"] = settings_btn

        # Content area with scrollable canvas per page
        self.content = tk.Frame(shell, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)

        # Build all pages (hidden initially)
        self.pages = {}
        self._build_dashboard()
        self._build_timer()
        self._build_stats()
        self._build_quiz()
        self._build_flashcards()
        self._build_grades()
        self._build_settings()

    def show_page(self, key):
        for k, f in self.pages.items():
            f.place_forget()
        for k, btn in self._nav_btns.items():
            btn.set_active(False)
        self.pages[key].place(relx=0, rely=0, relwidth=1, relheight=1)
        if key in self._nav_btns:
            self._nav_btns[key].set_active(True)
        # Refresh data
        if key == "dashboard":  self._refresh_dashboard()
        if key == "stats":      self._refresh_stats()
        if key == "quiz":       self._refresh_quiz_list()
        if key == "flashcards": self._refresh_flashcard()
        if key == "grades":     self._refresh_grades()
        if key == "settings":   self._refresh_settings()

    def _scrollable_page(self, name):
        outer = tk.Frame(self.content, bg=BG)
        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0, bd=0)
        vsb = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg=BG)
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        def _on_resize(e):
            canvas.itemconfig(win_id, width=e.width)
        inner.bind("<Configure>", _on_configure)
        canvas.bind("<Configure>", _on_resize)

        def _on_mousewheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self.pages[name] = outer
        return inner

    def _page_header(self, parent, title, subtitle=""):
        hdr = tk.Frame(parent, bg=BG)
        hdr.pack(fill="x", padx=32, pady=(28, 4))
        tk.Label(hdr, text=title, bg=BG, fg=TEXT,
                 font=FONT_TITLE).pack(anchor="w")
        if subtitle:
            tk.Label(hdr, text=subtitle, bg=BG, fg=TEXT2,
                     font=FONT_BODY).pack(anchor="w")
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", padx=32, pady=(8, 16))

    #  DASHBOARD
    def _build_dashboard(self):
        page = self._scrollable_page("dashboard")

        h = datetime.datetime.now().hour
        greet = "morning" if h < 12 else "afternoon" if h < 17 else "evening"
        date_str = datetime.date.today().strftime("%A, %B %d")

        self._page_header(page, f"Good {greet} 👋", f"{date_str} — Let's make it count!")

        pad = tk.Frame(page, bg=BG)
        pad.pack(fill="both", expand=True, padx=32)

        # Quick stats row
        stats_row = tk.Frame(pad, bg=BG)
        stats_row.pack(fill="x", pady=(0, 18))

        self._dash_today = tk.StringVar(value="0m")
        self._dash_streak = tk.StringVar(value="0 🔥")
        self._dash_cards = tk.StringVar(value="0")
        self._dash_avg = tk.StringVar(value="—")

        for var, label in [
            (self._dash_today,  "Today"),
            (self._dash_streak, "Streak"),
            (self._dash_cards,  "Flashcards"),
            (self._dash_avg,    "Avg Grade"),
        ]:
            pill = card_frame(stats_row)
            pill.pack(side="left", fill="both", expand=True, padx=(0, 10))
            tk.Label(pill, textvariable=var, bg=SURFACE, fg=ACCENT,
                     font=("Consolas", 18, "bold")).pack(pady=(12, 2))
            tk.Label(pill, text=label, bg=SURFACE, fg=TEXT3,
                     font=FONT_SMALL).pack(pady=(0, 10))

        # Feature grid
        features = [
            ("⏱️", "Study Timer",    "Pomodoro & custom sessions",     "timer",      ACCENT),
            ("📊", "Study Stats",    "Trends, streaks & productivity", "stats",      ACCENT2),
            ("🧠", "Quiz Mode",      "Test yourself with custom Q&A",  "quiz",       "#f472b6"),
            ("🧾", "Flashcards",     "Flip cards to reinforce memory", "flashcards", GREEN),
            ("🎯", "Grade Tracker",  "Track subjects & spot weak areas","grades",    YELLOW),
            ("⚙️", "Settings",       "Customize your experience",      "settings",   TEXT2),
        ]

        grid = tk.Frame(pad, bg=BG)
        grid.pack(fill="x")

        for i, (em, title, desc, key, color) in enumerate(features):
            col = i % 3
            row = i // 3
            cell = card_frame(grid)
            cell.grid(row=row, column=col, padx=(0, 12), pady=(0, 12),
                      sticky="nsew")
            grid.columnconfigure(col, weight=1)

            # Accent bar
            tk.Frame(cell, bg=color, height=2).pack(fill="x")

            inner = tk.Frame(cell, bg=SURFACE)
            inner.pack(fill="both", expand=True, padx=16, pady=14)

            icon_bg = tk.Frame(inner, bg=SURFACE2, width=44, height=44)
            icon_bg.pack(anchor="w")
            icon_bg.pack_propagate(False)
            tk.Label(icon_bg, text=em, bg=SURFACE2, fg=color,
                     font=("Segoe UI", 18)).place(relx=0.5, rely=0.5, anchor="center")

            tk.Label(inner, text=title, bg=SURFACE, fg=TEXT,
                     font=FONT_H3).pack(anchor="w", pady=(10, 2))
            tk.Label(inner, text=desc, bg=SURFACE, fg=TEXT2,
                     font=FONT_SMALL, wraplength=200, justify="left").pack(anchor="w")

            # Make clickable
            def make_click(k):
                def click(e=None): self.show_page(k)
                return click
            for w in [cell, inner, icon_bg]:
                w.bind("<Button-1>", make_click(key))
                w.bind("<Enter>", lambda e, c=cell: c.configure(bg=SURFACE2))
                w.bind("<Leave>", lambda e, c=cell: c.configure(bg=SURFACE))

    def _refresh_dashboard(self):
        today = today_key()
        self._dash_today.set(fmt_min(self.db["studyLog"].get(today, 0)))
        self._dash_streak.set(f"{self.db.get('streak', 0)} 🔥")
        self._dash_cards.set(str(len(self.db["flashcards"])))
        grades = self.db["grades"]
        if grades:
            avg = round(sum(g["score"] for g in grades) / len(grades))
            self._dash_avg.set(f"{avg}%")
        else:
            self._dash_avg.set("—")

    #  TIMER
    def _build_timer(self):
        page = self._scrollable_page("timer")
        self._page_header(page, "⏱️ Study Timer", "Focus deeply. Rest intentionally.")

        pad = tk.Frame(page, bg=BG)
        pad.pack(padx=32, fill="x")

        # Mode tabs
        tabs = tk.Frame(pad, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        tabs.pack(pady=(0, 20))

        self._timer_mode = "pomodoro"
        self._tab_pomo = tk.Label(tabs, text="🍅 Pomodoro", bg=ACCENT, fg="#0f172a",
                                  font=FONT_H3, padx=20, pady=8, cursor="hand2")
        self._tab_pomo.pack(side="left")
        self._tab_custom = tk.Label(tabs, text="🎛️ Custom", bg=SURFACE, fg=TEXT2,
                                    font=FONT_H3, padx=20, pady=8, cursor="hand2")
        self._tab_custom.pack(side="left")
        self._tab_pomo.bind("<Button-1>", lambda e: self._set_timer_mode("pomodoro"))
        self._tab_custom.bind("<Button-1>", lambda e: self._set_timer_mode("custom"))

        # Custom inputs (hidden initially)
        self._custom_frame = card_frame(pad)
        cinner = tk.Frame(self._custom_frame, bg=SURFACE)
        cinner.pack(fill="x", padx=16, pady=12)
        tk.Label(cinner, text="Study (minutes):", bg=SURFACE, fg=TEXT2,
                 font=FONT_SMALL).grid(row=0, column=0, sticky="w")
        self._custom_study = tk.Spinbox(cinner, from_=1, to=120, width=6,
                                        bg=SURFACE2, fg=TEXT, font=FONT_BODY,
                                        insertbackground=TEXT, relief="flat",
                                        buttonbackground=SURFACE3)
        self._custom_study.delete(0, "end")
        self._custom_study.insert(0, "30")
        self._custom_study.grid(row=0, column=1, padx=(8, 24))
        tk.Label(cinner, text="Break (max 10 min):", bg=SURFACE, fg=TEXT2,
                 font=FONT_SMALL).grid(row=0, column=2, sticky="w")
        self._custom_break = tk.Spinbox(cinner, from_=1, to=10, width=6,
                                        bg=SURFACE2, fg=TEXT, font=FONT_BODY,
                                        insertbackground=TEXT, relief="flat",
                                        buttonbackground=SURFACE3)
        self._custom_break.delete(0, "end")
        self._custom_break.insert(0, "5")
        self._custom_break.grid(row=0, column=3, padx=(8, 0))

        # Ring canvas
        ring_frame = tk.Frame(pad, bg=BG)
        ring_frame.pack(pady=10)
        self._ring_canvas = tk.Canvas(ring_frame, width=260, height=260,
                                      bg=BG, highlightthickness=0)
        self._ring_canvas.pack()
        cx, cy, r = 130, 130, 110
        self._ring_canvas.create_oval(cx-r, cy-r, cx+r, cy+r,
                                      outline=SURFACE2, width=10)
        self._ring_arc = self._ring_canvas.create_arc(
            cx-r, cy-r, cx+r, cy+r,
            start=90, extent=0,
            style="arc", outline=ACCENT, width=10
        )
        self._timer_lbl = self._ring_canvas.create_text(
            130, 118, text="25:00", fill=TEXT,
            font=FONT_MONO
        )
        self._phase_lbl = self._ring_canvas.create_text(
            130, 155, text="STUDY SESSION", fill=TEXT3,
            font=("Segoe UI", 9, "bold")
        )

        # Motivation
        self._motivate_var = tk.StringVar(value="Ready to focus? Hit start! ✨")
        tk.Label(pad, textvariable=self._motivate_var, bg=BG, fg=TEXT2,
                 font=("Segoe UI", 11, "italic")).pack(pady=(4, 16))

        # Controls
        ctrl = tk.Frame(pad, bg=BG)
        ctrl.pack(pady=4)

        reset_btn = styled_btn(ctrl, "↺  Reset", self._reset_timer,
                               color=SURFACE2, fg=TEXT)
        reset_btn.pack(side="left", padx=6)

        self._start_btn = styled_btn(ctrl, "▶  Start", self._toggle_timer,
                                     color=ACCENT, fg="#0f172a",
                                     font=("Segoe UI", 12, "bold"),
                                     padx=28, pady=10)
        self._start_btn.pack(side="left", padx=6)

        skip_btn = styled_btn(ctrl, "Skip  ›", self._skip_phase,
                              color=SURFACE2, fg=TEXT)
        skip_btn.pack(side="left", padx=6)

        # Session stats card
        scard = card_frame(pad)
        scard.pack(fill="x", pady=20)
        sinner = tk.Frame(scard, bg=SURFACE)
        sinner.pack(fill="x", padx=20, pady=14)
        tk.Label(sinner, text="SESSION STATS", bg=SURFACE, fg=TEXT3,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 8))
        row = tk.Frame(sinner, bg=SURFACE)
        row.pack()
        self._session_count_var = tk.StringVar(value="0")
        self._session_min_var = tk.StringVar(value="0")
        for var, lbl in [(self._session_count_var, "SESSIONS"),
                         (self._session_min_var, "MINUTES")]:
            col = tk.Frame(row, bg=SURFACE)
            col.pack(side="left", padx=30)
            tk.Label(col, textvariable=var, bg=SURFACE, fg=ACCENT,
                     font=("Consolas", 22, "bold")).pack()
            tk.Label(col, text=lbl, bg=SURFACE, fg=TEXT3,
                     font=FONT_SMALL).pack()

        # Timer state
        self._timer_running = False
        self._on_break = False
        self._timer_total = 25 * 60
        self._timer_remaining = self._timer_total
        self._session_count = 0
        self._session_minutes = 0
        self._timer_job = None
        self._reset_timer()

    def _set_timer_mode(self, mode):
        self._timer_mode = mode
        if mode == "pomodoro":
            self._tab_pomo.config(bg=ACCENT, fg="#0f172a")
            self._tab_custom.config(bg=SURFACE, fg=TEXT2)
            self._custom_frame.pack_forget()
        else:
            self._tab_pomo.config(bg=SURFACE, fg=TEXT2)
            self._tab_custom.config(bg=ACCENT, fg="#0f172a")
            self._custom_frame.pack(fill="x", pady=(0, 16))
        self._reset_timer()

    def _get_study_break(self):
        if self._timer_mode == "pomodoro":
            return 25, 5
        s = int(self._custom_study.get() or 25)
        b = min(10, int(self._custom_break.get() or 5))
        return s, b

    def _reset_timer(self):
        if self._timer_job:
            self.root.after_cancel(self._timer_job)
            self._timer_job = None
        self._timer_running = False
        self._on_break = False
        s, _ = self._get_study_break()
        self._timer_total = s * 60
        self._timer_remaining = self._timer_total
        self._update_timer_display()
        self._set_ring(1.0, ACCENT)
        self._ring_canvas.itemconfig(self._phase_lbl, text="STUDY SESSION", fill=TEXT3)
        if hasattr(self, "_start_btn"):
            self._start_btn.config(text="▶  Start")
        if hasattr(self, "_motivate_var"):
            self._motivate_var.set("Ready to focus? Hit start! ✨")

    def _toggle_timer(self):
        if self._timer_running:
            self._timer_running = False
            if self._timer_job:
                self.root.after_cancel(self._timer_job)
            self._start_btn.config(text="▶  Resume")
            self._motivate_var.set("Paused. Come back soon! 👋")
        else:
            self._timer_running = True
            self._start_btn.config(text="⏸  Pause")
            if self.db["settings"].get("quotes", True):
                self._motivate_var.set(random.choice(MOTIVATIONS))
            self._tick()

    def _tick(self):
        if not self._timer_running:
            return
        self._timer_remaining -= 1
        if self._timer_remaining <= 0:
            self._phase_complete()
        else:
            self._update_timer_display()
            self._set_ring(self._timer_remaining / self._timer_total,
                           GREEN if self._on_break else ACCENT)
            self._timer_job = self.root.after(1000, self._tick)

    def _phase_complete(self):
        self._timer_running = False
        self._play_beep()
        s, b = self._get_study_break()
        if not self._on_break:
            self._session_count += 1
            self._session_minutes += s
            self._session_count_var.set(str(self._session_count))
            self._session_min_var.set(str(self._session_minutes))
            self._log_study_time(s)
            self.toast.show("🎉 Study session complete! Time for a break.")
            self._on_break = True
            self._timer_total = b * 60
            self._timer_remaining = self._timer_total
            self._ring_canvas.itemconfig(self._phase_lbl,
                                         text="BREAK TIME", fill=GREEN)
            self._motivate_var.set("Great work! Rest up 😌")
            self._start_btn.config(text="▶  Start Break")
            self._update_timer_display()
            self._set_ring(1.0, GREEN)
            if self.db["settings"].get("autobreak", False):
                self._timer_running = True
                self._timer_job = self.root.after(1000, self._tick)
        else:
            self.toast.show("💪 Break over! Ready for another session?")
            self._reset_timer()
            self._motivate_var.set("Break over. Another round? 🔥")

    def _skip_phase(self):
        if self._timer_running or self._timer_remaining < self._timer_total:
            self._timer_running = False
            if self._timer_job:
                self.root.after_cancel(self._timer_job)
            self._phase_complete()

    def _update_timer_display(self):
        m = self._timer_remaining // 60
        s = self._timer_remaining % 60
        self._ring_canvas.itemconfig(self._timer_lbl,
                                     text=f"{m:02d}:{s:02d}")

    def _set_ring(self, fraction, color=ACCENT):
        extent = -360 * fraction
        self._ring_canvas.itemconfig(self._ring_arc,
                                     extent=extent, outline=color)

    def _log_study_time(self, minutes):
        key = today_key()
        self.db["studyLog"][key] = self.db["studyLog"].get(key, 0) + minutes
        ykey = yesterday_key()
        last = self.db.get("lastStudyDate")
        if last == ykey or last == key:
            if last != key:
                self.db["streak"] = self.db.get("streak", 0) + 1
        else:
            self.db["streak"] = 1
        self.db["lastStudyDate"] = key
        save_db(self.db)

    def _play_beep(self):
        if not self.db["settings"].get("sound", True):
            return
        try:
            import winsound
            winsound.Beep(880, 600)
        except Exception:
            try:
                self.root.bell()
            except Exception:
                pass

    #  STATS
    def _build_stats(self):
        page = self._scrollable_page("stats")
        self._page_header(page, "📊 Study Stats", "Your productivity at a glance.")

        pad = tk.Frame(page, bg=BG)
        pad.pack(fill="both", expand=True, padx=32)

        # 4 stat cards
        stat_row = tk.Frame(pad, bg=BG)
        stat_row.pack(fill="x", pady=(0, 16))

        self._stat_vars = {}
        for key, label, color, emoji in [
            ("today",  "Today",      ACCENT,  "📅"),
            ("week",   "This Week",  ACCENT2, "🗓️"),
            ("month",  "This Month", GREEN,   "📆"),
            ("total",  "All Time",   YELLOW,  "⏳"),
        ]:
            c = card_frame(stat_row)
            c.pack(side="left", fill="both", expand=True, padx=(0, 10))
            inner = tk.Frame(c, bg=SURFACE)
            inner.pack(fill="x", padx=14, pady=14)
            tk.Label(inner, text=emoji, bg=SURFACE, fg=color,
                     font=("Segoe UI", 18)).pack(anchor="w")
            var = tk.StringVar(value="0m")
            self._stat_vars[key] = var
            tk.Label(inner, textvariable=var, bg=SURFACE, fg=color,
                     font=("Consolas", 16, "bold")).pack(anchor="w", pady=(6, 2))
            tk.Label(inner, text=label, bg=SURFACE, fg=TEXT2,
                     font=FONT_SMALL).pack(anchor="w")

        # Bar chart
        chart_card = card_frame(pad)
        chart_card.pack(fill="x", pady=(0, 16))
        chart_inner = tk.Frame(chart_card, bg=SURFACE)
        chart_inner.pack(fill="both", padx=20, pady=16)
        tk.Label(chart_inner, text="LAST 7 DAYS (minutes)",
                 bg=SURFACE, fg=TEXT3, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self._chart_canvas = tk.Canvas(chart_inner, bg=SURFACE,
                                       highlightthickness=0, height=140)
        self._chart_canvas.pack(fill="x", pady=(10, 0))

        # Insight
        insight_card = card_frame(pad)
        insight_card.pack(fill="x", pady=(0, 20))
        insight_inner = tk.Frame(insight_card, bg=SURFACE)
        insight_inner.pack(fill="x", padx=20, pady=16)
        tk.Label(insight_inner, text="INSIGHTS", bg=SURFACE, fg=TEXT3,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 8))
        self._insight_var = tk.StringVar(value="Start studying to unlock insights! 🚀")
        tk.Label(insight_inner, textvariable=self._insight_var,
                 bg=SURFACE, fg=TEXT2, font=FONT_BODY,
                 wraplength=700, justify="left").pack(anchor="w")

    def _refresh_stats(self):
        log = self.db["studyLog"]
        today = today_key()
        yesterday = yesterday_key()

        today_min = log.get(today, 0)
        week_min = sum(
            log.get((datetime.date.today() - datetime.timedelta(days=i)).isoformat(), 0)
            for i in range(7)
        )
        this_month = today[:7]
        month_min = sum(v for k, v in log.items() if k.startswith(this_month))
        total_min = sum(log.values())

        self._stat_vars["today"].set(fmt_min(today_min))
        self._stat_vars["week"].set(fmt_min(week_min))
        self._stat_vars["month"].set(fmt_min(month_min))
        self._stat_vars["total"].set(fmt_min(total_min))

        # Bar chart
        days = []
        for i in range(6, -1, -1):
            d = datetime.date.today() - datetime.timedelta(days=i)
            label = d.strftime("%a")
            mins = log.get(d.isoformat(), 0)
            days.append((label, mins, i == 0))

        c = self._chart_canvas
        c.delete("all")
        c.update_idletasks()
        W = c.winfo_width() or 700
        H = 120
        max_min = max(d[1] for d in days) or 1
        n = len(days)
        bar_w = min(60, (W - 40) // n - 8)
        spacing = (W - bar_w * n) // (n + 1)

        for i, (lbl, mins, is_today) in enumerate(days):
            x = spacing + i * (bar_w + spacing)
            bh = max(4, int((mins / max_min) * H))
            color = ACCENT2 if is_today else ACCENT
            y0, y1 = H - bh + 10, H + 10
            c.create_rectangle(x, y0, x + bar_w, y1,
                                fill=color, outline="", width=0)
            c.create_text(x + bar_w // 2, H + 20,
                          text=lbl, fill=TEXT3,
                          font=("Segoe UI", 8))
            if mins:
                c.create_text(x + bar_w // 2, y0 - 10,
                              text=str(mins), fill=TEXT2,
                              font=("Segoe UI", 8))

        # Insight
        ymin = log.get(yesterday, 0)
        if total_min == 0:
            insight = "Start your first session to see insights! 🚀"
        elif today_min > ymin and ymin > 0:
            insight = f"You studied more than yesterday! 🔥 Keep this momentum going."
        elif today_min == 0:
            insight = "You haven't studied yet today. Start a session! ⚡"
        elif week_min > 120:
            insight = f"Great week! You've logged {fmt_min(week_min)} this week. 💪"
        else:
            insight = f"{fmt_min(total_min)} studied all time. Every minute compounds. 📈"
        self._insight_var.set(insight)

    #  QUIZ
    def _build_quiz(self):
        page = self._scrollable_page("quiz")
        self._page_header(page, "🧠 Quiz Mode", "Test yourself. Build mastery.")

        pad = tk.Frame(page, bg=BG)
        pad.pack(fill="both", expand=True, padx=32)

        # Two columns
        left = tk.Frame(pad, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        right = tk.Frame(pad, bg=BG)
        right.pack(side="left", fill="both", expand=True)

        # Add question
        add_card = card_frame(left)
        add_card.pack(fill="x", pady=(0, 12))
        ai = tk.Frame(add_card, bg=SURFACE)
        ai.pack(fill="x", padx=16, pady=14)
        section_label(ai, "ADD QUESTION")
        self._quiz_q_entry = entry_field(ai, "Question", placeholder="Enter your question...")
        self._quiz_a_entry = entry_field(ai, "Answer", placeholder="Enter the answer...")
        btn = styled_btn(ai, "+ Add Question", self._add_quiz,
                         color=ACCENT, fg="#0f172a")
        btn.pack(fill="x")

        # Question bank
        bank_card = card_frame(left)
        bank_card.pack(fill="x")
        bi = tk.Frame(bank_card, bg=SURFACE)
        bi.pack(fill="x", padx=16, pady=14)
        self._quiz_count_var = tk.StringVar(value="Question Bank (0)")
        tk.Label(bi, textvariable=self._quiz_count_var, bg=SURFACE, fg=TEXT3,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 8))
        self._quiz_listbox = tk.Listbox(bi, bg=SURFACE2, fg=TEXT,
                                        font=FONT_BODY, relief="flat",
                                        selectbackground=ACCENT,
                                        selectforeground="#0f172a",
                                        highlightthickness=0,
                                        activestyle="none",
                                        height=8)
        self._quiz_listbox.pack(fill="x")
        styled_btn(bi, "🗑 Delete Selected",
                   self._delete_quiz, color=SURFACE3, fg=RED).pack(fill="x", pady=(8, 0))

        # Practice
        play_card = card_frame(right)
        play_card.pack(fill="both", expand=True)
        pi = tk.Frame(play_card, bg=SURFACE)
        pi.pack(fill="both", expand=True, padx=16, pady=14)
        section_label(pi, "PRACTICE MODE")

        score_row = tk.Frame(pi, bg=SURFACE)
        score_row.pack(fill="x", pady=(0, 6))
        self._quiz_score_var = tk.StringVar(value="Score: 0 / 0")
        tk.Label(score_row, textvariable=self._quiz_score_var,
                 bg=SURFACE, fg=TEXT2, font=FONT_SMALL).pack(side="left")
        self._quiz_pct_var = tk.StringVar(value="—")
        tk.Label(score_row, textvariable=self._quiz_pct_var,
                 bg=SURFACE, fg=ACCENT, font=FONT_SMALL).pack(side="right")

        # Score bar
        self._score_bar_canvas = tk.Canvas(pi, bg=SURFACE2, height=6,
                                           highlightthickness=0)
        self._score_bar_canvas.pack(fill="x", pady=(0, 10))

        # Question
        q_frame = tk.Frame(pi, bg=SURFACE2,
                           highlightbackground=BORDER, highlightthickness=1)
        q_frame.pack(fill="x", pady=(0, 10))
        self._quiz_question_var = tk.StringVar(value="Start a quiz to see questions here...")
        tk.Label(q_frame, textvariable=self._quiz_question_var,
                 bg=SURFACE2, fg=TEXT, font=FONT_BODY,
                 wraplength=340, justify="left",
                 padx=16, pady=16).pack()

        self._quiz_ans_entry = entry_field(pi, "Your Answer",
                                          placeholder="Type your answer...")
        self._quiz_ans_entry.bind("<Return>", lambda e: self._check_answer())

        self._quiz_fb_var = tk.StringVar(value="")
        self._quiz_fb_lbl = tk.Label(pi, textvariable=self._quiz_fb_var,
                                     bg=SURFACE, fg=GREEN, font=FONT_H3,
                                     wraplength=340)
        self._quiz_fb_lbl.pack(fill="x", pady=(0, 8))

        check_btn = styled_btn(pi, "✓ Check Answer", self._check_answer,
                               color=ACCENT, fg="#0f172a")
        check_btn.pack(fill="x", pady=(0, 6))
        next_btn = styled_btn(pi, "Next ›", self._next_question,
                              color=SURFACE2, fg=TEXT)
        next_btn.pack(fill="x", pady=(0, 6))
        shuffle_btn = styled_btn(pi, "🔀 Shuffle & Restart", self._start_quiz,
                                 color=SURFACE3, fg=TEXT2)
        shuffle_btn.pack(fill="x")

        # Quiz state
        self._quiz_queue = []
        self._quiz_idx = 0
        self._quiz_correct = 0
        self._quiz_played = 0

    def _add_quiz(self):
        q = self._quiz_q_entry.get().strip()
        a = self._quiz_a_entry.get().strip()
        placeholders = ("Enter your question...", "Enter the answer...")
        if not q or q == placeholders[0]:
            self.toast.show("⚠️ Please enter a question."); return
        if not a or a == placeholders[1]:
            self.toast.show("⚠️ Please enter an answer."); return
        self.db["quizzes"].append({"id": int(time.time() * 1000), "q": q, "a": a})
        save_db(self.db)
        self._quiz_q_entry.delete(0, "end")
        self._quiz_a_entry.delete(0, "end")
        self._refresh_quiz_list()
        self.toast.show("✅ Question added!")

    def _refresh_quiz_list(self):
        self._quiz_listbox.delete(0, "end")
        for item in self.db["quizzes"]:
            self._quiz_listbox.insert("end", f"  {item['q'][:60]}")
        self._quiz_count_var.set(f"Question Bank ({len(self.db['quizzes'])})")

    def _delete_quiz(self):
        sel = self._quiz_listbox.curselection()
        if not sel: self.toast.show("⚠️ Select a question to delete."); return
        idx = sel[0]
        self.db["quizzes"].pop(idx)
        save_db(self.db)
        self._refresh_quiz_list()

    def _start_quiz(self):
        if not self.db["quizzes"]:
            self.toast.show("⚠️ Add some questions first!"); return
        self._quiz_queue = random.sample(self.db["quizzes"], len(self.db["quizzes"]))
        self._quiz_idx = 0
        self._quiz_correct = 0
        self._quiz_played = 0
        self._show_question()

    def _show_question(self):
        self._quiz_fb_var.set("")
        self._quiz_ans_entry.delete(0, "end")
        if self._quiz_idx >= len(self._quiz_queue):
            self._quiz_question_var.set(
                f"🎉 Quiz complete! Score: {self._quiz_correct}/{self._quiz_played}")
            return
        self._quiz_question_var.set(self._quiz_queue[self._quiz_idx]["q"])
        self._quiz_ans_entry.focus()

    def _check_answer(self):
        if not self._quiz_queue or self._quiz_idx >= len(self._quiz_queue):
            self._start_quiz(); return
        user = self._quiz_ans_entry.get().strip().lower()
        correct = self._quiz_queue[self._quiz_idx]["a"].strip().lower()
        self._quiz_played += 1
        if user == correct or (len(user) > 2 and correct.find(user) >= 0):
            self._quiz_correct += 1
            self._quiz_fb_var.set(f"✅ Correct! {self._quiz_queue[self._quiz_idx]['a']}")
            self._quiz_fb_lbl.config(fg=GREEN)
        else:
            self._quiz_fb_var.set(f"❌ Incorrect. Answer: {self._quiz_queue[self._quiz_idx]['a']}")
            self._quiz_fb_lbl.config(fg=RED)
        pct = int((self._quiz_correct / self._quiz_played) * 100)
        self._quiz_score_var.set(f"Score: {self._quiz_correct} / {self._quiz_played}")
        self._quiz_pct_var.set(f"{pct}%")
        # Update bar
        c = self._score_bar_canvas
        c.delete("all")
        c.update_idletasks()
        W = c.winfo_width() or 300
        fill_w = max(0, int(W * pct / 100))
        c.create_rectangle(0, 0, W, 6, fill=SURFACE3, outline="")
        c.create_rectangle(0, 0, fill_w, 6, fill=GREEN, outline="")

    def _next_question(self):
        self._quiz_idx += 1
        self._show_question()

    #  FLASHCARDS
    def _build_flashcards(self):
        page = self._scrollable_page("flashcards")
        self._page_header(page, "🧾 Flashcards", "Flip to reveal. Repeat to remember.")

        pad = tk.Frame(page, bg=BG)
        pad.pack(fill="both", expand=True, padx=32)

        self._fc_index = 0
        self._fc_flipped = False

        # Card display
        card_zone = tk.Frame(pad, bg=BG)
        card_zone.pack(pady=(0, 16))

        self._fc_canvas = tk.Canvas(card_zone, width=500, height=240,
                                    bg=BG, highlightthickness=0)
        self._fc_canvas.pack()
        self._fc_canvas.bind("<Button-1>", lambda e: self._flip_fc())

        self._fc_rect = self._fc_canvas.create_rectangle(
            10, 10, 490, 230,
            fill=SURFACE, outline=BORDER, width=1
        )
        self._fc_top_lbl = self._fc_canvas.create_text(
            250, 80, text="Front", fill=TEXT3,
            font=("Segoe UI", 9, "bold")
        )
        self._fc_main_lbl = self._fc_canvas.create_text(
            250, 135, text="No flashcards yet.\nAdd one below!",
            fill=TEXT, font=("Segoe UI", 14, "bold"),
            width=440, justify="center"
        )
        self._fc_hint = self._fc_canvas.create_text(
            250, 215, text="click to flip",
            fill=TEXT3, font=("Segoe UI", 8)
        )

        # Navigation
        nav = tk.Frame(pad, bg=BG)
        nav.pack(pady=(0, 16))
        styled_btn(nav, "‹ Prev", self._prev_fc,
                   color=SURFACE2, fg=TEXT).pack(side="left", padx=8)
        self._fc_counter = tk.Label(nav, text="0 / 0", bg=BG, fg=TEXT2,
                                    font=FONT_MONO_S, width=8)
        self._fc_counter.pack(side="left")
        styled_btn(nav, "Next ›", self._next_fc,
                   color=SURFACE2, fg=TEXT).pack(side="left", padx=8)

        # Add card form
        add_card = card_frame(pad)
        add_card.pack(fill="x", pady=(0, 24))
        ai = tk.Frame(add_card, bg=SURFACE)
        ai.pack(fill="x", padx=16, pady=14)
        section_label(ai, "ADD NEW FLASHCARD")

        cols = tk.Frame(ai, bg=SURFACE)
        cols.pack(fill="x")
        left = tk.Frame(cols, bg=SURFACE)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right = tk.Frame(cols, bg=SURFACE)
        right.pack(side="left", fill="both", expand=True)

        tk.Label(left, text="Front (Question)", bg=SURFACE, fg=TEXT2,
                 font=FONT_SMALL).pack(anchor="w")
        self._fc_front_entry = tk.Entry(left, bg=SURFACE2, fg=TEXT,
                                        insertbackground=TEXT, font=FONT_BODY,
                                        relief="flat", highlightbackground=BORDER,
                                        highlightthickness=1)
        self._fc_front_entry.pack(fill="x", ipady=6, pady=(2, 0))

        tk.Label(right, text="Back (Answer)", bg=SURFACE, fg=TEXT2,
                 font=FONT_SMALL).pack(anchor="w")
        self._fc_back_entry = tk.Entry(right, bg=SURFACE2, fg=TEXT,
                                       insertbackground=TEXT, font=FONT_BODY,
                                       relief="flat", highlightbackground=BORDER,
                                       highlightthickness=1)
        self._fc_back_entry.pack(fill="x", ipady=6, pady=(2, 0))

        btn_row = tk.Frame(ai, bg=SURFACE)
        btn_row.pack(fill="x", pady=(10, 0))
        styled_btn(btn_row, "+ Add Card", self._add_fc,
                   color=ACCENT, fg="#0f172a").pack(side="left")
        self._fc_total_var = tk.StringVar(value="Total: 0 cards")
        tk.Label(btn_row, textvariable=self._fc_total_var, bg=SURFACE,
                 fg=TEXT3, font=FONT_SMALL).pack(side="left", padx=12)
        styled_btn(btn_row, "🗑 Delete Current", self._delete_fc,
                   color=SURFACE3, fg=RED).pack(side="right")

    def _add_fc(self):
        front = self._fc_front_entry.get().strip()
        back = self._fc_back_entry.get().strip()
        if not front or not back:
            self.toast.show("⚠️ Fill in both sides of the card."); return
        self.db["flashcards"].append({"id": int(time.time() * 1000),
                                      "front": front, "back": back})
        save_db(self.db)
        self._fc_front_entry.delete(0, "end")
        self._fc_back_entry.delete(0, "end")
        self._fc_index = len(self.db["flashcards"]) - 1
        self._fc_flipped = False
        self._refresh_flashcard()
        self.toast.show("✅ Flashcard added!")

    def _refresh_flashcard(self):
        total = len(self.db["flashcards"])
        self._fc_total_var.set(f"Total: {total} cards")
        self._fc_flipped = False
        if not total:
            self._fc_counter.config(text="0 / 0")
            self._fc_canvas.itemconfig(self._fc_rect, fill=SURFACE, outline=BORDER)
            self._fc_canvas.itemconfig(self._fc_top_lbl, text="Front", fill=TEXT3)
            self._fc_canvas.itemconfig(self._fc_main_lbl,
                                       text="No flashcards yet.\nAdd one below!",
                                       fill=TEXT)
            return
        if self._fc_index >= total:
            self._fc_index = total - 1
        card = self.db["flashcards"][self._fc_index]
        self._fc_counter.config(text=f"{self._fc_index + 1} / {total}")
        self._fc_canvas.itemconfig(self._fc_rect, fill=SURFACE, outline=BORDER)
        self._fc_canvas.itemconfig(self._fc_top_lbl, text="Front", fill=TEXT3)
        self._fc_canvas.itemconfig(self._fc_main_lbl, text=card["front"], fill=TEXT)

    def _flip_fc(self):
        if not self.db["flashcards"]: return
        self._fc_flipped = not self._fc_flipped
        card = self.db["flashcards"][self._fc_index]
        if self._fc_flipped:
            self._fc_canvas.itemconfig(self._fc_rect, fill=SURFACE2, outline=ACCENT)
            self._fc_canvas.itemconfig(self._fc_top_lbl, text="Answer ↓", fill=ACCENT)
            self._fc_canvas.itemconfig(self._fc_main_lbl, text=card["back"], fill=ACCENT)
        else:
            self._fc_canvas.itemconfig(self._fc_rect, fill=SURFACE, outline=BORDER)
            self._fc_canvas.itemconfig(self._fc_top_lbl, text="Front", fill=TEXT3)
            self._fc_canvas.itemconfig(self._fc_main_lbl, text=card["front"], fill=TEXT)

    def _prev_fc(self):
        if not self.db["flashcards"]: return
        self._fc_index = (self._fc_index - 1) % len(self.db["flashcards"])
        self._refresh_flashcard()

    def _next_fc(self):
        if not self.db["flashcards"]: return
        self._fc_index = (self._fc_index + 1) % len(self.db["flashcards"])
        self._refresh_flashcard()

    def _delete_fc(self):
        if not self.db["flashcards"]: return
        if not messagebox.askyesno("Delete", "Delete this flashcard?"): return
        self.db["flashcards"].pop(self._fc_index)
        if self._fc_index >= len(self.db["flashcards"]):
            self._fc_index = max(0, len(self.db["flashcards"]) - 1)
        save_db(self.db)
        self._refresh_flashcard()
        self.toast.show("🗑️ Flashcard deleted.")

    #  GRADES
    def _build_grades(self):
        page = self._scrollable_page("grades")
        self._page_header(page, "🎯 Grade Tracker", "Know your strengths. Tackle your weak spots.")

        pad = tk.Frame(page, bg=BG)
        pad.pack(fill="both", expand=True, padx=32)

        left = tk.Frame(pad, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        right = tk.Frame(pad, bg=BG)
        right.pack(side="left", fill="both", expand=True)

        # Add form
        add_card = card_frame(left)
        add_card.pack(fill="x", pady=(0, 12))
        ai = tk.Frame(add_card, bg=SURFACE)
        ai.pack(fill="x", padx=16, pady=14)
        section_label(ai, "ADD SUBJECT")
        self._grade_subject_entry = entry_field(ai, "Subject Name",
                                                placeholder="e.g. Mathematics")
        self._grade_score_spin = tk.Spinbox(ai, from_=0, to=100, width=8,
                                            bg=SURFACE2, fg=TEXT, font=FONT_BODY,
                                            insertbackground=TEXT, relief="flat",
                                            buttonbackground=SURFACE3)
        tk.Label(ai, text="Grade (0–100)", bg=SURFACE, fg=TEXT2,
                 font=FONT_SMALL).pack(anchor="w")
        self._grade_score_spin.pack(anchor="w", ipady=4, pady=(2, 10))
        styled_btn(ai, "+ Track Subject", self._add_grade,
                   color=ACCENT, fg="#0f172a").pack(fill="x")

        # Subject list card
        list_card = card_frame(left)
        list_card.pack(fill="x")
        li = tk.Frame(list_card, bg=SURFACE)
        li.pack(fill="x", padx=16, pady=14)
        section_label(li, "SUBJECTS")
        self._grade_list_frame = li

        # Right: overview
        ov_card = card_frame(right)
        ov_card.pack(fill="both", expand=True)
        oi = tk.Frame(ov_card, bg=SURFACE)
        oi.pack(fill="both", expand=True, padx=16, pady=14)
        section_label(oi, "PERFORMANCE OVERVIEW")
        self._grade_avg_var = tk.StringVar(value="—")
        self._grade_avg_lbl = tk.Label(oi, textvariable=self._grade_avg_var,
                                       bg=SURFACE, fg=TEXT3,
                                       font=("Consolas", 52, "bold"))
        self._grade_avg_lbl.pack(pady=(10, 0))
        tk.Label(oi, text="Class Average", bg=SURFACE, fg=TEXT3,
                 font=FONT_SMALL).pack(pady=(0, 14))
        self._grade_tips_frame = tk.Frame(oi, bg=SURFACE)
        self._grade_tips_frame.pack(fill="x")

    def _add_grade(self):
        subject = self._grade_subject_entry.get().strip()
        if not subject or subject == "e.g. Mathematics":
            self.toast.show("⚠️ Please enter a subject name."); return
        try:
            score = int(self._grade_score_spin.get())
            assert 0 <= score <= 100
        except Exception:
            self.toast.show("⚠️ Grade must be 0–100."); return
        existing = next((g for g in self.db["grades"]
                         if g["subject"].lower() == subject.lower()), None)
        if existing:
            existing["score"] = score
        else:
            self.db["grades"].append({"id": int(time.time() * 1000),
                                      "subject": subject, "score": score})
        save_db(self.db)
        self._grade_subject_entry.delete(0, "end")
        self._refresh_grades()
        self.toast.show("✅ Grade saved!")

    def _grade_info(self, score):
        if score >= 80: return GREEN, "Strong 💪"
        if score >= 60: return YELLOW, "Average ⚡"
        return RED, "Needs work ⚠️"

    def _refresh_grades(self):
        # Clear list frame (keep section label)
        for w in self._grade_list_frame.winfo_children():
            if isinstance(w, tk.Label) and w.cget("text") == "SUBJECTS":
                continue
            w.destroy()

        grades = self.db["grades"]
        if not grades:
            tk.Label(self._grade_list_frame, text="No subjects yet.",
                     bg=SURFACE, fg=TEXT3, font=FONT_BODY).pack(anchor="w")
            self._grade_avg_var.set("—")
            self._grade_avg_lbl.config(fg=TEXT3)
            for w in self._grade_tips_frame.winfo_children(): w.destroy()
            return

        sorted_grades = sorted(grades, key=lambda g: g["score"], reverse=True)
        for g in sorted_grades:
            color, badge = self._grade_info(g["score"])
            row = tk.Frame(self._grade_list_frame, bg=SURFACE2,
                           highlightbackground=BORDER, highlightthickness=1)
            row.pack(fill="x", pady=4)
            inner = tk.Frame(row, bg=SURFACE2)
            inner.pack(fill="x", padx=10, pady=8)

            top = tk.Frame(inner, bg=SURFACE2)
            top.pack(fill="x")
            tk.Label(top, text=g["subject"], bg=SURFACE2, fg=TEXT,
                     font=FONT_H3).pack(side="left")
            tk.Label(top, text=f"{g['score']}", bg=SURFACE2, fg=color,
                     font=("Consolas", 11, "bold")).pack(side="right")

            # Bar
            bar_bg = tk.Canvas(inner, bg=SURFACE3, height=5,
                               highlightthickness=0)
            bar_bg.pack(fill="x", pady=(4, 0))
            bar_bg.update_idletasks()
            W = bar_bg.winfo_width() or 200
            fill_w = max(2, int(W * g["score"] / 100))
            bar_bg.create_rectangle(0, 0, fill_w, 5, fill=color, outline="")

            tk.Label(inner, text=badge, bg=SURFACE2, fg=color,
                     font=FONT_SMALL).pack(anchor="e")

            # Delete
            def make_del(gid=g["id"]):
                def d():
                    self.db["grades"] = [x for x in self.db["grades"] if x["id"] != gid]
                    save_db(self.db)
                    self._refresh_grades()
                return d
            del_btn = tk.Label(inner, text="✕", bg=SURFACE2, fg=TEXT3,
                               cursor="hand2", font=FONT_BODY)
            del_btn.place(relx=1.0, rely=0, anchor="ne", x=-2)
            del_btn.bind("<Button-1>", lambda e, fn=make_del(): fn())

        # Avg
        avg = round(sum(g["score"] for g in grades) / len(grades))
        color, _ = self._grade_info(avg)
        self._grade_avg_var.set(str(avg))
        self._grade_avg_lbl.config(fg=color)

        # Tips
        for w in self._grade_tips_frame.winfo_children(): w.destroy()
        strong = [g["subject"] for g in sorted_grades if g["score"] >= 80]
        weak = [g["subject"] for g in sorted_grades if g["score"] < 60]
        if strong:
            tip = tk.Frame(self._grade_tips_frame, bg=SURFACE2,
                           highlightbackground=BORDER, highlightthickness=1)
            tip.pack(fill="x", pady=4)
            tk.Label(tip, text=f"💪 Strong: {', '.join(strong)}",
                     bg=SURFACE2, fg=GREEN, font=FONT_SMALL,
                     padx=10, pady=8, wraplength=280, justify="left").pack(anchor="w")
        if weak:
            tip2 = tk.Frame(self._grade_tips_frame, bg=SURFACE2,
                            highlightbackground=BORDER, highlightthickness=1)
            tip2.pack(fill="x", pady=4)
            tk.Label(tip2, text=f"⚠️ Needs work: {', '.join(weak)}\n→ Consider extra revision or seeking help.",
                     bg=SURFACE2, fg=YELLOW, font=FONT_SMALL,
                     padx=10, pady=8, wraplength=280, justify="left").pack(anchor="w")
        if not strong and not weak:
            tk.Label(self._grade_tips_frame, text="✨ All subjects look good! Keep it up.",
                     bg=SURFACE2, fg=TEXT2, font=FONT_SMALL,
                     padx=10, pady=8).pack(fill="x")

    #  SETTINGS
    def _build_settings(self):
        page = self._scrollable_page("settings")
        self._page_header(page, "⚙️ Settings", "Customize your StudyFlow experience.")

        pad = tk.Frame(page, bg=BG)
        pad.pack(fill="both", expand=True, padx=32)

        # Two-column layout
        left = card_frame(pad)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        right = card_frame(pad)
        right.pack(side="left", fill="both", expand=True)

        li = tk.Frame(left, bg=SURFACE)
        li.pack(fill="both", expand=True, padx=16, pady=14)
        section_label(li, "PREFERENCES")

        self._toggle_vars = {}
        prefs = [
            ("sound",     "Sound Notifications",   "Play sound when timer completes"),
            ("autobreak", "Auto-start Breaks",      "Automatically begin break timer"),
            ("quotes",    "Motivational Messages",  "Show quotes during study sessions"),
        ]
        for key, title, desc in prefs:
            row = tk.Frame(li, bg=SURFACE)
            row.pack(fill="x", pady=6)
            info = tk.Frame(row, bg=SURFACE)
            info.pack(side="left", fill="both", expand=True)
            tk.Label(info, text=title, bg=SURFACE, fg=TEXT,
                     font=FONT_H3).pack(anchor="w")
            tk.Label(info, text=desc, bg=SURFACE, fg=TEXT2,
                     font=FONT_SMALL).pack(anchor="w")
            var = tk.BooleanVar(value=self.db["settings"].get(key, True))
            self._toggle_vars[key] = var
            toggle = tk.Checkbutton(row, variable=var,
                                    command=lambda k=key, v=var: self._toggle_setting(k, v),
                                    bg=SURFACE, activebackground=SURFACE,
                                    selectcolor=SURFACE,
                                    fg=ACCENT, font=("Segoe UI", 14))
            toggle.pack(side="right")
            separator(li)

        ri = tk.Frame(right, bg=SURFACE)
        ri.pack(fill="both", expand=True, padx=16, pady=14)
        section_label(ri, "DATA MANAGEMENT")

        def _setting_row(parent, title, desc, btn_text, cmd, btn_color=SURFACE2, btn_fg=TEXT):
            row = tk.Frame(parent, bg=SURFACE)
            row.pack(fill="x", pady=6)
            info = tk.Frame(row, bg=SURFACE)
            info.pack(side="left", fill="both", expand=True)
            tk.Label(info, text=title, bg=SURFACE, fg=TEXT, font=FONT_H3).pack(anchor="w")
            tk.Label(info, text=desc, bg=SURFACE, fg=TEXT2, font=FONT_SMALL).pack(anchor="w")
            styled_btn(row, btn_text, cmd,
                       color=btn_color, fg=btn_fg).pack(side="right")
            separator(parent)

        _setting_row(ri, "Export Data", "Download all data as JSON",
                     "📤 Export", self._export_data)
        _setting_row(ri, "Reset Study Stats", "Clear timer and study data",
                     "Reset Stats", self._reset_stats,
                     btn_color=SURFACE3, btn_fg=RED)
        _setting_row(ri, "Reset All Data", "Wipe everything — grades, cards, quizzes",
                     "⚠️ Reset All", self._reset_all,
                     btn_color=SURFACE3, btn_fg=RED)

        # About
        about_card = card_frame(pad)
        # Force below
        about_card = tk.Frame(page, bg=SURFACE,
                              highlightbackground=BORDER, highlightthickness=1)
        about_card.pack(fill="x", padx=32, pady=(16, 32))
        tk.Label(about_card,
                 text="StudyFlow v1.0 — Your personal study productivity suite.\n"
                      f"Data saved to: {DATA_FILE}",
                 bg=SURFACE, fg=TEXT2, font=FONT_BODY,
                 padx=20, pady=14, justify="left").pack(anchor="w")

    def _refresh_settings(self):
        for key, var in self._toggle_vars.items():
            var.set(self.db["settings"].get(key, True))

    def _toggle_setting(self, key, var):
        self.db["settings"][key] = var.get()
        save_db(self.db)

    def _export_data(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            initialfile="studyflow_data.json"
        )
        if path:
            with open(path, "w") as f:
                json.dump(self.db, f, indent=2)
            self.toast.show("📤 Data exported successfully!")

    def _reset_stats(self):
        if messagebox.askyesno("Reset Stats", "Clear all study time data? Cannot be undone."):
            self.db["studyLog"] = {}
            self.db["streak"] = 0
            self.db["lastStudyDate"] = None
            save_db(self.db)
            self.toast.show("🗑️ Study stats reset.")

    def _reset_all(self):
        if messagebox.askyesno("Reset All", "Wipe ALL data? This cannot be undone."):
            self.db = default_db()
            save_db(self.db)
            self._refresh_dashboard()
            self.toast.show("🗑️ All data has been reset.")


#  ENTRY POINT
if __name__ == "__main__":
    StudyFlow()