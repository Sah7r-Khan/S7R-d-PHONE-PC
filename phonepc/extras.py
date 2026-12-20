"""v2.2 extras: OTP auto-copy, blocklist, data usage meter, local contacts + vCard backup."""
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import date

WIN = sys.platform == "win32"
NO_WINDOW = 0x08000000 if WIN else 0
CFG = os.path.expanduser("~/.phonepc.json")
CONTACTS = os.path.expanduser("~/.phonepc_contacts.json")
USAGE = os.path.expanduser("~/.phonepc_usage.json")
_lock = threading.Lock()


def cfg():
    try:
        return json.load(open(CFG))
    except Exception:
        return {}


def _digits(n):
    return re.sub(r"\D", "", n or "")[-10:]


# ---------------- OTP ----------------
OTP_RE = re.compile(r"(?<!\d)(\d{4,8})(?!\d)")
OTP_WORDS = re.compile(r"otp|code|pin|verif|password|passcode|کوڈ|token|\bG-\d", re.I)
last_otp = {"code": None, "from": None, "time": 0}


def find_otp(text):
    if not text or not OTP_WORDS.search(text):
        return None
    m = re.search(r"G-(\d{4,8})", text)
    if m:
        return m.group(1)
    m = re.search(r"(?<!\d)(\d{3})[- ](\d{3})(?!\d)", text)
    if m:
        return m.group(1) + m.group(2)
    m = OTP_RE.search(text)
    return m.group(1) if m else None


def copy_clipboard(text):
    try:
        if WIN:
            subprocess.run(["clip"], input=text, text=True, creationflags=NO_WINDOW)
        else:
            for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-b", "-i"]):
                try:
                    subprocess.run(cmd, input=text, text=True, timeout=3)
                    break
                except FileNotFoundError:
                    continue
    except Exception:
        pass


def handle_sms(sender, text, notify):
    """Naya SMS: blocked ho to chupao; OTP ho to copy + notify. Return False agar blocked."""
    if is_blocked(sender):
        return False
    code = find_otp(text)
    if code and cfg().get("otp_copy", True):
        copy_clipboard(code)
        last_otp.update(code=code, **{"from": sender}, time=time.time())
        from . import events
        events.publish("otp", code=code, **{"from": sender})
        notify(f"OTP {code} copy ho gaya", f"{sender}: {text[:80]}")
    return True


# ---------------- Blocklist ----------------
def blocklist():
    c = cfg()
    return {"numbers": c.get("blocked", []), "block_unknown": c.get("block_unknown", False),
            "block_hidden": c.get("block_hidden", False), "otp_copy": c.get("otp_copy", True)}


def _national(n):
    d = re.sub(r"\D", "", n or "")
    if d.startswith("0092"):
        d = d[4:]
    if d.startswith("92") and len(d) >= 12:
        d = d[2:]
    if not d.startswith("0") and len(d) == 10:
        d = "0" + d
    return d


def is_blocked(number, contacts_lookup=None):
    c = cfg()
    if not number or number.lower() in ("unknown", "private", "restricted"):
        return c.get("block_hidden", False)
    n = _national(number)
    for b in c.get("blocked", []):
        b = b.strip()
        if b.endswith("*"):                     # prefix block: 0300123*
            pre = _national(b[:-1]) or b[:-1]
            if pre and n.startswith(pre):
                return True
        elif b and _national(b) == n:
            return True
    if c.get("block_unknown") and contacts_lookup is not None and not contacts_lookup(number):
        return True
    return False


def in_contacts(number):
    d = _digits(number)
    return any(d == _digits(n) for c in local_contacts() for n in c["numbers"])


# ---------------- Contacts ----------------
def local_contacts():
    try:
        return json.load(open(CONTACTS))
    except Exception:
        return []


def save_contacts(lst):
    with _lock:
        json.dump(lst, open(CONTACTS, "w"), ensure_ascii=False)


def upsert_contact(name, numbers, old_name=None):
    lst = [c for c in local_contacts() if c["name"] != (old_name or name)]
    lst.append({"name": name.strip(), "numbers": [n.strip() for n in numbers if n.strip()]})
    lst.sort(key=lambda c: c["name"].lower())
    save_contacts(lst)
    return lst


def delete_contact(name):
    save_contacts([c for c in local_contacts() if c["name"] != name])


def merge_contacts(phone_list):
    """Phone/SIM ke contacts local list me milao (duplicate number skip)."""
    lst = local_contacts()
    have = {_digits(n) for c in lst for n in c["numbers"]}
    for c in phone_list:
        nums = [n for n in c["numbers"] if _digits(n) not in have]
        if nums:
            lst.append({"name": c["name"], "numbers": nums})
            have.update(_digits(n) for n in nums)
    lst.sort(key=lambda c: c["name"].lower())
    save_contacts(lst)
    return lst


def to_vcf(lst=None):
    out = []
    for c in lst or local_contacts():
        out.append("BEGIN:VCARD\r\nVERSION:3.0\r\nFN:%s\r\nN:%s;;;;\r\n%sEND:VCARD\r\n" % (
            c["name"], c["name"], "".join(f"TEL;TYPE=CELL:{n}\r\n" for n in c["numbers"])))
    return "".join(out)


def parse_vcf(data):
    """vCard (2.1/3.0/4.0) se naam aur numbers."""
    contacts, cur = [], None
    for line in data.replace("\r\n ", "").splitlines():
        u = line.upper()
        if u.startswith("BEGIN:VCARD"):
            cur = {"name": "", "numbers": []}
        elif cur is not None and (u.startswith("FN:") or u.startswith("FN;")):
            cur["name"] = line.split(":", 1)[-1].strip()
        elif cur is not None and not cur["name"] and (u.startswith("N:") or u.startswith("N;")):
            parts = [p for p in line.split(":", 1)[-1].split(";") if p]
            cur["name"] = " ".join(reversed(parts[:2])).strip()
        elif cur is not None and (u.startswith("TEL")):
            num = line.split(":", 1)[-1].strip()
            if num and num not in cur["numbers"]:
                cur["numbers"].append(num)
        elif u.startswith("END:VCARD") and cur:
            if cur["numbers"]:
                cur["name"] = cur["name"] or cur["numbers"][0]
                contacts.append(cur)
            cur = None
    return contacts


def from_vcf(text):
    return merge_contacts(parse_vcf(text))


# ---------------- Data usage ----------------
def _load_usage():
    try:
        return json.load(open(USAGE))
    except Exception:
        return {"days": {}}


def usage_summary():
    u = _load_usage()
    c = cfg()
    today = date.today().isoformat()
    month = today[:7]
    m = sum(v for k, v in u["days"].items() if k.startswith(month))
    limit = float(c.get("data_limit_mb", 0) or 0)
    return {"today_mb": round(u["days"].get(today, 0) / 1e6, 1), "month_mb": round(m / 1e6, 1),
            "limit_mb": limit, "percent": round(m / 1e6 / limit * 100) if limit else None,
            "days": {k: round(v / 1e6, 1) for k, v in sorted(u["days"].items())[-14:]}}


def reset_usage():
    json.dump({"days": {}}, open(USAGE, "w"))


def usage_loop(phone_internet_active, notify):
    """Har 10 sec: agar internet phone se aa raha hai to bytes jodo; limit 80%/100% par alert."""
    try:
        import psutil
    except ImportError:
        return
    last = psutil.net_io_counters()
    alerted = set()
    while True:
        time.sleep(10)
        try:
            cur = psutil.net_io_counters()
            delta = max(0, (cur.bytes_recv - last.bytes_recv) + (cur.bytes_sent - last.bytes_sent))
            last = cur
            if not phone_internet_active():
                continue
            u = _load_usage()
            today = date.today().isoformat()
            u["days"][today] = u["days"].get(today, 0) + delta
            json.dump(u, open(USAGE, "w"))
            s = usage_summary()
            if s["percent"] is not None:
                for lvl in (80, 100):
                    key = f"{today[:7]}-{lvl}"
                    if s["percent"] >= lvl and key not in alerted:
                        alerted.add(key)
                        notify("Data alert", f"Package ka {lvl}% istemal: {s['month_mb']} / {s['limit_mb']:.0f} MB")
        except Exception:
            pass
