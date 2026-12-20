"""S7R-d [PHONE-PC]: laptop ko smartphone banao. UI http://127.0.0.1:8765"""
import json
import re
import os
import time
from flask import Flask, jsonify, request, render_template
from . import watcher, sim, fast4g, doctor, extras, events, master, android_engine as droid
from .backend import calls, obex, net, WINDOWS

CFG = os.path.expanduser("~/.phonepc.json")
HERE = os.path.dirname(os.path.abspath(__file__))
REACT = os.path.join(HERE, "static", "app")
app = Flask(__name__, static_folder=os.path.join(REACT, "assets"), static_url_path="/assets")


def cfg():
    try:
        return json.load(open(CFG))
    except Exception:
        return {}


def addr():
    a = cfg().get("phone_addr")
    if WINDOWS and a:
        calls.PORT["value"] = a
    if not a:
        raise RuntimeError("Pehle Settings me phone ka Bluetooth address (XX:XX:..) daalein.")
    return a


def safe(fn):
    def w(*a, **k):
        try:
            return jsonify({"ok": True, "data": fn(*a, **k)})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 400
    w.__name__ = fn.__name__
    return w


@app.get("/")
def index():
    from flask import send_from_directory
    if os.path.exists(os.path.join(REACT, "index.html")) and request.args.get("ui") != "classic":
        return send_from_directory(REACT, "index.html")
    return classic()


@app.get("/favicon.ico")
def favicon():
    from flask import Response
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#007aff"/><text x="32" y="42" font-size="26" text-anchor="middle" fill="#fff" font-family="Arial" font-weight="bold">S7</text></svg>'
    return Response(svg, mimetype="image/svg+xml")


@app.get("/classic")
def classic():
    c = cfg()
    classic_theme = c.get("theme", "") if c.get("theme") != "win11" else "ios26"   # classic UI me Fluent nahi
    return render_template("index.html", addr=c.get("phone_addr", ""), theme=classic_theme, windows=WINDOWS,
                           at_port=c.get("at_port", ""), quick=json.dumps(c.get("quick", [])))


def _sim_port():
    c = cfg()
    sim.PORT["value"] = c.get("phone_addr") if WINDOWS else c.get("at_port")


# ---------- Setup wizard (Windows) ----------
@app.post("/api/setup/bluetooth")
@safe
def setup_bt():
    from . import win_setup
    win_setup.open_bluetooth()


@app.post("/api/setup/comports")
@safe
def setup_com():
    from . import win_setup
    win_setup.open_com_ports()


@app.post("/api/setup/scan")
@safe
def setup_scan():
    from . import win_setup
    from .at_modem import modem
    modem.close()
    r = doctor.fix_com_port(fix=True)       # dhoondo, warna SPP/DUN ON kar ke COM port khud banao
    chosen = cfg().get("phone_addr") if r["ok"] else None
    if chosen:
        calls.PORT["value"] = chosen
    ports = win_setup.scan_ports() if not chosen else [{"port": chosen, "ok": True, "info": r["msg"]}]
    return {"ports": ports, "chosen": chosen, "msg": r["msg"]}


@app.get("/api/doctor")
@safe
def run_doctor():
    from .at_modem import modem
    res = doctor.run_all(fix=request.args.get("fix", "1") == "1")
    if WINDOWS:
        calls.PORT["value"] = cfg().get("phone_addr")
    return res


@app.post("/api/setup/internet")
@safe
def setup_internet():
    from . import win_setup
    return win_setup.setup_internet()


# ---------- Fast 4G (phone ka WiFi hotspot / USB) ----------
@app.get("/api/fast4g")
@safe
def fast_status():
    c = cfg()
    st = fast4g.status()
    st["enabled"] = bool(c.get("fast_on"))
    st["ssid"] = c.get("fast_ssid", "")
    return st


@app.post("/api/fast4g/<state>")
@safe
def fast_toggle(state):
    c = cfg()
    j = request.get_json(silent=True) or {}
    if "ssid" in j:
        c["fast_ssid"], c["fast_pass"] = j["ssid"].strip(), j.get("password", "")
    c["fast_on"] = state == "on"
    json.dump(c, open(CFG, "w"))
    if state == "on":
        if fast4g.usb_tether():
            return "USB tethering se Fast 4G chal raha hai"
        return fast4g.connect(c.get("fast_ssid"), c.get("fast_pass", ""))
    return fast4g.disconnect()


@app.get("/api/speedtest")
@safe
def speedtest():
    return fast4g.speed_test()


# ---------- Android engine / Play Store ----------
@app.get("/api/android/status")
@safe
def droid_status():
    return droid.status()


@app.post("/api/android/<action>")
@safe
def droid_action(action):
    j = request.get_json(silent=True) or {}
    if action == "install":
        return droid.install_engine()
    if action == "start":
        return droid.start()
    if action == "playstore":
        return droid.play_store(j.get("q"))
    if action == "launch":
        return droid.launch(j["pkg"])
    if action == "addaccount":
        return droid.add_google_account()
    raise RuntimeError("Unknown")


@app.get("/api/android/apps")
@safe
def droid_apps():
    return droid.apps()


@app.get("/api/accounts")
@safe
def accounts():
    return {"android": droid.accounts()}


@app.post("/api/open")
@safe
def open_thing():
    import subprocess
    import sys
    import webbrowser
    j = request.get_json(silent=True) or {}
    what = j.get("what")
    if what == "files":
        home = os.path.expanduser("~")
        if sys.platform == "win32":
            os.startfile(home)
        else:
            subprocess.Popen(["xdg-open", home])
        return "Files"
    url = j.get("url", "")
    if not url.startswith(("https://", "http://", "ms-settings:")):
        raise RuntimeError("Ghalat link")
    if url.startswith("ms-settings:") and sys.platform == "win32":
        os.startfile(url)
    else:
        webbrowser.open(url)
    return "Khul gaya"


@app.post("/api/mmi")
@safe
def mmi():
    _sim_port()
    return sim.mmi(request.json["code"])


@app.post("/api/ussd/reply")
@safe
def ussd_reply():
    _sim_port()
    return sim.ussd_reply(request.json["text"])


@app.post("/api/ussd/cancel")
@safe
def ussd_cancel():
    _sim_port()
    sim.ussd_cancel()


@app.get("/api/sim")
@safe
def sim_info():
    _sim_port()
    return sim.sim_info()


@app.post("/api/sim/pin")
@safe
def sim_pin():
    _sim_port()
    sim.unlock_pin(request.json["pin"])


@app.post("/api/config")
@safe
def set_config():
    c = cfg()
    j = request.get_json(silent=True) or {}
    if "phone_addr" in j:
        c["phone_addr"] = j["phone_addr"].strip().upper()
    if "at_port" in j:
        c["at_port"] = j["at_port"].strip()
    for k in ("fast_ssid", "fast_pass", "fast_on"):
        if k in j:
            c[k] = j[k]
    if isinstance(j.get("ui"), dict):
        c.setdefault("ui", {}).update(j["ui"])
    if "quick" in j:
        c["quick"] = j["quick"]
    if j.get("theme") in ("ios", "android", "ios26", "android16", "win11"):
        c["theme"] = j["theme"]
    json.dump(c, open(CFG, "w")); return c


@app.get("/api/config")
@safe
def get_config():
    c = cfg()
    return {"phone_addr": c.get("phone_addr", ""), "theme": c.get("theme", ""), "ui": c.get("ui", {}),
            "quick": c.get("quick", []), "windows": WINDOWS, "at_port": c.get("at_port", ""),
            "fast_ssid": c.get("fast_ssid", ""), "version": "4.0"}


@app.get("/api/events")
def sse():
    """Realtime: har second status + watcher ke events (call, sms, otp...)."""
    from flask import Response, stream_with_context
    import queue as _q

    def gen():
        q = events.subscribe()
        last = 0
        try:
            yield "retry: 2000\n\n"
            while True:
                if time.time() - last >= 1:
                    last = time.time()
                    try:
                        data = status_data()
                    except Exception as e:
                        data = {"error": str(e), "modems": [], "calls": []}
                    yield "event: status\ndata: " + json.dumps(data) + "\n\n"
                try:
                    evt = q.get(timeout=0.5)
                    yield f"event: {evt['type']}\ndata: " + json.dumps(evt) + "\n\n"
                except _q.Empty:
                    pass
        finally:
            events.unsubscribe(q)
    return Response(stream_with_context(gen()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/master")
@safe
def master_info():
    return master.info(cfg())


@app.post("/api/master/clean")
@safe
def master_clean():
    return master.clean()


_ST = {"t": 0, "data": None, "slow_t": 0, "net": {}, "bat": None}
_ST_LOCK = __import__("threading").Lock()


def status_data():
    """Cache: kai clients/threads aik saath poochein to bhi phone par AT commands kam jayen."""
    with _ST_LOCK:
        if _ST["data"] is not None and time.time() - _ST["t"] < 0.8:
            return _ST["data"]
        d = _status_raw()
        _ST.update(t=time.time(), data=d)
        return d


def _status_raw():
    if WINDOWS:
        calls.PORT["value"] = cfg().get("phone_addr")
    m = calls.modems()
    cl = calls.list_calls() if m else []
    for x in cl:
        x["blocked"] = x["state"] in ("incoming", "waiting") and extras.is_blocked(x["number"], extras.in_contacts)
    if m and time.time() - _ST["slow_t"] > 15:      # signal/battery har 15 sec
        _ST["slow_t"] = time.time()
        try:
            _ST["net"], _ST["bat"] = calls.network_info(), calls.phone_battery()
        except Exception:
            pass
    if not m:
        _ST["slow_t"] = 0
    return {"modems": m, "otp": extras.last_otp if time.time() - extras.last_otp["time"] < 120 else None,
            "network": _ST["net"] if m else {}, "battery": _ST["bat"] if m else None, "calls": cl}


@app.get("/api/status")
@safe
def status():
    return status_data()


def _old_status():
    if WINDOWS:
        calls.PORT["value"] = cfg().get("phone_addr")
    m = calls.modems()
    cl = calls.list_calls() if m else []
    for x in cl:
        x["blocked"] = x["state"] in ("incoming", "waiting") and extras.is_blocked(x["number"], extras.in_contacts)
    return {"modems": m, "otp": extras.last_otp if time.time() - extras.last_otp["time"] < 120 else None, "network": calls.network_info() if m else {},
            "battery": calls.phone_battery() if m else None,
            "calls": cl}


@app.post("/api/mute")
@safe
def mute():
    calls.set_mute(bool(request.json["muted"]))


@app.post("/api/volume")
@safe
def volume():
    calls.set_volume(request.json["value"])


@app.post("/api/hold")
@safe
def hold():
    calls.hold_swap()


@app.post("/api/hold_answer")
@safe
def hold_answer():
    calls.hold_and_answer()


@app.post("/api/merge")
@safe
def merge():
    return calls.merge()


@app.get("/api/history")
@safe
def history():
    return watcher.history()


@app.delete("/api/history")
@safe
def clear_history():
    watcher.clear_history()


@app.post("/api/dial")
@safe
def dial():
    return calls.dial(request.json["number"])


@app.post("/api/answer")
@safe
def answer():
    calls.answer(request.json["path"])


@app.post("/api/hangup")
@safe
def hangup():
    p = (request.get_json(silent=True) or {}).get("path")
    calls.hangup(p) if p else calls.hangup_all()


@app.post("/api/dtmf")
@safe
def dtmf():
    calls.send_dtmf(request.json["tones"])


@app.get("/api/sms")
@safe
def sms_list():
    return obex.list_sms(addr(), request.args.get("folder", "inbox"))


@app.post("/api/sms")
@safe
def sms_send():
    obex.send_sms(addr(), request.json["number"], request.json["text"])


@app.get("/api/contacts")
@safe
def contacts():
    """Phone/SIM se contacts la kar local list me milao, aur poori list do."""
    return extras.merge_contacts(obex.pull_contacts(addr()))


@app.get("/api/contacts/local")
@safe
def contacts_local():
    return extras.local_contacts()


@app.post("/api/contacts/local")
@safe
def contacts_save():
    j = request.get_json(silent=True) or {}
    lst = extras.upsert_contact(j["name"], j.get("numbers", []), j.get("old_name"))
    if j.get("sim") and WINDOWS:
        from .at_modem import modem
        calls.PORT["value"] = cfg().get("phone_addr")
        calls._m()
        modem.cmd('AT+CPBS="SM"')
        from .at_modem import safe_number
        n = safe_number(j["numbers"][0])
        nm = re.sub(r'["\r\n\x1a\x1b]', "", j["name"])[:14]
        modem.cmd(f'AT+CPBW=,"{n}",{145 if n.startswith("+") else 129},"{nm}"', timeout=10)
    return lst


@app.delete("/api/contacts/local")
@safe
def contacts_delete():
    extras.delete_contact((request.get_json(silent=True) or {})["name"])
    return extras.local_contacts()


@app.get("/api/contacts/export")
def contacts_export():
    from flask import Response
    return Response(extras.to_vcf(), mimetype="text/vcard",
                    headers={"Content-Disposition": "attachment; filename=S7R-d-contacts.vcf"})


@app.post("/api/contacts/import")
@safe
def contacts_import():
    return extras.from_vcf(request.get_data(as_text=True))


# ---------- Blocklist / OTP / Data usage ----------
@app.get("/api/blocklist")
@safe
def get_block():
    return extras.blocklist()


@app.post("/api/blocklist")
@safe
def set_block():
    j = request.get_json(silent=True) or {}
    c = cfg()
    if "add" in j and j["add"].strip():
        c["blocked"] = sorted(set(c.get("blocked", []) + [j["add"].strip()]))
    if "remove" in j:
        c["blocked"] = [b for b in c.get("blocked", []) if b != j["remove"]]
    for k in ("block_unknown", "block_hidden", "otp_copy"):
        if k in j:
            c[k] = bool(j[k])
    json.dump(c, open(CFG, "w"))
    return extras.blocklist()


@app.get("/api/usage")
@safe
def usage():
    return extras.usage_summary()


@app.post("/api/usage")
@safe
def usage_set():
    j = request.get_json(silent=True) or {}
    if j.get("reset"):
        extras.reset_usage()
    if "limit_mb" in j:
        c = cfg(); c["data_limit_mb"] = float(j["limit_mb"] or 0); json.dump(c, open(CFG, "w"))
    return extras.usage_summary()


# ---------- Remote: doosre phone/tablet ke browser se ----------
REMOTE = {"server": None}
LOGIN_HTML = """<!DOCTYPE html><html><head><meta name=viewport content="width=device-width,initial-scale=1"><title>S7R-d</title>
<style>body{font-family:system-ui;background:#111;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;margin:0}
input,button{font-size:22px;padding:12px;border-radius:12px;border:0;margin:6px;width:220px;text-align:center}button{background:#2563eb;color:#fff}</style></head>
<body><h2>S7R-d [PHONE-PC]</h2><form method=post action=/remote-login><input name=pin type=password inputmode=numeric placeholder=PIN autofocus><br><button>Login</button></form>%s</body></html>"""


def _is_local():
    return request.remote_addr in ("127.0.0.1", "::1")


@app.before_request
def remote_guard():
    # CSRF: doosri websites browser ke zariye API na chala sakein
    origin = request.headers.get("Origin")
    if origin and origin.split("://", 1)[-1] != request.host:
        return ("Blocked origin", 403)
    if _is_local() or request.path == "/remote-login":
        return None
    c = cfg()
    if not c.get("remote_on"):
        return ("Remote band hai", 403)
    if request.cookies.get("s7rd_pin") != c.get("remote_pin"):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Login karein"}), 401
        return LOGIN_HTML % ""
    return None


@app.post("/remote-login")
def remote_login():
    from flask import redirect, make_response
    c = cfg()
    if c.get("remote_on") and request.form.get("pin") == c.get("remote_pin"):
        r = make_response(redirect("/"))
        r.set_cookie("s7rd_pin", c["remote_pin"], max_age=30 * 86400, httponly=True, samesite="Strict")
        return r
    time.sleep(1.5)   # ghalat PIN par dheema
    return LOGIN_HTML % "<p style='color:#f87171'>Ghalat PIN</p>"


def _lan_ips():
    import socket
    ips = set()
    try:
        s_ = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s_.connect(("10.255.255.255", 1)); ips.add(s_.getsockname()[0]); s_.close()
    except Exception:
        pass
    try:
        for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            if not i[4][0].startswith("127."):
                ips.add(i[4][0])
    except Exception:
        pass
    return sorted(ips)


def start_remote_server():
    if REMOTE["server"]:
        return
    import threading
    from werkzeug.serving import make_server
    srv = make_server("0.0.0.0", 8766, app, threaded=True)
    REMOTE["server"] = srv
    threading.Thread(target=srv.serve_forever, daemon=True).start()


@app.get("/api/remote")
@safe
def remote_info():
    return _remote_info()


def _remote_info():
    c = cfg()
    return {"on": bool(c.get("remote_on")), "pin": c.get("remote_pin", "") if _is_local() else "",
            "urls": [f"http://{ip}:8766" for ip in _lan_ips()]}


@app.post("/api/remote")
@safe
def remote_set():
    if not _is_local():
        raise RuntimeError("Sirf laptop se badla ja sakta hai")
    import secrets
    j = request.get_json(silent=True) or {}
    c = cfg()
    c["remote_on"] = bool(j.get("on"))
    if c["remote_on"] and (j.get("new_pin") or not c.get("remote_pin")):
        c["remote_pin"] = f"{secrets.randbelow(1000000):06d}"
    json.dump(c, open(CFG, "w"))
    if c["remote_on"]:
        try:
            start_remote_server()
        except OSError as e:
            c["remote_on"] = False
            json.dump(c, open(CFG, "w"))
            raise RuntimeError(f"Port 8766 busy hai, remote start nahi hua: {e}")
    return _remote_info()


@app.post("/api/internet/<state>")
@safe
def internet(state):
    return net.internet_on(addr()) if state == "on" else net.internet_off()


@app.post("/api/hotspot/<state>")
@safe
def hotspot(state):
    if state == "on":
        j = request.get_json(silent=True) or {}
        return net.hotspot_on(j.get("ssid", "PhonePC"), j.get("password") or None)
    return net.hotspot_off()


def main():
    import threading
    import webbrowser
    if WINDOWS:
        calls.PORT["value"] = cfg().get("phone_addr")
    watcher.start(lambda: cfg().get("phone_addr"), cfg)
    if cfg().get("remote_on"):
        try:
            start_remote_server()
        except Exception:
            pass
    url = "http://127.0.0.1:8765"
    try:
        from . import splash
        splash.launch("app")          # S7R-d [Built Different] splash
    except Exception:
        pass
    threading.Thread(target=lambda: app.run("127.0.0.1", 8765, threaded=True), daemon=True).start()
    import socket
    import time
    for _ in range(50):   # server ready hone ka intezar
        try:
            socket.create_connection(("127.0.0.1", 8765), 0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    try:
        import webview  # pywebview: alag phone jaisi window
        webview.create_window("S7R-d [PHONE-PC]", url, width=1280, height=860, resizable=True, min_size=(380, 640))
        webview.start()
    except Exception:
        webbrowser.open(url)
        threading.Event().wait()


if __name__ == "__main__":
    main()
