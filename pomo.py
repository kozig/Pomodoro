"""pomo.py — a Pomodoro timer with a simple GUI (functions only, no classes).

Pure stdlib (tkinter), no dependencies.

Run:    python pomo.py
Keys:   Space = start/pause   S = skip   R = reset

Note: tkinter ships with the official Windows/macOS Python installers.
On Debian/Ubuntu/Kali it's a separate package: sudo apt install python3-tk
"""

import math
import sys
import time
from datetime import datetime as dt
import tkinter as tk
import tkinter.font as tkfont
from playsound3 import playsound

WORK_MIN =             45
SHORT_BREAK_MIN =      15
LONG_BREAK_MIN =       30
POMOS_PER_LONG_BREAK = 4


BG = "#1e1e2e"
FG = "#cdd6f4"
DIM = "#6c7086"
RING_BG = "#313244"

PHASES = {
    "work":        {"label": "WORK",        "minutes": WORK_MIN,        "color": "#f38ba8"},
    "short_break": {"label": "SHORT BREAK", "minutes": SHORT_BREAK_MIN, "color": "#a6e3a1"},
    "long_break":  {"label": "LONG BREAK",  "minutes": LONG_BREAK_MIN,  "color": "#89b4fa"},
}

TICK_MS = 100  # UI refresh interval


# --- state ---------------------------------------------------------------
# All mutable state lives in one dict to initialize ui and gets passed to other functions
def new_state():
    return {
        "phase": "work",
        "completed": 0,
        "running": False,
        "remaining": WORK_MIN * 60.0, 
        "last": None,   # monotonic timestamp of last tick while running
        # widget handles are added by build_ui()
    }

def duration(state):
    return phase_minutes(state, state["phase"]) * 60.0


def toggle(state):
    state["running"] = not state["running"]
    state["last"] = time.monotonic() if state["running"] else None
    redraw(state)



def skip(state):
    advance(state)


# FIX THIS -> Both reset and restart set pomo counter to zero
def reset(state):
    """Full reset: back to a fresh, paused WORK session with the count cleared."""
    state["phase"] = "work"
    state["completed"] = 0
    state["running"] = False
    state["last"] = None
    state["remaining"] = phase_minutes(state, state["phase"]) * 60
    redraw(state)


def restart(state):
    """Restart clock, do not restart session"""
    state["completed"] = state["completed"]
    redraw(state)


def advance(state):
    if state["phase"] == "work":
        state["completed"] += 1
        try:
            cycle = int(state["pomos_per_long_break"].get())
        except (ValueError, KeyError):
            cycle = POMOS_PER_LONG_BREAK

        state["phase"] = ("long_break" 
        if state["completed"] % cycle == 0 
        else "short_break")
    else:
        state["phase"] = "work"
    state["remaining"] = duration(state)
    chime(state)
    redraw(state)


def tick_once(state):
    """Advance the clock by however much real time has passed."""
    if state["running"]:
        now = time.monotonic()
        state["remaining"] -= now - state["last"]
        state["last"] = now
        if state["remaining"] <= 0:
            advance(state)
        redraw(state)


def tick_loop(state):
    tick_once(state)
    state["root"].after(TICK_MS, tick_loop, state)


# --- output --------------------------------------------------------------
def redraw(state):
    info = PHASES[state["phase"]]
    canvas = state["canvas"]
    secs = max(0, math.ceil(state["remaining"]))
    frac = max(0.0, min(1.0, state["remaining"] / duration(state)))
    clock = f"{secs // 60:02d}:{secs % 60:02d}"

    state["phase_var"].set(info["label"])
    state["phase_lbl"].configure(fg=info["color"])
    state["count_var"].set(f"pomodoros completed: {state['completed']}")

    canvas.itemconfigure(state["time_text"], text=clock)
    canvas.itemconfigure(state["state_text"],
                         text="running" if state["running"] else "paused")
    # extent of -359.9 (not -360) because tk normalizes ±360 to 0
    canvas.itemconfigure(state["arc"], outline=info["color"],
                         extent=-359.9 * frac if frac > 0.001 else -0.1)
    state["start_btn"].configure(text="Pause" if state["running"] else "Start")
    state["root"].title(f"{clock} — {info['label'].title()}")


def chime(state):
    try:
        if state["phase"] == "short_break":
            playsound("what-a-good-boy.mp3", block=False)

        elif state["phase"] == "work":
            playsound("rizz-sound-effect.mp3", block=False)

        elif state["phase"] == "long_break":
            playsound("yeah-boiii-i-i-i.mp3", block=False)

    except Exception:
        pass


# --- UI construction ------------------------------------------------------
def make_button(parent, text, cmd):
    b = tk.Button(
        parent, text=text, command=cmd, width=7, takefocus=0,
        bg=RING_BG, fg=FG, activebackground=DIM, activeforeground=BG,
        relief="flat", cursor="hand2",
        font=tkfont.Font(family="Segoe UI", size=10),
    )
    b.pack(side="left", padx=5)
    return b


def build_ui(state):
    root = tk.Tk()
    root.title("Pomodoro")
    root.configure(bg=BG)
    root.resizable(False, False)
    state["root"] = root

    state["phase_var"] = tk.StringVar()
    state["count_var"] = tk.StringVar()

# -- Settings --------------------------------------------------------------
    settings = tk.LabelFrame(
        root, text="Settings", bg=BG, fg=FG,
        font=tkfont.Font(family="Segoe UI", size=10, weight="bold"),
        padx=10, pady=6,
    )
    settings.pack(padx=20, pady=(12, 6), fill="x")

    for key, label, default in [
        ("work_min",  "Work (min)",        WORK_MIN),
        ("short_min", "Short break (min)",  SHORT_BREAK_MIN),
        ("long_min",  "Long break (min)",  LONG_BREAK_MIN),
        ("pomos_per_long_break",  "Pomos per Long break (min)",  POMOS_PER_LONG_BREAK),
    ]:
        row = tk.Frame(settings, bg=BG)
        row.pack(fill="x", pady=2)
        tk.Label(row, text=label, bg=BG, fg=DIM, anchor="w",
                 font=tkfont.Font(family="Segoe UI", size=9)).pack(side="left")
        var = tk.StringVar(value=str(default))
        tk.Entry(row, textvariable=var, width=5, justify="center",
                 font=tkfont.Font(family="Consolas", size=10),
                 bg=RING_BG, fg=FG, insertbackground=FG,
                 relief="flat", bd=2).pack(side="right")
        state[key] = var

    state["phase_lbl"] = tk.Label(
        root, textvariable=state["phase_var"], bg=BG,
        font=tkfont.Font(family="Segoe UI", size=14, weight="bold"),
    )
    state["phase_lbl"].pack(pady=(18, 0))

    canvas = tk.Canvas(root, width=260, height=260, bg=BG, highlightthickness=0)
    canvas.pack(padx=30, pady=6)
    state["canvas"] = canvas

    # progress ring (a 360° arc whose extent shrinks as time passes)
    pad = 14
    canvas.create_oval(pad, pad, 260 - pad, 260 - pad, outline=RING_BG, width=10)
    state["arc"] = canvas.create_arc(
        pad, pad, 260 - pad, 260 - pad,
        start=90, extent=-359.9, style="arc", width=10,
    )
    state["time_text"] = canvas.create_text(
        130, 122, fill=FG,
        font=tkfont.Font(family="Consolas", size=40, weight="bold"),
    )
    state["state_text"] = canvas.create_text(
        130, 162, fill=DIM, font=tkfont.Font(family="Segoe UI", size=10),
    )

    tk.Label(root, textvariable=state["count_var"], bg=BG, fg=DIM,
             font=tkfont.Font(family="Segoe UI", size=10)).pack()

    btns = tk.Frame(root, bg=BG)
    btns.pack(pady=(8, 18))
    state["start_btn"] = make_button(btns, "Start", lambda: toggle(state))
    make_button(btns, "Skip", lambda: skip(state))
    make_button(btns, "Reset", lambda: reset(state))
    make_button(btns, "Restart", lambda: reset(state))

    # keyboard shortcuts
    root.bind("<space>", lambda e: toggle(state))
    root.bind("s", lambda e: skip(state))
    root.bind("r", lambda e: reset(state))
    root.bind("R", lambda e: restart(state))

def phase_minutes(state, phase):
    lookup = {
        "work":        "work_min",
        "short_break": "short_min",
        "long_break":  "long_min",
    }
    try:
        return int(state[lookup[phase]].get())
    except (ValueError, KeyError):
        return PHASES[phase]["minutes"]  # fall back to defaults


def main():
    state = new_state()
    build_ui(state)
    redraw(state)
    state["root"].after(TICK_MS, tick_loop, state)
    state["root"].mainloop()


if __name__ == "__main__":
    main()
