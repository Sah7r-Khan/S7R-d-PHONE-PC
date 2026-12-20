"""HFP mode: un keypad phones ke liye jin me Serial Port (COM) nahi, sirf Hands-Free (HFP) hai.
Laptop khud "Hands-Free car kit" ban kar phone ke HFP Audio Gateway se RFCOMM par judta hai,
aur HFP ki AT commands se call control karta hai (dial, uthana, kaatna, caller ID, signal, battery).
Note: call ki AWAAZ (SCO) Windows par bahar ki app nahi le sakti, is liye awaaz phone par rehti hai."""
import re
import socket
import time

# HF features (AT+BRSF): 3-way(2) + CLI(4) + remote volume(16) + enhanced call status(32) + enhanced call control(64)
HF_FEATURES = 2 + 4 + 16 + 32 + 64
ADDR_RE = re.compile(r"^[0-9A-F]{2}(:[0-9A-F]{2}){5}$")


def available():
    return hasattr(socket, "AF_BLUETOOTH") and hasattr(socket, "BTPROTO_RFCOMM")


class SockSerial:
    """RFCOMM socket ko pyserial jaisa banata hai (readline/read/write/in_waiting), taake at_modem waisa hi chale."""

    def __init__(self, sock):
        self.s = sock
        self.buf = b""
        self.is_open = True
        self.s.settimeout(0.3)

    def _fill(self, wait=True):
        try:
            if not wait:
                self.s.settimeout(0.0)
            d = self.s.recv(1024)
            if d == b"":
                self.close()
                raise OSError("Phone ne HFP connection band kar diya")
            self.buf += d
        except (socket.timeout, BlockingIOError):
            pass
        finally:
            if self.is_open:
                self.s.settimeout(0.3)

    @property
    def in_waiting(self):
        if b"\n" not in self.buf and b"\r" not in self.buf:
            self._fill(wait=False)
        return len(self.buf)

    def readline(self):
        end = time.time() + 0.3
        while True:
            m = re.search(rb"[\r\n]", self.buf)
            if m:
                line, self.buf = self.buf[:m.end()], self.buf[m.end():]
                return line
            if time.time() > end:
                line, self.buf = self.buf, b""
                return line
            self._fill()

    def read(self, n=64):
        if not self.buf:
            self._fill()
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def write(self, data):
        self.s.sendall(data)

    def reset_input_buffer(self):
        pass   # HFP me unsolicited lines zaroori hain, pehle hi parh liye jate hain

    def close(self):
        self.is_open = False
        try:
            self.s.close()
        except Exception:
            pass


def _connect(addr, channel, timeout=6):
    s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
    s.settimeout(timeout)
    try:
        s.connect((addr, channel))
    except Exception:
        s.close()
        raise
    return s


def _probe(addr, channel):
    """Is channel par HFP Audio Gateway hai? (AT+BRSF ka jawab +BRSF aaye to haan)."""
    try:
        s = _connect(addr, channel, 5)
    except Exception:
        return None
    try:
        s.settimeout(2.5)
        s.sendall(f"AT+BRSF={HF_FEATURES}\r".encode())
        buf, end = b"", time.time() + 3
        while time.time() < end and b"OK" not in buf and b"ERROR" not in buf:
            try:
                d = s.recv(256)
            except socket.timeout:
                break
            if not d:
                break
            buf += d
        if b"+BRSF" in buf:
            return s, buf
    except Exception:
        pass
    try:
        s.close()
    except Exception:
        pass
    return None


def open_link(addr, channel=None):
    """Phone se HFP judo. Return (SockSerial, channel, brsf_reply_bytes)."""
    if not available():
        raise RuntimeError("Is Python me Bluetooth socket support nahi (Python 3.9+ Windows chahiye).")
    addr = addr.upper()
    if not ADDR_RE.match(addr):
        raise RuntimeError(f"Ghalat Bluetooth address: {addr}")
    order = ([channel] if channel else []) + [c for c in range(1, 31) if c != channel]
    for ch in order:
        r = _probe(addr, ch)
        if r:
            s, buf = r
            return SockSerial(s), ch, buf
    raise RuntimeError("Phone ka Hands-Free channel nahi mila. Phone ka Bluetooth ON/visible karein, aur "
                       "Windows ki apni Hands-Free service band karein (Doctor ye khud karta hai).")


def parse_cind_test(lines):
    """+CIND: ("service",(0,1)),("call",(0,1)),... -> ['service','call',...]"""
    txt = " ".join(l for l in lines if l.startswith("+CIND"))
    return [n.lower() for n in re.findall(r'\("([^"]+)"', txt)]


def parse_cind_values(lines):
    for l in lines:
        if l.startswith("+CIND:"):
            return [int(x) if x.strip().isdigit() else 0 for x in l[6:].split(",")]
    return []
