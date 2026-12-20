"""Calls via oFono (Bluetooth HFP Hands-Free). Audio laptop ke mic/speaker par PipeWire chalata hai."""
import dbus

OFONO = "org.ofono"


def _bus():
    return dbus.SystemBus()


def modems():
    mgr = dbus.Interface(_bus().get_object(OFONO, "/"), "org.ofono.Manager")
    out = []
    for path, props in mgr.GetModems():
        out.append({"path": str(path), "name": str(props.get("Name", "")),
                    "online": bool(props.get("Online", False)),
                    "powered": bool(props.get("Powered", False))})
    return out


def _modem(path=None):
    ms = modems()
    if not ms:
        raise RuntimeError("Koi phone connect nahi. Bluetooth se phone pair/connect karein.")
    path = path or ms[0]["path"]
    m = dbus.Interface(_bus().get_object(OFONO, path), "org.ofono.Modem")
    p = m.GetProperties()
    if not p.get("Powered"):
        m.SetProperty("Powered", dbus.Boolean(True))
    return path


def _vcm(path=None):
    path = _modem(path)
    return dbus.Interface(_bus().get_object(OFONO, path), "org.ofono.VoiceCallManager")


def dial(number, path=None):
    return str(_vcm(path).Dial(number, "default"))


def list_calls(path=None):
    res = []
    for cpath, props in _vcm(path).GetCalls():
        res.append({"path": str(cpath),
                    "number": str(props.get("LineIdentification", "")),
                    "state": str(props.get("State", ""))})
    return res


def _call(cpath):
    return dbus.Interface(_bus().get_object(OFONO, cpath), "org.ofono.VoiceCall")


def answer(cpath):
    _call(cpath).Answer()


def hangup(cpath):
    _call(cpath).Hangup()


def hangup_all(path=None):
    _vcm(path).HangupAll()


def send_dtmf(tones, path=None):
    _vcm(path).SendTones(tones)


def network_info(path=None):
    path = _modem(path)
    try:
        nr = dbus.Interface(_bus().get_object(OFONO, path), "org.ofono.NetworkRegistration")
        p = nr.GetProperties()
        return {"operator": str(p.get("Name", "")), "status": str(p.get("Status", "")),
                "strength": int(p.get("Strength", 0))}
    except dbus.DBusException:
        return {}


# ---------- Call controls ----------
def hold_swap(path=None):
    """Active call hold / held call wapas (call waiting me bhi)."""
    _vcm(path).SwapCalls()


def hold_and_answer(path=None):
    _vcm(path).HoldAndAnswer()


def merge(path=None):
    """Conference: sab calls aik saath."""
    return [str(p) for p in _vcm(path).CreateMultiparty()]


def _iface(name, path=None):
    path = _modem(path)
    return dbus.Interface(_bus().get_object(OFONO, path), name)


def set_mute(muted, path=None):
    try:
        _iface("org.ofono.CallVolume", path).SetProperty("Muted", dbus.Boolean(muted))
    except dbus.DBusException:
        import subprocess
        subprocess.run(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "1" if muted else "0"])


def set_volume(percent, path=None):
    percent = max(0, min(100, int(percent)))
    try:
        _iface("org.ofono.CallVolume", path).SetProperty("SpeakerVolume", dbus.Byte(percent))
    except dbus.DBusException:
        import subprocess
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{percent}%"])


def phone_battery(path=None):
    """Phone ki battery (0-100) HFP se."""
    try:
        lvl = int(_iface("org.ofono.Handsfree", path).GetProperties().get("BatteryChargeLevel", -1))
        return lvl * 20 if lvl >= 0 else None
    except dbus.DBusException:
        return None
