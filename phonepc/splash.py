"""S7R-d boot screen: "S7R-d" aur bilkul neeche "[Built Different]".
  python -m phonepc.splash app       -> app khulne par 2 second
  python -m phonepc.splash android   -> Android (emulator) boot hone tak, phir khud band"""
import sys
import threading
import time

TITLE = "S7R-d"
import math
import os
import struct
import tempfile
import wave
TAG = "[Built Different]"


def chime_path():
    """S7R-d startup chime (WAV) aik dafa bana kar rakh lo."""
    p = os.path.join(tempfile.gettempdir(), "s7rd-chime-v1.wav")
    if os.path.exists(p):
        return p
    sr = 44100
    notes = [(659.25, 0.00), (830.61, 0.12), (987.77, 0.24), (1318.5, 0.36)]   # E5 G#5 B5 E6
    total = int(sr * 1.6)
    buf = [0.0] * total
    for f, start in notes:
        s0 = int(start * sr)
        for i in range(total - s0):
            t = i / sr
            env = min(1.0, t / 0.008) * math.exp(-t * 3.2)
            v = env * (0.6 * math.sin(2 * math.pi * f * t) + 0.25 * math.sin(4 * math.pi * f * t) + 0.08 * math.sin(6 * math.pi * f * t))
            buf[s0 + i] += v * 0.22
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x)) * 32000)) for x in buf))
    return p


def play_chime():
    try:
        p = chime_path()
        if os.name == "nt":
            import winsound
            winsound.PlaySound(p, winsound.SND_FILENAME | winsound.SND_ASYNC)
        else:
            import subprocess
            for cmd in (["paplay", p], ["aplay", "-q", p]):
                try:
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    break
                except FileNotFoundError:
                    continue
    except Exception:
        pass


def _mix(a, b, k):
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(x + (y - x) * k):02x}" for x, y in zip(a, b))


CREDIT = "Powered by Saghir Ahmad  \u2022  +923119270763 (WhatsApp / Phone)  \u2022  sgramdkhn@gmail.com"
BG = "#120b1f"
PURPLE = "#8b6fd6"


def run(mode="app", max_secs=300):
    try:
        import tkinter as tk
    except Exception:
        return
    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    W, H = 960, 540
    x = (root.winfo_screenwidth() - W) // 2
    y = (root.winfo_screenheight() - H) // 2
    root.geometry(f"{W}x{H}+{x}+{y}")
    root.configure(bg=BG)
    try:
        root.attributes("-alpha", 0.0)
    except Exception:
        pass
    c = tk.Canvas(root, width=W, height=H, bg=BG, highlightthickness=0)
    c.pack()
    CX, CY = W / 2, 236

    def circle(r, col, w=1):
        return c.create_oval(CX - r, CY - r, CX + r, CY + r, outline=col, width=w)

    # halka vignette glow
    for i, (r, col) in enumerate(((300, "#150d24"), (240, "#180f2a"), (170, "#1b1130"))):
        c.create_oval(CX - r, CY - r, CX + r, CY + r, fill=col, outline="")
    sweep_items = []
    rings = [(228, 1), (223, 1), (190, 1), (152, 2), (116, 1), (84, 2), (52, 1)]
    ring_items = [circle(r, "#2e2150", w) for r, w in rings]
    hub = circle(17, "#7a5cc8", 2)
    arcs = [  # (radius, extent, speed deg/s, start, width)
        [128, 55, -70, 150, 3], [205, 62, 40, 30, 3], [244, 58, 55, -10, 3], [170, 30, -30, 250, 2]]
    arc_items = [c.create_arc(CX - a[0], CY - a[0], CX + a[0], CY + a[0], start=a[3], extent=a[1],
                              style="arc", outline=PURPLE, width=a[4]) for a in arcs]
    # bijli (lightning bolt)
    bolt = [(14, -120), (-24, -52), (-2, -52), (-16, -6), (26, -78), (4, -78), (14, -120)]
    bolt_glow = c.create_polygon([(CX + px * 1.18, CY + py * 1.06 + 4) for px, py in bolt], fill="#3a2766", outline="")
    bolt_item = c.create_polygon([(CX + px, CY + py) for px, py in bolt], fill="#d9c8ff", outline="#f1e9ff")
    # S7R-d glow + text
    glow_items = []
    for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2)):
        glow_items.append(c.create_text(CX + dx, 352 + dy, text=TITLE, fill="#3b2a6e", font=("Segoe UI", 66, "bold")))
    title = c.create_text(CX, 352, text=TITLE, fill=BG, font=("Segoe UI", 66, "bold"))
    tag = c.create_text(CX, 410, text=" ".join("BUILT DIFFERENT").replace("   ", "    "), fill=BG, font=("Segoe UI", 10))
    status = c.create_text(CX, 470, text="", fill="#7e6fa8", font=("Segoe UI", 10))
    c.create_text(CX, H - 22, text=CREDIT, fill="#5e5185", font=("Segoe UI", 8))

    state = {"done": False, "msg": "Android shuru ho raha hai..." if mode == "android" else ""}
    start = time.time()

    if mode == "android":
        def watch():
            try:
                from . import android_engine as droid
            except Exception:
                state["done"] = True
                return
            while time.time() - start < max_secs:
                try:
                    if droid.booted():
                        state["msg"] = "Tayyar!"
                        time.sleep(0.8)
                        break
                    state["msg"] = "Android boot ho raha hai..." if droid.running() else "Emulator chal raha hai..."
                except Exception:
                    pass
                time.sleep(2)
            state["done"] = True
        threading.Thread(target=watch, daemon=True).start()

    play_chime()
    closing = {"at": None}
    SW_EXT, SW_N, SW_R = 50, 16, 228

    def tick():
        t = time.time() - start
        k = min(1.0, t / 0.7)
        ease = 1 - (1 - k) ** 3
        try:
            if closing["at"] is None:
                root.attributes("-alpha", min(1.0, t / 0.35))
        except Exception:
            pass
        # radar sweep (ghoomta hua)
        for it in sweep_items:
            c.delete(it)
        sweep_items.clear()
        lead = (-t * 120) % 360
        for i in range(SW_N):
            col = _mix("#1a1130", "#5b44a0", ((i + 1) / SW_N) ** 1.8)
            st = lead + SW_EXT - (i + 1) * SW_EXT / SW_N
            sweep_items.append(c.create_arc(CX - SW_R, CY - SW_R, CX + SW_R, CY + SW_R, start=st,
                                            extent=SW_EXT / SW_N + 0.6, style="pieslice", fill=col, outline=""))
        sweep_items.append(c.create_line(CX, CY, CX + SW_R * math.cos(math.radians(lead)),
                                         CY - SW_R * math.sin(math.radians(lead)), fill="#b9a3f5", width=2))
        for it in sweep_items:
            c.tag_lower(it, ring_items[0])
        # rings ki pulse (andar se bahar lehar)
        for i, it in enumerate(ring_items):
            w = 0.5 + 0.5 * math.sin(t * 3.0 - i * 0.7)
            c.itemconfigure(it, outline=_mix("#241a40", "#5a43a0", w * ease))
        c.itemconfigure(hub, outline=_mix("#4a3790", "#b49cff", 0.5 + 0.5 * math.sin(t * 4)))
        # orbit arcs
        for a, it in zip(arcs, arc_items):
            c.itemconfigure(it, start=(a[3] + a[2] * t) % 360, outline=_mix(BG, PURPLE, ease))
        # bijli + text glow
        pulse = 0.5 + 0.5 * math.sin(t * 3.4)
        c.itemconfigure(bolt_item, fill=_mix("#a98ff0", "#f3ecff", pulse * ease))
        c.itemconfigure(bolt_glow, fill=_mix(BG, "#4b3388", (0.5 + 0.5 * pulse) * ease))
        for it in glow_items:
            c.itemconfigure(it, fill=_mix(BG, "#4a3590", (0.6 + 0.4 * pulse) * ease))
        c.itemconfigure(title, fill=_mix(BG, "#ffffff", ease))
        k2 = max(0.0, min(1.0, (t - 0.35) / 0.5))
        c.itemconfigure(tag, fill=_mix(BG, "#b7a6e6", k2))
        c.itemconfigure(status, text=state["msg"])
        if closing["at"] is None and ((mode == "app" and t > 2.8) or state["done"]):
            closing["at"] = t
        if closing["at"] is not None:
            fade = 1 - (t - closing["at"]) / 0.45
            if fade <= 0:
                root.destroy()
                return
            try:
                root.attributes("-alpha", fade)
            except Exception:
                pass
        root.after(33, tick)

    root.bind("<Escape>", lambda e: root.destroy())
    root.bind("<Button-1>", lambda e: root.destroy())
    tick()
    root.mainloop()


def launch(mode):
    """Alag process me splash (UI thread block na ho)."""
    import os
    import subprocess
    exe = sys.executable
    if os.name == "nt" and exe.lower().endswith("python.exe"):
        w = exe[:-10] + "pythonw.exe"
        if os.path.exists(w):
            exe = w
    try:
        subprocess.Popen([exe, "-m", "phonepc.splash", mode],
                         cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         creationflags=0x08000000 if os.name == "nt" else 0)
    except Exception:
        pass


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "app")
