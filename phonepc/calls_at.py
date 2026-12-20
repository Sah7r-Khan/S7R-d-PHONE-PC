"""Calls backend (Windows/keypad phone) AT commands se. Linux wale calls.py jaisa hi API."""
import re
from .at_modem import modem, safe_number

PORT = {"value": None}   # __main__ set karta hai (Settings ka COM port)

STATES = {"0": "active", "1": "held", "2": "dialing", "3": "alerting", "4": "incoming", "5": "waiting"}


def _m():
    if not PORT["value"]:
        raise RuntimeError("Settings me phone ka COM port (e.g. COM5) daalein.")
    modem.ensure(PORT["value"])
    return modem


def modems():
    try:
        m = _m()
        m.poll_urc()
        return [{"path": m.port, "name": "Keypad phone (" + m.port + ")", "online": True, "powered": True}]
    except Exception:
        return []


def dial(number, path=None):
    _m().cmd(f"ATD{safe_number(number)};", timeout=15)
    return "call"


def list_calls(path=None):
    m = _m()
    m.poll_urc()
    calls = []
    try:
        for l in m.cmd("AT+CLCC", timeout=4):
            # +CLCC: 1,1,4,0,0,"03001234567",129
            if l.startswith("+CLCC:"):
                f = l[6:].split(",")
                num = re.search(r'"([^"]*)"', l)
                calls.append({"path": f[0].strip(), "number": num.group(1) if num else "",
                              "state": STATES.get(f[2].strip(), "active")})
    except RuntimeError:
        pass  # kuch phones AT+CLCC nahi jaante
    if not calls and m.hfp:
        # AG ne CLCC nahi diya: HFP indicators se halat banao
        cs, call = m.ind.get("callsetup", 0), m.ind.get("call", 0)
        if cs == 1 or m.ringing is not None:
            calls.append({"path": "ring", "number": m.ringing or "", "state": "incoming"})
        elif cs in (2, 3):
            calls.append({"path": "out", "number": "", "state": "dialing" if cs == 2 else "alerting"})
        elif call == 1:
            calls.append({"path": "1", "number": "", "state": "active"})
        return calls
    if not calls and m.ringing is not None:
        calls.append({"path": "ring", "number": m.ringing, "state": "incoming"})
    return calls


def answer(cpath=None):
    _m().cmd("ATA", timeout=10)
    modem.ringing = None


def hangup(cpath=None):
    hangup_all()


def hangup_all(path=None):
    m = _m()
    try:
        m.cmd("AT+CHUP", timeout=5)
    except RuntimeError:
        m.cmd("ATH", timeout=5)
    m.ringing = None


def send_dtmf(tones, path=None):
    for t in str(tones):
        if t in "0123456789*#ABCD":
            _m().cmd(f"AT+VTS={t}", timeout=4)


def hold_swap(path=None):
    _m().cmd("AT+CHLD=2")


def hold_and_answer(path=None):
    _m().cmd("AT+CHLD=2")


def merge(path=None):
    _m().cmd("AT+CHLD=3")
    return []


def set_mute(muted, path=None):
    m = _m()
    if m.hfp:
        m.cmd(f"AT+VGM={0 if muted else 15}")   # HFP: mic gain 0 = mute
        return
    m.cmd(f"AT+CMUT={1 if muted else 0}")


def set_volume(percent, path=None):
    try:
        m = _m()
        if m.hfp:
            m.cmd(f"AT+VGS={max(0, min(15, round(int(percent) * 15 / 100)))}")
            return
        m.cmd(f"AT+CLVL={max(0, min(5, round(int(percent) / 20)))}")
    except RuntimeError:
        pass


def network_info(path=None):
    m, info = _m(), {}
    try:
        for l in m.cmd("AT+COPS?", 5):
            r = re.search(r'"([^"]*)"', l)
            if r:
                info["operator"] = r.group(1)
    except RuntimeError:
        pass
    if m.hfp:
        info["strength"] = min(100, m.ind.get("signal", 0) * 20)
        info["status"] = "registered" if m.ind.get("service", 1) else ""
        if m.ind.get("roam"):
            info["roaming"] = True
        return info
    try:
        for l in m.cmd("AT+CSQ", 5):
            if l.startswith("+CSQ:"):
                rssi = int(l[5:].split(",")[0])
                info["strength"] = 0 if rssi == 99 else min(100, rssi * 100 // 31)
    except RuntimeError:
        pass
    info["status"] = "registered" if info.get("operator") else ""
    return info


def phone_battery(path=None):
    try:
        m = _m()
        if m.hfp:
            return min(100, m.ind.get("battchg", 0) * 20) if "battchg" in m.ind else None
        for l in _m().cmd("AT+CBC", 5):
            if l.startswith("+CBC:"):
                return int(l[5:].split(",")[1])
    except Exception:
        pass
    return None
