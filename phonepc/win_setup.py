"""S7R-d [PHONE-PC] Windows setup helpers: phone ka COM port khud dhoondna, dial-up internet banana, hotspot."""
import os
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DUN_NAME = "PHONE-PC Internet"
NO_WINDOW = 0x08000000


def _ps(script, timeout=60):
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                       capture_output=True, text=True, timeout=timeout, creationflags=NO_WINDOW)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def open_bluetooth():
    os.startfile("ms-settings:bluetooth")


def open_com_ports():
    """Bluetooth 'COM Ports' tab (jahan outgoing port add hota hai)."""
    subprocess.Popen(["rundll32.exe", "shell32.dll,Control_RunDLL", "bthprops.cpl,,2"])


def scan_ports():
    """Tamam Bluetooth COM ports ko AT bhej kar test karta hai. Jo jawab de wo phone hai."""
    import serial
    from serial.tools import list_ports
    out = []
    for p in list_ports.comports():
        desc = f"{p.description} {p.hwid}"
        if "BTHENUM" not in desc.upper() and "BLUETOOTH" not in desc.upper():
            continue
        ok, info = False, ""
        try:
            with serial.Serial(p.device, 115200, timeout=0.5, write_timeout=2) as s:
                s.write(b"AT\r")
                end, buf = time.time() + 4, b""
                while time.time() < end and b"OK" not in buf:
                    buf += s.read(64)
                ok = b"OK" in buf
                if ok:
                    s.write(b"AT+CGMM\r")
                    time.sleep(1)
                    info = s.read(200).decode("latin-1").replace("OK", "").strip()
        except Exception as e:
            info = str(e)[:80]
        out.append({"port": p.device, "desc": p.description, "ok": ok, "info": info})
    return out


def _dun_modem():
    code, out, _ = _ps("Get-CimInstance Win32_POTSModem | Where-Object { $_.Name -like '*Bluetooth*' } | "
                       "ForEach-Object { $_.Name + '|' + $_.AttachedTo }")
    lines = [l for l in out.splitlines() if "|" in l]
    if not lines:
        return None, None
    name, port = lines[0].split("|", 1)
    return name.strip(), port.strip()


def setup_internet(apn_number="*99#"):
    """Phone ke Bluetooth modem (DUN) se Windows dial-up connection khud banata hai."""
    name, port = _dun_modem()
    if not name:
        raise RuntimeError("Phone me Bluetooth modem (Dial-up Networking) nahi mila. "
                           "Phone pair karein aur Bluetooth > Devices and Printers me phone > Properties > Services me 'Dial-up Networking' ✔ karein.")
    pbk_dir = os.path.join(os.environ["APPDATA"], "Microsoft", "Network", "Connections", "Pbk")
    os.makedirs(pbk_dir, exist_ok=True)
    pbk = os.path.join(pbk_dir, "rasphone.pbk")
    old = open(pbk, encoding="utf-8", errors="ignore").read() if os.path.exists(pbk) else ""
    # purani entry hatao
    parts, keep, skip = old.splitlines(), [], False
    for l in parts:
        if l.startswith("["):
            skip = l.strip() == f"[{DUN_NAME}]"
        if not skip:
            keep.append(l)
    entry = f"""
[{DUN_NAME}]
Encoding=1
Type=1
AutoLogon=0
DialParamsUID=0
IpPrioritizeRemote=1
IpHeaderCompression=1
PreviewUserPw=0
PreviewDomain=0
PreviewPhoneNumber=0
ShowDialingProgress=0
DialMode=0
RedialAttempts=3
RedialSeconds=10
IdleDisconnectSeconds=0

NETCOMPONENTS=
ms_msclient=1
ms_server=1

MEDIA=serial
Port={port}
Device={name}
ConnectBPS=115200
HwFlowControl=1
Protocol=1
Compression=1

DEVICE=modem
PhoneNumber={apn_number}
"""
    open(pbk, "w", encoding="utf-8").write("\n".join(keep).rstrip() + "\n" + entry)
    return f"'{DUN_NAME}' ban gaya ({name})"


def internet_on():
    r = subprocess.run(["rasdial", DUN_NAME, "", ""], capture_output=True, text=True, creationflags=NO_WINDOW)
    if r.returncode != 0:
        if "623" in r.stdout or "cannot find the phone book entry" in r.stdout.lower():
            setup_internet()
            r = subprocess.run(["rasdial", DUN_NAME, "", ""], capture_output=True, text=True, creationflags=NO_WINDOW)
        if r.returncode != 0:
            raise RuntimeError("Internet connect nahi hua: " + (r.stdout.strip().splitlines() or ["?"])[-1])
    return "Mobile data ON"


def internet_off():
    subprocess.run(["rasdial", DUN_NAME, "/disconnect"], capture_output=True, text=True, creationflags=NO_WINDOW)
    return "Mobile data OFF"


def hotspot(action, ssid="S7R-d PHONE-PC", password=None):
    password = password or ""
    if action == "on" and not password:
        raise RuntimeError("Hotspot password required")
    if len(password) < 8:
        raise RuntimeError("Hotspot password kam az kam 8 characters ka ho")
    script = os.path.join(HERE, "hotspot.ps1")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script,
                        "-Action", action, "-Ssid", ssid, "-Pass", password],
                       capture_output=True, text=True, timeout=60, creationflags=NO_WINDOW)
    out = (r.stdout or "").strip()
    if r.returncode != 0 or (action == "on" and not out.startswith("Success")):
        raise RuntimeError("Hotspot: " + (out or r.stderr.strip()[:200]))
    return out
