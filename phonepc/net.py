"""Phone ka mobile data Bluetooth (PAN) se laptop par, aur laptop se WiFi hotspot."""
import secrets
import string
import subprocess

CONN = "phonepc-bt-internet"


def _random_password(n=12):
    """Random hotspot password (no shared default)."""
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(n))


def _nm(*args):
    r = subprocess.run(["nmcli", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or r.stdout.strip())
    return r.stdout.strip()


def internet_on(addr):
    names = _nm("-t", "-f", "NAME", "connection", "show").splitlines()
    if CONN not in names:
        _nm("connection", "add", "type", "bluetooth", "con-name", CONN,
            "bluetooth.bdaddr", addr, "bluetooth.type", "panu")
    return _nm("connection", "up", CONN)


def internet_off():
    return _nm("connection", "down", CONN)


def hotspot_on(ssid="PhonePC", password=None):
    password = password or _random_password()
    _nm("device", "wifi", "hotspot", "ssid", ssid, "password", password)
    return f"Hotspot ON. Name: {ssid}  Password: {password}"


def hotspot_off():
    return _nm("connection", "down", "Hotspot")
