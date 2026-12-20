"""HFP mode test: nakli keypad phone (sirf Hands-Free Audio Gateway, koi COM port nahi)."""
import socket
import threading
import time

import pytest

from phonepc import hfp_link, at_modem, calls_at, obex_at, sim


class FakeAG(threading.Thread):
    IND = '+CIND: ("service",(0,1)),("call",(0,1)),("callsetup",(0-3)),("callheld",(0-2)),("signal",(0-5)),("roam",(0,1)),("battchg",(0-5))'

    def __init__(self, sock, clcc=False):
        super().__init__(daemon=True)
        self.s, self.clcc, self.log = sock, clcc, []
        self.vals = [1, 0, 0, 0, 4, 0, 3]

    def send(self, t):
        self.s.sendall(("\r\n" + t + "\r\n").encode())

    def ciev(self, i, v):
        self.vals[i - 1] = v
        self.send(f"+CIEV: {i},{v}")

    def run(self):
        buf = b""
        while True:
            try:
                d = self.s.recv(256)
            except OSError:
                return
            if not d:
                return
            buf += d
            while b"\r" in buf:
                line, buf = buf.split(b"\r", 1)
                c = line.decode().strip()
                if not c:
                    continue
                self.log.append(c)
                self.handle(c)

    def handle(self, c):
        if c.startswith("AT+BRSF"):
            self.send("+BRSF: 1"); self.send("OK")
        elif c == "AT+CIND=?":
            self.send(self.IND); self.send("OK")
        elif c == "AT+CIND?":
            self.send("+CIND: " + ",".join(map(str, self.vals))); self.send("OK")
        elif c == "AT+CHLD=?":
            self.send("+CHLD: (0,1,2,3)"); self.send("OK")
        elif c == "AT+COPS?":
            self.send('+COPS: 0,0,"Jazz"'); self.send("OK")
        elif c == "AT+CLCC":
            if self.clcc and self.vals[1]:
                self.send('+CLCC: 1,0,0,0,0,"03001234567",129')
            self.send("OK")
        elif c.startswith("ATD"):
            self.send("OK"); self.ciev(3, 2); self.ciev(3, 3)
        elif c == "ATA":
            self.send("OK"); self.ciev(2, 1); self.ciev(3, 0)
        elif c == "AT+CHUP":
            self.send("OK"); self.ciev(2, 0); self.ciev(3, 0)
        elif c.startswith(("AT+CUSD", "AT+CMGL", "AT+CMGS", "AT+CPBR")):
            self.send("ERROR")
        else:
            self.send("OK")


@pytest.fixture
def ag(monkeypatch):
    holder = {}

    def fake_connect(addr, channel, timeout=6):
        if channel != 3:          # sirf channel 3 par HFP AG hai
            raise OSError("no service")
        a, b = socket.socketpair()
        f = FakeAG(b)
        f.start()
        holder["ag"] = f
        return a

    monkeypatch.setattr(hfp_link, "_connect", fake_connect)
    monkeypatch.setattr(hfp_link, "available", lambda: True)
    m = at_modem.modem
    m.close(); m.port = None; m.fail_at = 0; m.ringing = None; m.hfp_channel = None
    calls_at.PORT["value"] = "HFP:40:45:DA:F2:EE:EA"
    sim.PORT["value"] = "HFP:40:45:DA:F2:EE:EA"
    yield holder
    m.close(); m.port = None; m.hfp = False


def test_slc_and_status(ag):
    assert calls_at.modems()
    m = at_modem.modem
    assert m.hfp and m.hfp_channel == 3
    log = ag["ag"].log
    assert log[:4] == ["AT+BRSF=118", "AT+CIND=?", "AT+CIND?", "AT+CMER=3,0,0,1"]
    assert "AT+CHLD=?" in log
    assert calls_at.network_info()["strength"] == 80
    assert calls_at.network_info()["operator"] == "Jazz"
    assert calls_at.phone_battery() == 60


def test_incoming_answer_hangup(ag):
    calls_at.modems()
    f = ag["ag"]
    f.ciev(3, 1); f.send("RING"); f.send('+CLIP: "03001234567",129')
    time.sleep(0.3)
    c = calls_at.list_calls()
    assert c and c[0]["state"] == "incoming" and c[0]["number"] == "03001234567"
    calls_at.answer()
    time.sleep(0.2)
    c = calls_at.list_calls()
    assert c and c[0]["state"] == "active"
    calls_at.hangup_all()
    time.sleep(0.2)
    assert calls_at.list_calls() == []


def test_dial_and_codes(ag):
    calls_at.modems()
    calls_at.dial("0300 1234567")
    assert "ATD03001234567;" in ag["ag"].log
    with pytest.raises(RuntimeError):
        calls_at.dial("0300\rAT+CMGS")
    r = sim.ussd("*123#")
    assert "phone ki screen" in r["text"]
    assert "ATD*123#;" in ag["ag"].log


def test_sms_contacts_graceful(ag):
    assert obex_at.list_sms(None) == []
    assert obex_at.pull_contacts(None) == []
    with pytest.raises(RuntimeError, match="Hands-Free"):
        obex_at.send_sms(None, "0300", "hi")
    calls_at.set_volume(50)
    assert "AT+VGS=8" in ag["ag"].log
