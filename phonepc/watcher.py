"""Background: call history record karta hai, incoming call aur naye SMS par desktop notification deta hai."""
import json
import os
import subprocess
import threading
import time

import sys
from .backend import calls, obex, WINDOWS
from . import fast4g, extras, events

HIST = os.path.expanduser("~/.phonepc_history.json")
_lock = threading.Lock()
_seen = {}          # call path -> {number, dir, start, answered}
_seen_sms = set()


def history():
    try:
        return json.load(open(HIST))
    except Exception:
        return []


def _save(entry):
    with _lock:
        h = history()
        h.insert(0, entry)
        events.publish("history", entry=entry)
        json.dump(h[:500], open(HIST, "w"))


def clear_history():
    with _lock:
        json.dump([], open(HIST, "w"))


def notify(title, body, urgent=False):
    events.publish("notify", title=title, body=body, urgent=urgent)
    _notify_os(title, body, urgent)


def _notify_os(title, body, urgent=False):
    if WINDOWS:
        try:
            from plyer import notification
            notification.notify(title=title, message=body, app_name="S7R-d [PHONE-PC]", timeout=10)
        except Exception:
            pass
        return
    try:
        subprocess.Popen(["notify-send", "-a", "S7R-d PHONE-PC", "-u", "critical" if urgent else "normal",
                          "-i", "phone", title, body])
    except FileNotFoundError:
        pass


def _calls_loop():
    while True:
        try:
            current = {c["path"]: c for c in calls.list_calls()} if calls.modems() else {}
        except Exception:
            current = {}
        now = time.time()
        for p, c in current.items():
            if p not in _seen:
                d = "incoming" if c["state"] in ("incoming", "waiting") else "outgoing"
                _seen[p] = {"number": c["number"], "dir": d, "start": now, "answered_at": None}
                if d == "incoming" and extras.is_blocked(c["number"], extras.in_contacts):
                    _seen[p]["dir"] = "blocked"
                    try:
                        calls.hangup(p)
                    except Exception:
                        pass
                elif d == "incoming":
                    notify("Incoming call", c["number"] or "Unknown", urgent=True)
            if c["state"] == "active" and not _seen[p]["answered_at"]:
                _seen[p]["answered_at"] = now
        for p in list(_seen):
            if p not in current:
                s = _seen.pop(p)
                missed = s["dir"] == "incoming" and not s["answered_at"]
                if s["dir"] == "blocked":
                    _save({"number": s["number"], "type": "blocked", "time": int(s["start"]), "duration": 0})
                    continue
                dur = int(now - s["answered_at"]) if s["answered_at"] else 0
                _save({"number": s["number"], "type": "missed" if missed else s["dir"],
                       "time": int(s["start"]), "duration": dur})
                if missed:
                    notify("Missed call", s["number"] or "Unknown")
        time.sleep(1)


def _sms_loop(get_addr):
    first = True
    while True:
        addr = get_addr()
        if addr:
            try:
                for m in obex.list_sms(addr, "inbox", 20):
                    key = m["path"] + m["time"]
                    if key not in _seen_sms:
                        _seen_sms.add(key)
                        if not first and not m["read"]:
                            events.publish("sms", **{"from": m["from"], "text": m["subject"]})
                            if extras.handle_sms(m["from"], m["subject"], notify):
                                notify("SMS: " + m["from"], m["subject"])
                first = False
            except Exception:
                pass
        time.sleep(30)


def _reconnect_loop(get_addr):
    """SIM-jacket mode: phone door jaye ya restart ho to khud dobara connect."""
    while True:
        addr = get_addr()
        try:
            if addr and not WINDOWS and not calls.modems():
                subprocess.run(["bluetoothctl", "connect", addr], capture_output=True, timeout=20)
        except Exception:
            pass
        time.sleep(20)


def _fast_loop(get_cfg):
    """Fast 4G ON ho to phone ke hotspot se connection toote to khud dobara jodo."""
    while True:
        try:
            c = get_cfg()
            if c.get("fast_on") and c.get("fast_ssid"):
                st = fast4g.status()
                if not st.get("usb") and st.get("wifi") != c["fast_ssid"]:
                    fast4g.connect(c["fast_ssid"], c.get("fast_pass", ""))
        except Exception:
            pass
        time.sleep(30)


def _heal_loop(get_addr):
    """Windows: phone ka jawab band ho jaye to COM port khud dobara dhoondo/banao."""
    from . import doctor
    fails = 0
    time.sleep(15)
    while True:
        try:
            ok = bool(calls.modems())
            fails = 0 if ok else fails + 1
            if fails >= 3 or not get_addr():
                r = doctor.fix_com_port(fix=True, allow_admin=False)
                if r.get("fixed"):
                    calls.PORT["value"] = doctor.cfg().get("phone_addr")
                    notify("S7R-d", "Phone dobara connect: " + r["msg"])
                fails = 0
        except Exception:
            pass
        time.sleep(40)


def phone_internet_active(get_cfg):
    """Internet abhi phone se aa raha hai? (Fast 4G WiFi / USB / Bluetooth dial-up / PAN)"""
    try:
        c = get_cfg()
        st = fast4g.status()
        if st.get("usb") or (c.get("fast_ssid") and st.get("wifi") == c.get("fast_ssid")):
            return True
        if sys.platform == "win32":
            out = subprocess.run(["rasdial"], capture_output=True, text=True, creationflags=0x08000000).stdout
            return "PHONE-PC Internet" in out
        out = subprocess.run(["nmcli", "-t", "-f", "NAME", "connection", "show", "--active"], capture_output=True, text=True).stdout
        return "phonepc-bt-internet" in out
    except Exception:
        return False


def start(get_addr, get_cfg=None):
    if get_cfg:
        threading.Thread(target=extras.usage_loop, args=(lambda: phone_internet_active(get_cfg), notify), daemon=True).start()
    if WINDOWS and sys.platform == "win32":
        threading.Thread(target=_heal_loop, args=(get_addr,), daemon=True).start()
    if get_cfg:
        threading.Thread(target=_fast_loop, args=(get_cfg,), daemon=True).start()
    threading.Thread(target=_reconnect_loop, args=(get_addr,), daemon=True).start()
    threading.Thread(target=_calls_loop, daemon=True).start()
    threading.Thread(target=_sms_loop, args=(get_addr,), daemon=True).start()
