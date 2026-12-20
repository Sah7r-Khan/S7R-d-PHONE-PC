"""S7R-d Doctor: har zaroori cheez check karta hai aur jo kharab ho use khud theek karta hai.
CLI:  python -m phonepc.doctor            (check + fix)
      python -m phonepc.doctor --admin    (sirf admin wale fixes; app khud chalati hai)"""
import json
import os
import socket
import subprocess
import sys
import time

WIN = sys.platform == "win32"
CFG = os.path.expanduser("~/.phonepc.json")
NO_WINDOW = 0x08000000 if WIN else 0
PY_DIR = os.path.dirname(sys.executable)


def cfg():
    try:
        return json.load(open(CFG))
    except Exception:
        return {}


def save_cfg(c):
    json.dump(c, open(CFG, "w"))


def _run(args, timeout=60):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, creationflags=NO_WINDOW, errors="ignore")
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 1, str(e)


def _ps(cmd, timeout=60):
    return _run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd], timeout)


def run_as_admin(args):
    """UAC prompt ke saath python helper chalao aur khatam hone ka intezar karo."""
    import ctypes
    from ctypes import wintypes

    class SEI(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sei = SEI(cbSize=ctypes.sizeof(SEI), fMask=0x40, lpVerb="runas", lpFile=sys.executable,
              lpParameters=" ".join(args), lpDirectory=here, nShow=0)
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)):
        return False
    ctypes.windll.kernel32.WaitForSingleObject(sei.hProcess, 120000)
    ctypes.windll.kernel32.CloseHandle(sei.hProcess)
    return True


# ---------------- individual checks ----------------
def check_packages(fix=True):
    missing = []
    for mod, pkg in (("flask", "flask"), ("serial", "pyserial"), ("plyer", "plyer"), ("webview", "pywebview"), ("psutil", "psutil")):
        try:
            __import__(mod)
        except Exception:
            missing.append(pkg)
    if missing and fix:
        wh = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "offline", "wheels")
        code = 1
        if os.path.isdir(wh):
            code, out = _run([sys.executable, "-m", "pip", "install", "--no-index", "--find-links", wh, "--quiet", *missing], 600)
        if code != 0:
            code, out = _run([sys.executable, "-m", "pip", "install", "--quiet", *missing], 600)
        if code != 0:
            _run([sys.executable, "-m", "pip", "install", "--user", "--quiet", *missing], 600)
        return {"name": "Python tools", "ok": True, "fixed": True, "msg": "Install kiye: " + ", ".join(missing)}
    return {"name": "Python tools", "ok": not missing, "msg": "Sab mojood" if not missing else "Missing: " + ", ".join(missing)}


def add_user_path(dirs):
    """User PATH me folders add (Windows registry), aur abhi ke process me bhi."""
    if not WIN:
        return []
    import winreg
    added = []
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as k:
        try:
            cur, typ = winreg.QueryValueEx(k, "Path")
        except FileNotFoundError:
            cur, typ = "", winreg.REG_EXPAND_SZ
        parts = [p for p in cur.split(";") if p]
        low = [os.path.expandvars(p).rstrip("\\").lower() for p in parts]
        for d in dirs:
            if d and os.path.isdir(d) and d.rstrip("\\").lower() not in low:
                parts.append(d)
                added.append(d)
        if added:
            winreg.SetValueEx(k, "Path", 0, typ, ";".join(parts))
    for d in added:
        os.environ["PATH"] = os.environ.get("PATH", "") + ";" + d
    if added:   # baqi programs ko batao ke PATH badla
        import ctypes
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 2, 3000, None)
    return added


def set_user_env(name, value):
    if not WIN:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_WRITE) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
    os.environ[name] = value


def check_path(fix=True):
    from . import android_engine as droid
    dirs = [PY_DIR, os.path.join(PY_DIR, "Scripts"), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
    if droid.installed():
        dirs += [os.path.join(droid.SDK, "platform-tools"), os.path.join(droid.SDK, "emulator")]
        if fix:
            set_user_env("ANDROID_SDK_ROOT", droid.SDK)
            set_user_env("ANDROID_AVD_HOME", droid.AVD_HOME)
            jre = os.path.join(droid.ROOT, "jre")
            if os.path.isdir(jre):
                set_user_env("JAVA_HOME", jre)
                dirs.append(os.path.join(jre, "bin"))
    added = add_user_path(dirs) if fix else []
    return {"name": "PATH / environment", "ok": True, "fixed": bool(added),
            "msg": ("Add kiye: " + "; ".join(added)) if added else "Theek hai"}


def check_bt_service(fix=True):
    if not WIN:
        code, out = _run(["systemctl", "is-active", "bluetooth"])
        return {"name": "Bluetooth service", "ok": out.strip() == "active", "msg": out.strip()}
    code, out = _ps("(Get-Service bthserv).Status")
    if out.strip() == "Running":
        return {"name": "Bluetooth service", "ok": True, "msg": "Chal rahi hai"}
    if fix:
        run_as_admin(["-m", "phonepc.doctor", "--admin"])
        code, out = _ps("(Get-Service bthserv).Status")
        return {"name": "Bluetooth service", "ok": out.strip() == "Running", "fixed": True, "msg": "Start ki: " + out.strip()}
    return {"name": "Bluetooth service", "ok": False, "msg": out.strip()}


def _port_ok(port):
    import serial
    try:
        with serial.Serial(port, 115200, timeout=0.5, write_timeout=2) as s:
            s.write(b"AT\r")
            end, buf = time.time() + 4, b""
            while time.time() < end and b"OK" not in buf:
                buf += s.read(64)
            return b"OK" in buf
    except Exception:
        return False


def fix_com_port(fix=True, allow_admin=True):
    """COM port: kaam kar raha hai? warna dhoondo, warna phone par SPP/DUN ON kar ke khud banao."""
    from . import win_setup, bt_win
    from .at_modem import modem
    c = cfg()
    if c.get("phone_addr") and modem.connected():
        return {"name": "Phone COM port", "ok": True, "msg": c["phone_addr"] + " connected"}
    modem.close()
    if str(c.get("phone_addr", "")).startswith("HFP:"):
        try:
            modem.ensure(c["phone_addr"])
            return {"name": "Phone (Hands-Free mode)", "ok": True, "msg": c["phone_addr"][4:] + " connected (calls mode)"}
        except Exception:
            pass
    elif c.get("phone_addr") and _port_ok(c["phone_addr"]):
        return {"name": "Phone COM port", "ok": True, "msg": c["phone_addr"] + " jawab de raha hai"}
    good = [p for p in win_setup.scan_ports() if p["ok"]]
    if not good and fix:
        phones = bt_win.phones()
        if not phones:
            win_setup.open_bluetooth()
            return {"name": "Phone COM port", "ok": False,
                    "msg": "Koi paired phone nahi. Bluetooth settings khul gayi hain: phone pair karein, phir Doctor dobara chalayein."}
        codes = {}
        for ph in phones:
            codes[ph["name"]] = bt_win.enable_services(ph)
        if any(5 in v.values() for v in codes.values()) and allow_admin:
            run_as_admin(["-m", "phonepc.doctor", "--admin"])
        for _ in range(6):          # Windows ko driver lagane ka waqt
            time.sleep(3)
            good = [p for p in win_setup.scan_ports() if p["ok"]]
            if good:
                break
        if not good:
            hf = try_hfp(phones, allow_admin)
            if hf["ok"]:
                return hf
            no_spp = all(v.get("SPP") == 1060 for v in codes.values())
            return {"name": "Phone COM port", "ok": False,
                    "msg": "Phone me Serial Port (SPP) service nahi mili. Ye phone COM port support nahi karta." if no_spp
                    else f"Port nahi bana ({codes}). Phone ka Bluetooth band/on karke Doctor dobara chalayein."}
    if good:
        c["phone_addr"] = good[0]["port"]
        save_cfg(c)
        return {"name": "Phone COM port", "ok": True, "fixed": True, "msg": f"{good[0]['port']} khud set kiya ({good[0].get('info') or 'phone'})"}
    return {"name": "Phone COM port", "ok": False, "msg": "Nahi mila"}


def try_hfp(phones, allow_admin=True):
    """COM port nahi bana: phone ke Hands-Free (HFP) se seedha judne ki koshish (calls mode)."""
    from . import bt_win, hfp_link
    from .at_modem import modem
    if not hfp_link.available():
        return {"name": "Phone (Hands-Free mode)", "ok": False, "msg": "Python Bluetooth socket support nahi"}
    errs = []
    for ph in phones:
        port = "HFP:" + ph["address"]
        for attempt in (1, 2):
            try:
                modem.close()
                modem.fail_at = 0
                modem.ensure(port)
                c = cfg()
                c["phone_addr"] = port
                save_cfg(c)
                return {"name": "Phone (Hands-Free mode)", "ok": True, "fixed": True,
                        "msg": f"{ph['name']}: COM port nahi, lekin Hands-Free se juda. Calls laptop se control honge "
                               "(awaaz phone par rahegi). SMS/contacts is phone se nahi aate."}
            except Exception as e:
                errs.append(str(e)[:120])
                if attempt == 1:
                    # Windows ka apna Hands-Free driver phone ko pakde hue hai: use band karo
                    rc = bt_win.set_service(ph, bt_win.HFP_AG, False)
                    if rc == 5 and allow_admin:
                        run_as_admin(["-m", "phonepc.doctor", "--admin"])
                    time.sleep(4)
    return {"name": "Phone (Hands-Free mode)", "ok": False, "msg": "Hands-Free se bhi nahi juda: " + (errs[-1] if errs else "")}


def check_dun(fix=True):
    from . import win_setup
    name, port = win_setup._dun_modem()
    if not name:
        return {"name": "Bluetooth modem (data)", "ok": False, "msg": "Phone DUN support nahi karta. Fast 4G (phone hotspot) use karein."}
    pbk = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Network", "Connections", "Pbk", "rasphone.pbk")
    has = os.path.exists(pbk) and f"[{win_setup.DUN_NAME}]" in open(pbk, encoding="utf-8", errors="ignore").read()
    if not has and fix:
        win_setup.setup_internet()
        return {"name": "Bluetooth modem (data)", "ok": True, "fixed": True, "msg": "Dial-up connection khud banaya"}
    return {"name": "Bluetooth modem (data)", "ok": True, "msg": name}


def check_internet():
    try:
        socket.create_connection(("1.1.1.1", 443), 4).close()
        return {"name": "Internet", "ok": True, "msg": "Connected"}
    except OSError:
        return {"name": "Internet", "ok": False, "msg": "Nahi hai (Fast 4G ya Mobile data ON karein)"}


def check_android():
    from . import android_engine as droid
    return {"name": "Android engine (Play Store)", "ok": droid.installed(),
            "msg": "Installed" if droid.installed() else "Install nahi (Apps tab se kar sakte hain)", "optional": True}


def run_all(fix=True):
    checks = [check_packages, check_path]
    if WIN:
        checks += [check_bt_service, fix_com_port, check_dun]
    checks += [check_internet]
    if WIN:
        checks += [check_android]
    out = []
    for ch in checks:
        try:
            out.append(ch(fix) if ch not in (check_internet, check_android) else ch())
        except Exception as e:
            out.append({"name": ch.__name__.replace("check_", "").replace("_", " "), "ok": False, "msg": "Error: " + str(e)[:150]})
    return out


def admin_fixes():
    """Admin wale kaam: Bluetooth service on, phones par SPP/DUN enable."""
    _ps("Set-Service bthserv -StartupType Automatic; Start-Service bthserv")
    try:
        from . import bt_win
        for ph in bt_win.phones():
            r = bt_win.enable_services(ph)
            if r.get("SPP") == 1060:       # COM port wala phone nahi: HFP mode ke liye Windows ka HF band
                bt_win.set_service(ph, bt_win.HFP_AG, False)
    except Exception:
        pass


if __name__ == "__main__":
    if "--admin" in sys.argv:
        admin_fixes()
    else:
        for r in run_all(fix=True):
            mark = "OK " if r["ok"] else ("-- " if r.get("optional") else "XX ")
            print(f"{mark}{r['name']}: {r['msg']}" + ("  [FIXED]" if r.get("fixed") else ""))
