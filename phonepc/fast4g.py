"""Fast 4G mode: keypad phone ka WiFi hotspot (ya USB tethering) se poori 4G speed.
Bluetooth sirf calls/SMS/USSD ke liye rehta hai. Windows aur Linux dono."""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from xml.sax.saxutils import escape

WIN = sys.platform == "win32"
NO_WINDOW = 0x08000000 if WIN else 0


def _run(args, timeout=30):
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, creationflags=NO_WINDOW,
                       errors="ignore")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def connect(ssid, password):
    if not ssid:
        raise RuntimeError("Settings me phone ke hotspot ka naam (SSID) daalein")
    if WIN:
        auth = "WPA2PSK" if password else "open"
        enc = "AES" if password else "none"
        key = (f"<sharedKey><keyType>passPhrase</keyType><protected>false</protected>"
               f"<keyMaterial>{escape(password)}</keyMaterial></sharedKey>") if password else ""
        xml = f"""<?xml version="1.0"?>
<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">
 <name>{escape(ssid)}</name>
 <SSIDConfig><SSID><name>{escape(ssid)}</name></SSID></SSIDConfig>
 <connectionType>ESS</connectionType><connectionMode>auto</connectionMode>
 <MSM><security><authEncryption><authentication>{auth}</authentication><encryption>{enc}</encryption>
 <useOneX>false</useOneX></authEncryption>{key}</security></MSM>
</WLANProfile>"""
        fd, path = tempfile.mkstemp(suffix=".xml")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(xml)
        try:
            _run(["netsh", "wlan", "add", "profile", f"filename={path}", "user=current"])
        finally:
            os.unlink(path)
        code, out = _run(["netsh", "wlan", "connect", f"name={ssid}", f"ssid={ssid}"])
    else:
        args = ["nmcli", "device", "wifi", "connect", ssid] + (["password", password] if password else [])
        code, out = _run(args, timeout=45)
    if code != 0:
        raise RuntimeError("Phone ke hotspot se connect nahi hua. Phone par hotspot ON hai? " + out.strip()[:150])
    for _ in range(15):
        if status().get("wifi") == ssid:
            return f"Fast 4G ON: {ssid} se connected"
        time.sleep(1)
    return "Connect ho raha hai…"


def disconnect():
    if WIN:
        _run(["netsh", "wlan", "disconnect"])
    else:
        _run(["nmcli", "device", "disconnect", _linux_wifi_dev() or "wlan0"])
    return "Fast 4G OFF"


def _linux_wifi_dev():
    code, out = _run(["nmcli", "-t", "-f", "DEVICE,TYPE", "device"])
    for l in out.splitlines():
        d, _, t = l.partition(":")
        if t == "wifi":
            return d
    return None


def status():
    st = {"wifi": None, "usb": usb_tether()}
    try:
        if WIN:
            code, out = _run(["netsh", "wlan", "show", "interfaces"])
            info = {}
            for l in out.splitlines():
                k, _, v = l.partition(":")
                info.setdefault(k.strip().lower(), v.strip())
            if info.get("state") == "connected":
                st["wifi"] = info.get("ssid")
                st["signal"] = info.get("signal")
                st["rate"] = info.get("receive rate (mbps)")
        else:
            code, out = _run(["nmcli", "-t", "-f", "ACTIVE,SSID,SIGNAL,RATE", "dev", "wifi"])
            for l in out.splitlines():
                p = l.split(":")
                if p[0] == "yes":
                    st["wifi"], st["signal"], st["rate"] = p[1], p[2] + "%", p[3] if len(p) > 3 else ""
    except Exception:
        pass
    return st


def usb_tether():
    """Phone USB cable se 'USB tethering' par ho to (RNDIS) adapter pehchano."""
    try:
        if WIN:
            code, out = _run(["powershell", "-NoProfile", "-Command",
                              "Get-NetAdapter | Where-Object { $_.Status -eq 'Up' -and $_.InterfaceDescription -match 'RNDIS|Remote NDIS|USB.*(Ethernet|Modem)' } | Select-Object -Expand Name"])
            return out.strip().splitlines()[0] if out.strip() else None
        code, out = _run(["ip", "-o", "link", "show", "up"])
        for l in out.splitlines():
            name = l.split(":")[1].strip()
            if name.startswith(("usb", "enx", "rndis")):
                return name
    except Exception:
        pass
    return None


def speed_test(nbytes=5_000_000):
    url = f"https://speed.cloudflare.com/__down?bytes={nbytes}"
    t = time.time()
    got = 0
    with urllib.request.urlopen(url, timeout=30) as r:
        while True:
            chunk = r.read(65536)
            if not chunk:
                break
            got += len(chunk)
    secs = max(time.time() - t, 0.001)
    return {"mbps": round(got * 8 / secs / 1e6, 1), "seconds": round(secs, 1)}
