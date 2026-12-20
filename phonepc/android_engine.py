"""Android engine: official Android Emulator (Google Play image) ko S7R-d app se chalana.
Play Store, Android apps ki list, app kholna, Google account add karna."""
import os
import subprocess
import sys
import time

WIN = sys.platform == "win32"
ROOT = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~/.local/share")), "S7R-d-PHONE-PC", "android")
SDK = os.path.join(ROOT, "sdk")
AVD_HOME = os.path.join(ROOT, "avd")
NO_WINDOW = 0x08000000 if WIN else 0
EXE = ".exe" if WIN else ""
ADB = os.path.join(SDK, "platform-tools", "adb" + EXE)
EMU = os.path.join(SDK, "emulator", "emulator" + EXE)

# Mashhoor apps ke naam (package -> label)
KNOWN = {"com.whatsapp": "WhatsApp", "com.whatsapp.w4b": "WhatsApp Business", "com.techlogix.mobilinkcustomer": "JazzCash",
         "pk.com.telenor.phoenix": "Easypaisa", "com.facebook.katana": "Facebook", "com.instagram.android": "Instagram",
         "com.zhiliaoapp.musically": "TikTok", "com.google.android.youtube": "YouTube", "com.snapchat.android": "Snapchat",
         "org.telegram.messenger": "Telegram", "com.imo.android.imoim": "imo", "com.android.vending": "Play Store",
         "com.android.chrome": "Chrome", "com.google.android.gm": "Gmail", "com.google.android.apps.maps": "Maps",
         "com.daraz.android": "Daraz", "com.careem.acma": "Careem", "com.facebook.orca": "Messenger"}


def _env():
    e = dict(os.environ, ANDROID_SDK_ROOT=SDK, ANDROID_AVD_HOME=AVD_HOME)
    return e


def installed():
    return os.path.exists(EMU) and os.path.exists(os.path.join(AVD_HOME, "S7R-d.ini"))


def _adb(*args, timeout=20):
    r = subprocess.run([ADB, *args], capture_output=True, text=True, timeout=timeout, env=_env(),
                       creationflags=NO_WINDOW, errors="ignore")
    return r.stdout.strip()


def running():
    if not installed():
        return False
    try:
        out = _adb("devices")
        return any(l.startswith("emulator-") and l.endswith("device") for l in out.splitlines())
    except Exception:
        return False


def booted():
    return running() and _adb("shell", "getprop", "sys.boot_completed") == "1"


def install_engine():
    """Bada download (~4 GB): alag console window me chalta hai taake progress nazar aaye."""
    if not WIN:
        raise RuntimeError("Linux par Android apps ke liye Waydroid install karein: sudo apt install waydroid")
    here = os.path.dirname(os.path.abspath(__file__))
    script = os.path.join(here, "..", "installer", "android-engine.ps1")
    if not os.path.exists(script):
        script = os.path.join(here, "android-engine.ps1")
    subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-NoExit", "-File", script],
                     creationflags=0x00000010)  # CREATE_NEW_CONSOLE
    return "Android engine install shuru (alag window me progress dekhein)"


def start():
    if not installed():
        raise RuntimeError("NOT_INSTALLED")
    if not running():
        subprocess.Popen([EMU, "-avd", "S7R-d", "-no-boot-anim", "-netdelay", "none", "-netspeed", "full"],
                         env=_env(), creationflags=NO_WINDOW)
        try:
            from . import splash
            splash.launch("android")      # S7R-d [Built Different] boot screen, boot hone tak
        except Exception:
            pass
    return "Android shuru ho raha hai (pehli dafa 1-2 minute)"


def _wait_boot(timeout=180):
    end = time.time() + timeout
    while time.time() < end:
        if booted():
            return True
        time.sleep(3)
    raise RuntimeError("Android abhi boot ho raha hai, thori dair baad dobara dabayein")


def launch(pkg):
    start()
    _wait_boot()
    _adb("shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")
    return f"{KNOWN.get(pkg, pkg)} khul raha hai"


def play_store(query=None):
    start()
    _wait_boot()
    if query:
        _adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", f"market://search?q={query}")
    else:
        _adb("shell", "monkey", "-p", "com.android.vending", "-c", "android.intent.category.LAUNCHER", "1")
    return "Play Store khul raha hai"


def add_google_account():
    start()
    _wait_boot()
    _adb("shell", "am", "start", "-a", "android.settings.ADD_ACCOUNT_SETTINGS")
    return "Android me account add karne ki screen khul gayi"


def accounts():
    if not booted():
        return []
    out = _adb("shell", "dumpsys", "account")
    res = []
    for l in out.splitlines():
        l = l.strip()
        if l.startswith("Account {name="):
            name = l.split("name=", 1)[1].split(",", 1)[0]
            typ = l.split("type=", 1)[1].rstrip("}") if "type=" in l else ""
            res.append({"name": name, "type": typ})
    return res


def apps():
    if not booted():
        return []
    out = _adb("shell", "pm", "list", "packages", "-3")
    pkgs = sorted({l.replace("package:", "").strip() for l in out.splitlines() if l.startswith("package:")})
    res = []
    for p in pkgs:
        label = KNOWN.get(p) or p.split(".")[-1].replace("_", " ").title()
        res.append({"pkg": p, "name": label})
    return res


def status():
    return {"installed": installed(), "running": running(), "booted": booted() if running() else False}
