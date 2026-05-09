
import tkinter as tk
from tkinter import font as tkfont
import math
import sys

# ── Optional sound (pygame) ──────────────────────────────────────────────────
try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=256)
    SOUND_AVAILABLE = True

    def _make_tone(freq: float, duration: float = 0.06, volume: float = 0.25):
        import numpy as np
        sr = 44100
        t = np.linspace(0, duration, int(sr * duration), endpoint=False)
        wave = (volume * 32767 * np.sin(2 * np.pi * freq * t)).astype("int16")
        # Add quick fade-out to avoid click
        fade = int(sr * 0.015)
        wave[-fade:] = (wave[-fade:] * np.linspace(1, 0, fade)).astype("int16")
        sound = pygame.sndarray.make_sound(wave)
        return sound

    try:
        import numpy as np
        SOUNDS = {
            "digit":  _make_tone(880,  0.055, 0.20),
            "op":     _make_tone(660,  0.065, 0.22),
            "equal":  _make_tone(1046, 0.12,  0.28),
            "clear":  _make_tone(440,  0.07,  0.18),
            "error":  _make_tone(220,  0.18,  0.25),
        }
        def play(kind: str):
            s = SOUNDS.get(kind, SOUNDS["digit"])
            s.stop()
            s.play()
    except ImportError:
        SOUNDS = {}
        def play(_): pass
except ImportError:
    SOUND_AVAILABLE = False
    def play(_): pass


# ── Palette ──────────────────────────────────────────────────────────────────
BG          = "#0d0d1a"
DISPLAY_BG  = "#111128"
DISPLAY_FG  = "#e8e8ff"
CURSOR_CLR  = "#7c6aff"

BTN_COLORS = {
    "digit":  {"bg": "#1a1a35", "fg": "#d4d4ff", "hover": "#2a2a55", "press": "#7c6aff", "shadow": "#0a0a20"},
    "op":     {"bg": "#1e1040", "fg": "#b39dff", "hover": "#2d1a60", "press": "#9c6fff", "shadow": "#0a0520"},
    "eq":     {"bg": "#4a00a8", "fg": "#ffffff", "hover": "#6200d6", "press": "#8c00ff", "shadow": "#1a0040"},
    "clear":  {"bg": "#3d0030", "fg": "#ff80c0", "hover": "#5c0048", "press": "#ff1493", "shadow": "#1a0015"},
    "func":   {"bg": "#001f3d", "fg": "#80d4ff", "hover": "#002d5c", "press": "#00aaff", "shadow": "#000d1a"},
}

ACCENT_COLORS = ["#7c6aff", "#ff6ab0", "#6ad4ff", "#a0ff8c", "#ffcc6a"]


# ── Main Application ─────────────────────────────────────────────────────────
class NeonCalculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("NEON PULSE")
        self.resizable(False, False)
        self.configure(bg=BG)

        # State
        self._expr       = ""
        self._display    = "0"
        self._just_eq    = False
        self._error      = False
        self._accent_idx = 0

        # Fonts
        self._load_fonts()

        # Build UI
        self._build_display()
        self._build_buttons()
        self._build_accent_bar()

        # Keyboard bindings
        self._bind_keys()

        # Pulse animation (display cursor)
        self._pulse_on = True
        self._pulse()

        # Center window
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        x = (self.winfo_screenwidth()  - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"+{x}+{y}")

    # ── Fonts ─────────────────────────────────────────────────────────────────
    def _load_fonts(self):
        self.font_display  = tkfont.Font(family="Courier", size=36, weight="bold")
        self.font_expr     = tkfont.Font(family="Courier", size=12)
        self.font_btn_lg   = tkfont.Font(family="Courier", size=20, weight="bold")
        self.font_btn_sm   = tkfont.Font(family="Courier", size=14, weight="bold")

    # ── Display ───────────────────────────────────────────────────────────────
    def _build_display(self):
        frame = tk.Frame(self, bg=DISPLAY_BG, padx=18, pady=12)
        frame.pack(fill="x", padx=12, pady=(14, 0))

        # Expression line
        self.expr_var = tk.StringVar(value="")
        self.expr_lbl = tk.Label(
            frame, textvariable=self.expr_var,
            font=self.font_expr, bg=DISPLAY_BG, fg="#6060a0",
            anchor="e", width=20
        )
        self.expr_lbl.pack(fill="x")

        # Main display
        self.disp_var = tk.StringVar(value="0")
        self.disp_lbl = tk.Label(
            frame, textvariable=self.disp_var,
            font=self.font_display, bg=DISPLAY_BG, fg=DISPLAY_FG,
            anchor="e", width=14
        )
        self.disp_lbl.pack(fill="x")

        # Thin accent line below display
        self.accent_line = tk.Frame(frame, height=2, bg=CURSOR_CLR)
        self.accent_line.pack(fill="x", pady=(4, 0))

    # ── Buttons ───────────────────────────────────────────────────────────────
    def _build_buttons(self):
        layout = [
            # (label, kind, colspan, key_hint)
            [("C",   "clear", 1), ("±",  "func",  1), ("%",  "func",  1), ("÷",  "op",  1)],
            [("7",   "digit", 1), ("8",  "digit", 1), ("9",  "digit", 1), ("×",  "op",  1)],
            [("4",   "digit", 1), ("5",  "digit", 1), ("6",  "digit", 1), ("−",  "op",  1)],
            [("1",   "digit", 1), ("2",  "digit", 1), ("3",  "digit", 1), ("+",  "op",  1)],
            [("0",   "digit", 2), (".",  "digit", 1), ("=",  "eq",    1)],
        ]

        frame = tk.Frame(self, bg=BG)
        frame.pack(padx=12, pady=12)

        self._buttons = {}
        for r, row in enumerate(layout):
            c = 0
            for (label, kind, span) in row:
                btn = self._make_button(frame, label, kind, span)
                btn.grid(row=r, column=c, columnspan=span,
                         padx=4, pady=4, sticky="nsew")
                frame.columnconfigure(c, weight=1)
                self._buttons[label] = btn
                c += span
            frame.rowconfigure(r, weight=1)

    def _make_button(self, parent, label, kind, span):
        pal = BTN_COLORS[kind]
        btn = tk.Label(
            parent, text=label,
            font=self.font_btn_lg if len(label) == 1 else self.font_btn_sm,
            bg=pal["bg"], fg=pal["fg"],
            width=4 * span, height=2,
            cursor="hand2",
            relief="flat", bd=0,
        )

        # Hover
        def on_enter(e, b=btn, p=pal):
            b.configure(bg=p["hover"])

        def on_leave(e, b=btn, p=pal):
            b.configure(bg=p["bg"])

        def on_press(e, b=btn, p=pal, lbl=label):
            b.configure(bg=p["press"])
            self._handle(lbl)
            self._ripple(b, p["press"])

        def on_release(e, b=btn, p=pal):
            b.configure(bg=p["hover"])

        btn.bind("<Enter>",          on_enter)
        btn.bind("<Leave>",          on_leave)
        btn.bind("<ButtonPress-1>",  on_press)
        btn.bind("<ButtonRelease-1>", on_release)

        return btn

    # ── Accent bar ────────────────────────────────────────────────────────────
    def _build_accent_bar(self):
        bar = tk.Frame(self, bg=BG, height=4)
        bar.pack(fill="x", padx=12, pady=(0, 6))
        self._accent_seg = []
        for i, clr in enumerate(ACCENT_COLORS):
            seg = tk.Frame(bar, bg=clr, height=4)
            seg.pack(side="left", expand=True, fill="both", padx=1)
            self._accent_seg.append(seg)
        self._cycle_accent()

    def _cycle_accent(self):
        i = self._accent_idx % len(ACCENT_COLORS)
        self.accent_line.configure(bg=ACCENT_COLORS[i])
        self._accent_idx += 1
        self.after(800, self._cycle_accent)

    # ── Ripple animation ──────────────────────────────────────────────────────
    def _ripple(self, widget, color):
        orig = BTN_COLORS
        # Flash → restore
        def restore():
            kind = self._btn_kind(widget.cget("text"))
            widget.configure(bg=BTN_COLORS[kind]["bg"])
        self.after(120, restore)

    def _btn_kind(self, label):
        if label in "0123456789.":       return "digit"
        if label in "÷×−+":             return "op"
        if label == "=":                 return "eq"
        if label == "C":                 return "clear"
        return "func"

    # ── Pulse (display accent line) ───────────────────────────────────────────
    def _pulse(self):
        self._pulse_on = not self._pulse_on
        alpha = CURSOR_CLR if self._pulse_on else DISPLAY_BG
        self.accent_line.configure(bg=alpha)
        self.after(530, self._pulse)  # overridden by _cycle_accent after each op

    # ── Keyboard bindings ────────────────────────────────────────────────────
    def _bind_keys(self):
        map_ = {
            "0":"0","1":"1","2":"2","3":"3","4":"4",
            "5":"5","6":"6","7":"7","8":"8","9":"9",
            ".":".", "+":"+", "-":"−", "*":"×", "/":"÷",
            "Return":"=", "KP_Enter":"=",
            "BackSpace":"⌫", "Escape":"C",
            "percent":"%",
        }
        def on_key(e):
            sym = e.keysym
            ch  = e.char
            if sym in map_:
                lbl = map_[sym]
                self._handle(lbl)
                self._flash_btn(lbl)
            elif ch in map_:
                lbl = map_[ch]
                self._handle(lbl)
                self._flash_btn(lbl)

        self.bind("<Key>", on_key)

    def _flash_btn(self, label):
        btn = self._buttons.get(label)
        if not btn: return
        kind = self._btn_kind(label)
        btn.configure(bg=BTN_COLORS[kind]["press"])
        self.after(120, lambda b=btn, k=kind: b.configure(bg=BTN_COLORS[k]["bg"]))

    # ── Calculator logic ──────────────────────────────────────────────────────
    def _handle(self, label):
        if self._error and label != "C":
            play("error")
            self._shake()
            return

        if label == "C":
            play("clear")
            self._expr    = ""
            self._display = "0"
            self._just_eq = False
            self._error   = False
            self._update_display()

        elif label == "⌫":
            play("clear")
            if self._display not in ("0", "Error"):
                self._display = self._display[:-1] or "0"
                if self._just_eq:
                    self._expr = ""
                    self._just_eq = False
                self._update_display()

        elif label == "±":
            play("func")
            try:
                val = float(self._display)
                val = -val
                self._display = self._fmt(val)
                self._update_display()
            except: pass

        elif label == "%":
            play("func")
            try:
                val = float(self._display) / 100
                self._display = self._fmt(val)
                self._update_display()
            except: pass

        elif label in "÷×−+":
            play("op")
            if self._just_eq:
                self._expr    = self._display + " " + label + " "
                self._just_eq = False
            else:
                self._expr   += self._display + " " + label + " "
                self._display = "0"
            self._update_display()

        elif label == "=":
            play("equal")
            full_expr = self._expr + self._display
            self.expr_var.set(full_expr + " =")
            try:
                safe = (full_expr
                        .replace("÷", "/")
                        .replace("×", "*")
                        .replace("−", "-"))
                result = eval(safe)   # safe: user-typed digits/ops only
                if isinstance(result, float) and math.isnan(result):
                    raise ZeroDivisionError
                self._display = self._fmt(result)
                self._expr    = ""
                self._just_eq = True
            except ZeroDivisionError:
                self._display = "÷0 Error"
                self._error   = True
                play("error")
            except Exception:
                self._display = "Error"
                self._error   = True
                play("error")
            self._update_display()

        elif label == ".":
            play("digit")
            if self._just_eq:
                self._display = "0"
                self._expr    = ""
                self._just_eq = False
            if "." not in self._display:
                self._display += "."
            self._update_display()

        else:  # digit
            play("digit")
            if self._just_eq:
                self._display = ""
                self._expr    = ""
                self._just_eq = False
            if self._display == "0":
                self._display = label
            else:
                if len(self._display) < 14:
                    self._display += label
            self._update_display()

    def _fmt(self, val):
        if val == int(val) and abs(val) < 1e14:
            return str(int(val))
        s = f"{val:.10g}"
        return s

    def _update_display(self):
        self.disp_var.set(self._display)
        if not self._just_eq:
            self.expr_var.set(self._expr)
        # Colour display on error
        if self._error:
            self.disp_lbl.configure(fg="#ff4080")
        else:
            self.disp_lbl.configure(fg=DISPLAY_FG)

    # ── Shake on error ────────────────────────────────────────────────────────
    def _shake(self):
        orig_x = self.winfo_x()
        orig_y = self.winfo_y()
        moves  = [8, -8, 6, -6, 4, -4, 2, -2, 0]

        def step(i=0):
            if i < len(moves):
                self.geometry(f"+{orig_x + moves[i]}+{orig_y}")
                self.after(30, lambda: step(i + 1))
        step()


# ── Entry Point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = NeonCalculator()
    app.mainloop()