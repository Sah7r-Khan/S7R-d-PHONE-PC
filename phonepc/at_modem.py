"""Keypad phone ko AT commands se control karta hai, Bluetooth COM port (SPP/DUN) ke through.
Windows par phone pair karne se "Standard Serial over Bluetooth link (COMx)" ban jata hai."""
import re
import threading
import time

import serial  # pyserial


NUM_RE = re.compile(r"^\+?[0-9*#]{1,32}$")


def safe_number(n):
    """AT command injection se bachao: sirf digits, +, *, #."""
    n = re.sub(r"[\s\-()]", "", str(n or ""))
    if not NUM_RE.match(n):
        raise RuntimeError(f"Ghalat number: {n[:20]}")
    return n


def safe_text(t, maxlen=160 * 6):
    """SMS text: control characters (Ctrl+Z, ESC) hata do jo AT session tod sakte hain."""
    return re.sub(r"[\x00-\x09\x0b-\x1f\x7f]", "", str(t or ""))[:maxlen]


URC_PREFIX = ("+CLIP", "+CMTI", "+CIEV", "+VGS", "+VGM", "+BSIR", "+BCS", "+BVRA", "+BTRH", "+CCWA")


class Modem:
    def __init__(self):
        self.port = None
        self.ser = None
        self.lock = threading.Lock()          # ek waqt me ek hi AT command
        self.open_lock = threading.Lock()     # port aik hi dafa khule
        self.fail_at = 0                      # aakhri dafa port kab nahi khula (backoff)
        self.ringing = None        # incoming number jab RING aa raha ho
        self.last_ring = 0
        self.events = []
        self.hfp = False           # HFP mode (phone me COM port nahi, sirf Hands-Free)
        self.hfp_channel = None
        self.ag_features = 0
        self.ind_names = []        # HFP indicators: service, call, callsetup, signal, battchg...
        self.ind = {}

    # ---------- connection ----------
    def ensure(self, port):
        if self.ser and self.ser.is_open and self.port == port:
            return
        with self.open_lock:
            if self.ser and self.ser.is_open and self.port == port:
                return
            if self.port == port and time.time() - self.fail_at < 5:
                raise RuntimeError("Phone port abhi nahi khul raha (5 sec baad dobara)")
            self.close()
            self.port = port
            if port.upper().startswith("HFP:"):
                try:
                    self._open_hfp(port[4:])
                except Exception as e:
                    self.fail_at = time.time()
                    self.close()
                    raise RuntimeError(f"Phone se Hands-Free connection nahi bana: {e}")
                self.fail_at = 0
                return
            self.hfp = False
            try:
                self.ser = serial.Serial(port, 115200, timeout=0.3, write_timeout=3)
            except (serial.SerialException, OSError, ValueError) as e:
                self.fail_at = time.time()
                self.ser = None
                raise RuntimeError(f"{port} nahi khula: {e}")
            self.fail_at = 0
        for c in ("ATZ", "ATE0", "AT+CMEE=1", "AT+CLIP=1", "AT+CMGF=1", 'AT+CSCS="GSM"', "AT+CNMI=2,1,0,0,0"):
            try:
                self.cmd(c, timeout=3)
            except Exception:
                pass

    def _open_hfp(self, addr):
        """HFP Service Level Connection: BRSF -> CIND=? -> CIND? -> CMER -> (CHLD=?)."""
        from . import hfp_link
        ser, ch, brsf = hfp_link.open_link(addr, self.hfp_channel)
        self.ser, self.hfp, self.hfp_channel = ser, True, ch
        m = re.search(rb"\+BRSF:\s*(\d+)", brsf)
        self.ag_features = int(m.group(1)) if m else 0
        if b"OK" not in brsf:          # BRSF ka OK abhi raste me hai
            end = time.time() + 3
            while time.time() < end:
                l = self._readline()
                if l == "OK":
                    break
        self.ind_names = hfp_link.parse_cind_test(self.cmd("AT+CIND=?", timeout=5))
        vals = hfp_link.parse_cind_values(self.cmd("AT+CIND?", timeout=5))
        self.ind = dict(zip(self.ind_names, vals))
        self.cmd("AT+CMER=3,0,0,1", timeout=5)
        if self.ag_features & 1:       # AG 3-way calling support karta hai
            try:
                self.cmd("AT+CHLD=?", timeout=5)
            except RuntimeError:
                pass
        for c in ("AT+CLIP=1", "AT+CMEE=1", "AT+COPS=3,0", "AT+CCWA=1"):
            try:
                self.cmd(c, timeout=3)
            except Exception:
                pass

    def close(self):
        try:
            if self.ser:
                self.ser.close()
        except Exception:
            pass
        self.ser = None

    def connected(self):
        return bool(self.ser and self.ser.is_open)

    # ---------- low level ----------
    def _urc(self, line):
        """Unsolicited lines: RING, +CLIP, NO CARRIER, +CMTI."""
        if line == "RING":
            self.last_ring = time.time()
            if self.ringing is None:
                self.ringing = ""
        elif line.startswith("+CLIP:"):
            m = re.search(r'"([^"]*)"', line)
            self.ringing = m.group(1) if m else ""
            self.last_ring = time.time()
        elif line in ("NO CARRIER", "BUSY", "NO ANSWER"):
            self.ringing = None
        elif line.startswith("+CMTI:"):
            self.events.append(("sms", line))
        elif line.startswith("+CIEV:"):
            try:
                i, v = (int(x) for x in line[6:].split(",")[:2])
                name = self.ind_names[i - 1] if 0 < i <= len(self.ind_names) else str(i)
                self.ind[name] = v
                if name == "callsetup":
                    if v == 1:
                        self.last_ring = time.time()
                        if self.ringing is None:
                            self.ringing = ""
                    elif v == 0 and self.ind.get("call", 0) == 0:
                        self.ringing = None
                elif name == "call" and v == 1:
                    self.ringing = None
            except (ValueError, IndexError):
                pass

    def _readline(self):
        raw = self.ser.readline()
        return raw.decode("latin-1").strip() if raw else None

    def _read_quoted(self, line, end):
        """+CUSD ka text kai lines me ho sakta hai; closing quote tak parho."""
        while line.count('"') % 2 == 1 and time.time() < end:
            nxt = self.ser.readline()
            if nxt:
                line += "\n" + nxt.decode("latin-1").rstrip("\r\n")
        return line

    def cmd(self, c, timeout=8, payload=None, wait_urc=None):
        with self.lock:
            if not self.connected():
                raise RuntimeError("Phone connect nahi (COM port).")
            try:
                return self._cmd(c, timeout, payload, wait_urc)
            except (serial.SerialException, OSError) as e:
                self.close()
                raise RuntimeError(f"Phone connection toot gaya: {e}")

    def _cmd(self, c, timeout, payload, wait_urc):
            # pehle se aaye hue unsolicited lines (RING, +CMTI) zaya na hon
            while self.ser.in_waiting:
                pending = self.ser.readline().decode("latin-1").strip()
                if pending:
                    self._urc(pending)
            self.ser.reset_input_buffer()
            self.ser.write((c + "\r").encode())
            out, end = [], time.time() + timeout
            if payload is not None:
                buf = b""
                while time.time() < end and b">" not in buf:
                    buf += self.ser.read(64)
                self.ser.write(payload.encode("latin-1", "replace") + b"\x1a")
            while time.time() < end:
                raw = self.ser.readline()
                if not raw:
                    continue
                line = raw.decode("latin-1").strip()
                if not line or line == c:
                    continue
                if wait_urc and line.startswith(wait_urc):
                    out.append(self._read_quoted(line, end))
                    return out
                if line == "OK":
                    if not wait_urc:
                        return out
                    continue
                if line == "ERROR" or line.startswith("+CME ERROR") or line.startswith("+CMS ERROR"):
                    raise RuntimeError(f"Phone ne '{c}' reject kiya: {line}")
                if line in ("RING", "NO CARRIER", "BUSY", "NO ANSWER") or (line.startswith(URC_PREFIX) and not c.upper().startswith("AT" + line.split(":")[0])):
                    self._urc(line)
                    continue
                out.append(line)
            raise RuntimeError(f"Phone se jawab nahi aaya ({c})" if not wait_urc else "Network se jawab nahi aaya, dobara try karein.")

    def poll_urc(self):
        """Jab koi command na chal rahi ho, phone ke khud bheje hue lines parho."""
        if not self.connected() or not self.lock.acquire(blocking=False):
            return
        try:
            while self.ser.in_waiting:
                line = self.ser.readline().decode("latin-1").strip()
                if line:
                    self._urc(line)
        except Exception:
            self.close()
        finally:
            self.lock.release()
        if self.hfp and self.ind.get("callsetup") == 1:
            return
        if self.ringing is not None and time.time() - self.last_ring > 7:
            self.ringing = None   # ring band ho gaya (missed)


modem = Modem()
