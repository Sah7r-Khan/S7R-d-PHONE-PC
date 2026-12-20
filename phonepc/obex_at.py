"""SMS aur Contacts AT commands se (keypad phone). Linux wale obex.py jaisa API; addr = COM port."""
import re
from . import calls_at
from .at_modem import modem, safe_number, safe_text


def _m(addr):
    modem.ensure(addr or calls_at.PORT["value"])
    return modem


HFP_MSG = "Ye phone sirf Hands-Free (HFP) deta hai: SMS aur contacts Bluetooth se laptop par nahi aa sakte."


def list_sms(addr, folder="inbox", limit=50):
    if _m(addr).hfp:
        return []
    m = _m(addr)
    which = {"inbox": ('"REC UNREAD"', '"REC READ"'), "sent": ('"STO SENT"',)}.get(folder, ('"ALL"',))
    out = []
    for w in which:
        try:
            lines = m.cmd(f"AT+CMGL={w}", timeout=20)
        except RuntimeError:
            continue
        i = 0
        while i < len(lines):
            l = lines[i]
            if l.startswith("+CMGL:"):
                # +CMGL: 1,"REC READ","+923001234567",,"24/12/19,21:00:00+20"
                q = re.findall(r'"([^"]*)"', l)
                body = lines[i + 1] if i + 1 < len(lines) else ""
                num = q[1] if len(q) > 1 else ""
                out.append({"path": l[6:].split(",")[0].strip(), "from": num, "to": num,
                            "subject": body, "time": q[-1] if len(q) > 2 else "",
                            "read": "UNREAD" not in l})
                i += 2
            else:
                i += 1
    return out[-limit:]


def send_sms(addr, number, text):
    if _m(addr).hfp:
        raise RuntimeError(HFP_MSG)
    text = safe_text(text)
    if not text:
        raise RuntimeError("Khali message")
    _m(addr).cmd(f'AT+CMGS="{safe_number(number)}"', timeout=30, payload=text)


def pull_contacts(addr):
    if _m(addr).hfp:
        return []
    m, res = _m(addr), {}
    for store in ("SM", "ME"):
        try:
            m.cmd(f'AT+CPBS="{store}"', 5)
            rng = m.cmd("AT+CPBR=?", 5)
            mx = re.search(r"\(\d+-(\d+)\)", " ".join(rng))
            mx = int(mx.group(1)) if mx else 250
            for l in m.cmd(f"AT+CPBR=1,{mx}", timeout=40):
                # +CPBR: 1,"03001234567",129,"Ali"
                q = re.findall(r'"([^"]*)"', l)
                if l.startswith("+CPBR:") and len(q) >= 2:
                    nums = res.setdefault(q[1], {"name": q[1], "numbers": []})["numbers"]
                    if q[0] not in nums:
                        nums.append(q[0])
        except RuntimeError:
            continue
    return sorted(res.values(), key=lambda c: c["name"].lower())
