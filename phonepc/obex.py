"""SMS (MAP) aur Contacts (PBAP) Bluetooth OBEX ke through, bluez-obexd use karta hai."""
import os
import tempfile
import time
import dbus

OBEX = "org.bluez.obex"


def _bus():
    return dbus.SessionBus()


def _session(addr, target):
    client = dbus.Interface(_bus().get_object(OBEX, "/org/bluez/obex"), "org.bluez.obex.Client1")
    return client, client.CreateSession(addr, {"Target": target})


def _wait_transfer(tpath, timeout=30):
    props = dbus.Interface(_bus().get_object(OBEX, tpath), "org.freedesktop.DBus.Properties")
    end = time.time() + timeout
    while time.time() < end:
        try:
            st = props.Get("org.bluez.obex.Transfer1", "Status")
        except dbus.DBusException:
            return  # transfer object khatam = complete
        if st == "complete":
            return
        if st == "error":
            raise RuntimeError("Bluetooth transfer fail hua")
        time.sleep(0.3)


# ---------- SMS ----------
def list_sms(addr, folder="inbox", limit=50):
    client, s = _session(addr, "map")
    try:
        mas = dbus.Interface(_bus().get_object(OBEX, s), "org.bluez.obex.MessageAccess1")
        mas.SetFolder("telecom/msg/" + folder)
        msgs = mas.ListMessages("", {"MaxCount": dbus.UInt16(limit)})
        out = []
        for path, p in msgs:
            out.append({"path": str(path),
                        "from": str(p.get("SenderAddress", p.get("Sender", ""))),
                        "to": str(p.get("RecipientAddress", "")),
                        "subject": str(p.get("Subject", "")),
                        "time": str(p.get("Timestamp", "")),
                        "read": bool(p.get("Read", False))})
        return out
    finally:
        client.RemoveSession(s)


def send_sms(addr, number, text):
    bmsg = ("BEGIN:BMSG\r\nVERSION:1.0\r\nSTATUS:UNREAD\r\nTYPE:SMS_GSM\r\nFOLDER:telecom/msg/outbox\r\n"
            "BEGIN:BENV\r\nBEGIN:VCARD\r\nVERSION:2.1\r\nTEL:%s\r\nEND:VCARD\r\n"
            "BEGIN:BBODY\r\nCHARSET:UTF-8\r\nLENGTH:%d\r\nBEGIN:MSG\r\n%s\r\nEND:MSG\r\n"
            "END:BBODY\r\nEND:BENV\r\nEND:BMSG\r\n") % (number, len(text.encode()) + 22, text)
    fd, tmp = tempfile.mkstemp(suffix=".bmsg")
    with os.fdopen(fd, "w") as f:
        f.write(bmsg)
    client, s = _session(addr, "map")
    try:
        mas = dbus.Interface(_bus().get_object(OBEX, s), "org.bluez.obex.MessageAccess1")
        mas.SetFolder("telecom/msg/outbox")
        t, _ = mas.PushMessage(tmp, "", {"Charset": "utf8", "Transparent": False, "Retry": True})
        _wait_transfer(t)
    finally:
        client.RemoveSession(s)
        os.unlink(tmp)


# ---------- Contacts ----------
def pull_contacts(addr):
    client, s = _session(addr, "pbap")
    tmp = tempfile.mktemp(suffix=".vcf")
    try:
        pb = dbus.Interface(_bus().get_object(OBEX, s), "org.bluez.obex.PhonebookAccess1")
        pb.Select("int", "pb")
        t, _ = pb.PullAll(tmp, {"Format": "vcard21"})
        _wait_transfer(t)
        return _parse_vcf(open(tmp, encoding="utf-8", errors="ignore").read())
    finally:
        client.RemoveSession(s)
        if os.path.exists(tmp):
            os.unlink(tmp)


def _parse_vcf(data):
    contacts, cur = [], None
    for line in data.splitlines():
        if line.startswith("BEGIN:VCARD"):
            cur = {"name": "", "numbers": []}
        elif line.startswith("FN") and cur is not None:
            cur["name"] = line.split(":", 1)[-1]
        elif line.startswith("TEL") and cur is not None:
            cur["numbers"].append(line.split(":", 1)[-1])
        elif line.startswith("END:VCARD") and cur:
            if cur["numbers"]:
                contacts.append(cur)
            cur = None
    return sorted(contacts, key=lambda c: c["name"].lower())
