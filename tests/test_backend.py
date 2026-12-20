"""S7R-d backend tests. Chalane ke liye (Linux/macOS): pip install pytest flask pyserial psutil; pytest -q tests"""
import time


def ok(r):
    j = r.get_json()
    assert j["ok"], j
    return j["data"]


# ---------------- calls ----------------
def test_status_connected(client):
    d = ok(client.get("/api/status"))
    assert d["modems"] and d["network"]["operator"] == "Jazz" and d["battery"] == 76


def test_dial_and_injection_blocked(client, phone):
    ok(client.post("/api/dial", json={"number": "0300 123-4567"}))
    assert "ATD03001234567;" in phone.log
    r = client.post("/api/dial", json={"number": "0300\rAT+CFUN=0"}).get_json()
    assert not r["ok"] and "AT+CFUN=0" not in phone.log


def test_incoming_call_and_answer(client, phone):
    phone.calls = '+CLCC: 1,1,4,0,0,"03001234567",129'
    time.sleep(1)
    d = ok(client.get("/api/status"))
    assert d["calls"][0]["state"] == "incoming" and d["calls"][0]["number"] == "03001234567"
    ok(client.post("/api/answer", json={"path": "1"}))
    assert "ATA" in phone.log
    ok(client.post("/api/hangup", json={}))
    assert "AT+CHUP" in phone.log
    phone.calls = ""


def test_dtmf_filters_bad_chars(client, phone):
    ok(client.post("/api/dtmf", json={"tones": "1#\r;X"}))
    assert "AT+VTS=1" in phone.log and "AT+VTS=#" in phone.log and not any("VTS=X" in l for l in phone.log)


# ---------------- SMS ----------------
def test_sms_list_and_send(client, phone):
    msgs = ok(client.get("/api/sms?folder=inbox"))
    assert msgs[0]["from"] == "+923001234567" and "OTP" in msgs[0]["subject"]
    ok(client.post("/api/sms", json={"number": "03001234567", "text": "Salam\x1aAT+CFUN=0"}))
    cmd, body = phone.sent_sms[-1]
    assert cmd == 'AT+CMGS="03001234567"' and "\x1a" not in body and body.startswith("Salam")


def test_sms_empty_rejected(client):
    assert not client.post("/api/sms", json={"number": "0300", "text": "\x1a"}).get_json()["ok"]


# ---------------- USSD / codes / SIM ----------------
def test_imei_code(client):
    assert ok(client.post("/api/mmi", json={"code": "*#06#"}))["text"] == "356938035643809"


def test_ussd_menu_session(client):
    d = ok(client.post("/api/mmi", json={"code": "*111#"}))
    assert d["session"] and "Balance" in d["text"]
    d = ok(client.post("/api/ussd/reply", json={"text": "1"}))
    assert not d["session"] and "125.50" in d["text"]


def test_ussd_ucs2_decoded(client):
    assert ok(client.post("/api/mmi", json={"code": "*222#"}))["text"] == "Assalam"


def test_forwarding_and_waiting(client, phone):
    assert "+923331112222" in ok(client.post("/api/mmi", json={"code": "*#21#"}))["text"]
    ok(client.post("/api/mmi", json={"code": "**21*03331112222#"}))
    assert 'AT+CCFC=0,3,"03331112222",129' in phone.log
    assert ok(client.post("/api/mmi", json={"code": "*#43#"}))["text"] == "ON hai"
    assert "dikhta" in ok(client.post("/api/mmi", json={"code": "*#31#"}))["text"]


def test_bad_codes_rejected(client, phone):
    client.post("/api/mmi", json={"code": "**21*03\r00#"})       # \r saaf ho jana chahiye
    assert not any("\r" in l for l in phone.log)
    assert not client.post("/api/sim/pin", json={"pin": "12ab"}).get_json()["ok"]


def test_sim_info(client):
    d = ok(client.get("/api/sim"))
    assert d["Apna number"] == "+923001234567" and d["SIM status"].startswith("Ready") and d["IMEI"] == "356938035643809"


# ---------------- contacts ----------------
def test_contacts_flow(client):
    lst = ok(client.get("/api/contacts"))            # phone se pull + merge
    assert any(c["name"] == "Ali" for c in lst)
    ok(client.post("/api/contacts/local", json={"name": "Sara", "numbers": ["03331112222"]}))
    lst = ok(client.post("/api/contacts/import", data="BEGIN:VCARD\nFN:Ahmed\nTEL:03214445555\nEND:VCARD\n"))
    assert {c["name"] for c in lst} >= {"Ali", "Sara", "Ahmed"}
    vcf = client.get("/api/contacts/export").data.decode()
    assert "FN:Sara" in vcf and "TEL;TYPE=CELL:03331112222" in vcf
    lst = ok(client.delete("/api/contacts/local", json={"name": "Ahmed"}))
    assert "Ahmed" not in {c["name"] for c in lst}


# ---------------- blocklist / otp / usage ----------------
def test_blocklist_logic(client):
    from phonepc import extras
    ok(client.post("/api/blocklist", json={"add": "0311*"}))
    ok(client.post("/api/blocklist", json={"add": "+923451112222", "block_hidden": True}))
    assert extras.is_blocked("+923111234567") and extras.is_blocked("03451112222") and extras.is_blocked("")
    assert not extras.is_blocked("03001234567")
    ok(client.post("/api/blocklist", json={"remove": "0311*", "block_hidden": False}))
    assert not extras.is_blocked("03111234567") and not extras.is_blocked("")


def test_otp_detection():
    from phonepc.extras import find_otp
    assert find_otp("Your WhatsApp code is 482-913") == "482913"
    assert find_otp("G-552781 is your Google verification code") == "552781"
    assert find_otp("Aap ka OTP 9921 hai") == "9921"
    assert find_otp("Salam bhai 1234 rupay bhej do") is None


def test_usage_limit(client):
    d = ok(client.post("/api/usage", json={"limit_mb": 5000}))
    assert d["limit_mb"] == 5000 and d["percent"] == 0


# ---------------- security ----------------
def test_csrf_origin_blocked(client):
    assert client.post("/api/dial", json={"number": "1"}, headers={"Origin": "https://evil.example"}).status_code == 403


def test_remote_requires_pin(client):
    assert client.get("/", environ_base={"REMOTE_ADDR": "192.168.1.9"}).status_code == 403   # remote off
    d = ok(client.post("/api/remote", json={"on": True}))
    pin = d["pin"]
    assert len(pin) == 6
    r = client.get("/api/status", environ_base={"REMOTE_ADDR": "192.168.1.9"})
    assert r.status_code == 401
    r = client.post("/remote-login", data={"pin": pin}, environ_base={"REMOTE_ADDR": "192.168.1.9"})
    assert r.status_code == 302
    assert not ok(client.post("/api/remote", json={"on": False}))["on"]


def test_open_rejects_bad_urls(client):
    assert not client.post("/api/open", json={"url": "file:///C:/Windows"}).get_json()["ok"]
    assert not client.post("/api/open", json={"url": "javascript:alert(1)"}).get_json()["ok"]


# ---------------- misc ----------------
def test_react_ui_served(client):
    r = client.get("/")
    assert r.status_code == 200 and b'id="root"' in r.data
    assert client.get("/classic").status_code == 200


def test_config_ui_roundtrip(client):
    ok(client.post("/api/config", json={"ui": {"accent": "teal", "store": ["qr"]}}))
    d = ok(client.get("/api/config"))
    assert d["ui"]["accent"] == "teal" and d["ui"]["store"] == ["qr"]


def test_master_and_doctor(client):
    m = ok(client.get("/api/master"))
    assert "storage" in m and "usage" in m
    rows = ok(client.get("/api/doctor?fix=0"))
    assert any(r["name"] == "Internet" for r in rows)


def test_sse_stream(client):
    r = client.get("/api/events", buffered=False)
    it = r.response
    chunk = b""
    for part in it:
        chunk += part if isinstance(part, bytes) else part.encode()
        if b"event: status" in chunk:
            break
    r.close()
    assert b"event: status" in chunk


def test_serial_disconnect_recovers(client, phone):
    from phonepc.at_modem import modem
    modem.close()
    d = ok(client.get("/api/sim"))       # khud dobara khulna chahiye
    assert d["IMEI"] == "356938035643809"
