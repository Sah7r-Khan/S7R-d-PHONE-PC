"""SIM ke tamam features: USSD (*123#), secret/MMI codes, call forwarding, call waiting, SIM info.
Android dialer ki tarah: jo code type karein wo khud pehchan kar sahi command chalata hai."""
import re
from .at_modem import modem, safe_number

PORT = {"value": None}

FWD = {"21": (0, "Har call forward (unconditional)"), "67": (1, "Busy hone par forward"),
       "61": (2, "Na uthane par forward"), "62": (3, "Band / coverage se bahar par forward"),
       "002": (4, "Tamam forwarding"), "004": (5, "Tamam conditional forwarding")}
MODE = {"*": 1, "#": 0, "*#": 2, "**": 3, "##": 4}   # activate, deactivate, query, register, erase
SS_RE = re.compile(r"^(\*\*|##|\*#|\*|#)(\d{2,3})((?:\*[^*#]*)*)#$")


def _m():
    if not PORT["value"]:
        raise RuntimeError("SIM features ke liye phone ka serial/COM port Settings me daalein.")
    modem.ensure(PORT["value"])
    return modem


def _q(l):
    return re.findall(r'"([^"]*)"', l)


def _decode(text, dcs):
    """Kuch phones USSD ko UCS2 hex me bhejte hain."""
    if dcs == 72 or (len(text) % 4 == 0 and len(text) >= 8 and re.fullmatch(r"[0-9A-Fa-f]+", text)):
        try:
            return bytes.fromhex(text).decode("utf-16-be")
        except Exception:
            pass
    return text


# ---------------- USSD ----------------
def ussd(code):
    code = str(code).strip()
    if not re.fullmatch(r"[0-9A-Za-z*#+ ]{1,64}", code):
        raise RuntimeError("Ghalat code / jawab")
    m = _m()
    if m.hfp:
        # HFP me USSD command nahi hoti; code "dial" karte hain, jawab phone ki screen par aata hai
        try:
            lines = m.cmd(f'AT+CUSD=1,"{code}",15', timeout=20, wait_urc="+CUSD:")
            return _parse_cusd(lines[-1] if lines else "")
        except RuntimeError:
            m.cmd(f"ATD{code};", timeout=15)
            return {"text": "Code phone ko bhej diya. Is phone par jawab phone ki screen par aayega.", "session": False}
    lines = m.cmd(f'AT+CUSD=1,"{code}",15', timeout=40, wait_urc="+CUSD:")
    return _parse_cusd(lines[-1] if lines else "")


def ussd_reply(text):
    return ussd(text)


def ussd_cancel():
    try:
        _m().cmd("AT+CUSD=2", timeout=5)
    except RuntimeError:
        pass


def _parse_cusd(line):
    # +CUSD: 1,"1. Balance\n2. Packages",15
    m = re.match(r'\+CUSD:\s*(\d)(?:,"(.*)"(?:,(\d+))?)?', line, re.S)
    if not m:
        return {"text": line, "session": False}
    st, txt, dcs = int(m.group(1)), m.group(2) or "", int(m.group(3) or 15)
    msgs = {2: "Network ne session khatam kar diya", 4: "Ye code supported nahi", 5: "Network timeout"}
    return {"text": _decode(txt, dcs) or msgs.get(st, ""), "session": st == 1}


# ---------------- Secret / MMI codes ----------------
def mmi(code):
    """Dialer ka har *...# code yahan aata hai. Return: {title, text, session}"""
    code = code.strip().replace(" ", "")
    if code == "*#06#":
        return {"title": "IMEI", "text": "\n".join(_imeis()), "session": False}
    if code in ("*#0000#", "*#1234#", "*#9999#"):
        return {"title": "Phone info", "text": _phone_model(), "session": False}
    m = SS_RE.match(code)
    if m:
        proc, sc, rest = m.group(1), m.group(2), m.group(3)
        args = [a for a in rest.split("*")[1:]]
        mode = MODE[proc]
        if sc in FWD:
            return _forward(sc, mode, args)
        if sc == "43":
            return _waiting(mode)
        if sc == "30":
            return _clip()
        if sc == "31":
            return _clir(mode)
        if sc in ("04", "05") and not all(a.isdigit() for a in args):
            raise RuntimeError("PIN/PUK sirf digits")
        if sc == "04" and proc == "**" and len(args) >= 2:
            _m().cmd(f'AT+CPWD="SC","{args[0]}","{args[1]}"')
            return {"title": "SIM PIN", "text": "PIN badal diya gaya", "session": False}
        if sc == "05" and proc == "**" and len(args) >= 2:
            _m().cmd(f'AT+CPIN="{args[0]}","{args[1]}"')
            return {"title": "SIM PUK", "text": "SIM unlock ho gayi, naya PIN set", "session": False}
    if code.endswith("#") and code[0] in "*#":
        r = ussd(code)
        return {"title": code, "text": r["text"], "session": r["session"]}
    raise RuntimeError("Ye code pehchana nahi gaya")


def _forward(sc, mode, args):
    reason, label = FWD[sc]
    m = _m()
    if mode == 2:
        lines = m.cmd(f"AT+CCFC={reason},2", timeout=30)
        on = [l for l in lines if l.startswith("+CCFC:") and l[6:].strip().startswith("1")]
        if not on:
            return {"title": label, "text": "Band hai", "session": False}
        nums = [(_q(l) or ["?"])[0] for l in on]
        return {"title": label, "text": "ON hai: " + ", ".join(sorted(set(nums))), "session": False}
    if mode in (1, 3) and args and args[0]:
        num = safe_number(args[0])
        cmd = f'AT+CCFC={reason},3,"{num}",{145 if num.startswith("+") else 129}'
        if len(args) > 2 and args[2].isdigit():
            cmd += f",1,,,{args[2]}"   # no-reply time (sec)
        m.cmd(cmd, timeout=30)
        return {"title": label, "text": f"ON: calls {args[0]} par jayengi", "session": False}
    m.cmd(f"AT+CCFC={reason},{mode}", timeout=30)
    return {"title": label, "text": {0: "Band kar diya", 1: "ON kar diya", 4: "Mita diya"}.get(mode, "Done"), "session": False}


def _waiting(mode):
    m = _m()
    if mode == 2:
        lines = m.cmd("AT+CCWA=1,2", timeout=30)
        on = any(l.startswith("+CCWA:") and l[6:].strip().startswith("1") for l in lines)
        return {"title": "Call waiting", "text": "ON hai" if on else "Band hai", "session": False}
    m.cmd(f"AT+CCWA=1,{1 if mode in (1, 3) else 0}", timeout=30)
    return {"title": "Call waiting", "text": "ON kar diya" if mode in (1, 3) else "Band kar diya", "session": False}


def _clip():
    for l in _m().cmd("AT+CLIP?", timeout=20):
        if l.startswith("+CLIP:"):
            prov = l.split(",")[-1].strip() == "1"
            return {"title": "Caller ID (CLIP)", "text": "Doosron ka number aap ko nazar aata hai" if prov else "Provisioned nahi", "session": False}
    return {"title": "Caller ID", "text": "Maloom nahi", "session": False}


def _clir(mode):
    m = _m()
    if mode == 2:
        for l in m.cmd("AT+CLIR?", timeout=20):
            if l.startswith("+CLIR:"):
                st = {"0": "Network supported nahi", "1": "Aap ka number hamesha chupa", "2": "Maloom nahi",
                      "3": "Number chupa (default)", "4": "Number dikhta hai (default)"}
                return {"title": "Apna number chupana (CLIR)", "text": st.get(l.split(",")[-1].strip(), l), "session": False}
    m.cmd(f"AT+CLIR={1 if mode == 1 else 2}")
    return {"title": "Apna number", "text": "Ab chupa rahega" if mode == 1 else "Ab dikhega", "session": False}


# ---------------- SIM info ----------------
def _try(c, prefix=None):
    try:
        for l in _m().cmd(c, timeout=6):
            if prefix is None or l.startswith(prefix):
                return l.split(":", 1)[1].strip() if prefix else l
    except RuntimeError:
        pass
    return ""


def _imeis():
    v = _try("AT+CGSN") or _try("AT+GSN")
    return [v] if v else ["Phone ne IMEI nahi bataya"]


def _phone_model():
    return " ".join(x for x in (_try("AT+CGMI"), _try("AT+CGMM"), _try("AT+CGMR")) if x) or "Maloom nahi"


def sim_info():
    num = _try("AT+CNUM", "+CNUM")
    pin = _try("AT+CPIN?", "+CPIN")
    iccid = _try("AT+CCID", "+CCID") or _try("AT+ICCID", "+ICCID") or _try("AT+QCCID", "+QCCID")
    return {
        "Apna number": (_q(num) + [""])[1] if num and len(_q(num)) > 1 else ((_q(num) or ["SIM me save nahi"])[0]),
        "SIM status": {"READY": "Ready ✅", "SIM PIN": "PIN chahiye 🔒", "SIM PUK": "PUK lock ⛔"}.get(pin, pin or "?"),
        "IMSI": _try("AT+CIMI") or "?",
        "ICCID (SIM serial)": iccid.strip('"') or "?",
        "IMEI": _imeis()[0],
        "Phone": _phone_model(),
    }


def unlock_pin(pin):
    if not re.fullmatch(r"\d{4,8}", str(pin)):
        raise RuntimeError("PIN 4-8 digits ka hota hai")
    _m().cmd(f'AT+CPIN="{pin}"', timeout=15)
