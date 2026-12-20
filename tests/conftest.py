"""Test setup: nakli keypad phone (pty par AT commands ka jawab), alag HOME, AT backend."""
import json
import os
import pty
import sys
import threading
import tty

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["PHONEPC_BACKEND"] = "at"


class FakePhone:
    def __init__(self):
        self.master, slave = pty.openpty()
        tty.setraw(slave)
        self.port = os.ttyname(slave)
        self.slave = slave
        self.log = []
        self.calls = ""
        self.sent_sms = []
        self.R = {
            "AT+COPS?": '+COPS: 0,0,"Jazz"', "AT+CSQ": "+CSQ: 20,99", "AT+CBC": "+CBC: 0,76",
            "AT+CGSN": "356938035643809", "AT+CNUM": '+CNUM: "","+923001234567",145', "AT+CPIN?": "+CPIN: READY",
            "AT+CIMI": "410012345678901", "AT+CCID": '+CCID: "8992001234567890123"', "AT+CGMI": "Nokia", "AT+CGMM": "2720",
            'AT+CMGL="REC UNREAD"': '+CMGL: 1,"REC UNREAD","+923001234567",,"26/12/19,21:00:00+20"\r\nAap ka OTP 4821 hai',
            "AT+CPBR=?": "+CPBR: (1-250),40,14", "AT+CPBR=1,250": '+CPBR: 1,"03001234567",129,"Ali"',
            "AT+CCFC=0,2": '+CCFC: 1,1,"+923331112222",145', "AT+CCWA=1,2": "+CCWA: 1,1", "AT+CLIR?": "+CLIR: 0,4",
        }
        threading.Thread(target=self._run, daemon=True).start()

    def _w(self, s):
        os.write(self.master, s.encode())

    def _run(self):
        buf = b""
        while True:
            try:
                buf += os.read(self.master, 512)
            except OSError:
                return
            while b"\r" in buf:
                line, buf = buf.split(b"\r", 1)
                c = line.decode(errors="replace").strip()
                if not c:
                    continue
                self.log.append(c)
                if c == "AT+CLCC":
                    self._w("\r\n" + self.calls + "\r\nOK\r\n")
                elif c.startswith("AT+CMGS"):
                    self._w("\r\n> ")
                    while b"\x1a" not in buf:
                        buf += os.read(self.master, 512)
                    body, buf = buf.split(b"\x1a", 1)
                    self.sent_sms.append((c, body.decode()))
                    self._w("\r\n+CMGS: 7\r\n\r\nOK\r\n")
                elif c.startswith("AT+CUSD=1"):
                    self._w("\r\nOK\r\n")
                    if '"*111#"' in c:
                        self._w('\r\n+CUSD: 1,"Menu\r\n1. Balance\r\n2. Packages",15\r\n')
                    elif '"1"' in c:
                        self._w('\r\n+CUSD: 0,"Balance Rs. 125.50",15\r\n')
                    else:
                        self._w('\r\n+CUSD: 0,"0041007300730061006C0061006D",72\r\n')
                elif c.startswith("AT+BAD"):
                    self._w("\r\nERROR\r\n")
                else:
                    r = self.R.get(c, "")
                    self._w("\r\n" + (r + "\r\n" if r else "") + "OK\r\n")


@pytest.fixture(scope="session")
def phone(tmp_path_factory):
    home = tmp_path_factory.mktemp("home")
    os.environ["HOME"] = str(home)
    return FakePhone()


@pytest.fixture(scope="session")
def client(phone):
    import importlib
    cfgp = os.path.join(os.environ["HOME"], ".phonepc.json")
    json.dump({"phone_addr": phone.port, "theme": "ios26"}, open(cfgp, "w"))
    m = importlib.import_module("phonepc.__main__")
    from phonepc import calls_at, sim
    calls_at.PORT["value"] = phone.port
    sim.PORT["value"] = phone.port
    m.app.config["TESTING"] = True
    return m.app.test_client()
