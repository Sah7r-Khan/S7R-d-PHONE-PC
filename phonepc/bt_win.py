"""Windows Bluetooth API (ctypes): paired phones dhoondna aur un par Serial Port (SPP) aur
Dial-up Networking (DUN) services ON karna. Is se Windows khud outgoing COM port aur Bluetooth modem bana deta hai."""
import ctypes
import sys
import uuid
from ctypes import wintypes

DWORD, ULONG, BOOL, WORD = ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int32, ctypes.c_uint16

if sys.platform == "win32":
    _bt = ctypes.WinDLL("BluetoothApis.dll")
else:
    _bt = None


class SYSTEMTIME(ctypes.Structure):
    _fields_ = [(n, WORD) for n in ("wYear", "wMonth", "wDayOfWeek", "wDay", "wHour", "wMinute", "wSecond", "wMilliseconds")]


class BLUETOOTH_DEVICE_INFO(ctypes.Structure):
    _fields_ = [("dwSize", DWORD), ("Address", ctypes.c_ulonglong), ("ulClassofDevice", ULONG),
                ("fConnected", BOOL), ("fRemembered", BOOL), ("fAuthenticated", BOOL),
                ("stLastSeen", SYSTEMTIME), ("stLastUsed", SYSTEMTIME), ("szName", wintypes.WCHAR * 248)]


class BLUETOOTH_DEVICE_SEARCH_PARAMS(ctypes.Structure):
    _fields_ = [("dwSize", DWORD), ("fReturnAuthenticated", BOOL), ("fReturnRemembered", BOOL),
                ("fReturnUnknown", BOOL), ("fReturnConnected", BOOL), ("fIssueInquiry", BOOL),
                ("cTimeoutMultiplier", ctypes.c_ubyte), ("hRadio", wintypes.HANDLE)]


class BLUETOOTH_FIND_RADIO_PARAMS(ctypes.Structure):
    _fields_ = [("dwSize", DWORD)]


class GUID(ctypes.Structure):
    _fields_ = [("Data1", DWORD), ("Data2", WORD), ("Data3", WORD), ("Data4", ctypes.c_ubyte * 8)]

    @classmethod
    def from_uuid(cls, u):
        b = uuid.UUID(u).bytes_le
        return cls.from_buffer_copy(b)


SPP = "00001101-0000-1000-8000-00805F9B34FB"   # Serial Port
DUN = "00001103-0000-1000-8000-00805F9B34FB"   # Dial-up Networking
HFP_AG = "0000111F-0000-1000-8000-00805F9B34FB"  # Phone ka Hands-Free Audio Gateway
BLUETOOTH_SERVICE_ENABLE = 0x01
BLUETOOTH_SERVICE_DISABLE = 0x00


def _addr(a):
    return ":".join(f"{(a >> (8 * i)) & 0xFF:02X}" for i in reversed(range(6)))


def _radio():
    p = BLUETOOTH_FIND_RADIO_PARAMS(ctypes.sizeof(BLUETOOTH_FIND_RADIO_PARAMS))
    h = wintypes.HANDLE()
    _bt.BluetoothFindFirstRadio.restype = wintypes.HANDLE
    f = _bt.BluetoothFindFirstRadio(ctypes.byref(p), ctypes.byref(h))
    if not f:
        raise RuntimeError("Laptop ka Bluetooth band hai ya nahi mila")
    _bt.BluetoothFindRadioClose(wintypes.HANDLE(f))
    return h


def paired_devices():
    if not _bt:
        return []
    radio = _radio()
    sp = BLUETOOTH_DEVICE_SEARCH_PARAMS(ctypes.sizeof(BLUETOOTH_DEVICE_SEARCH_PARAMS), True, True, False, True, False, 0, radio)
    di = BLUETOOTH_DEVICE_INFO()
    di.dwSize = ctypes.sizeof(BLUETOOTH_DEVICE_INFO)
    _bt.BluetoothFindFirstDevice.restype = wintypes.HANDLE
    h = _bt.BluetoothFindFirstDevice(ctypes.byref(sp), ctypes.byref(di))
    out = []
    if not h:
        ctypes.windll.kernel32.CloseHandle(radio)
        return out
    try:
        while True:
            major = (di.ulClassofDevice >> 8) & 0x1F
            out.append({"name": di.szName, "address": _addr(di.Address), "phone": major == 2,
                        "paired": bool(di.fAuthenticated), "connected": bool(di.fConnected),
                        "_info": BLUETOOTH_DEVICE_INFO.from_buffer_copy(di)})
            di = BLUETOOTH_DEVICE_INFO()
            di.dwSize = ctypes.sizeof(BLUETOOTH_DEVICE_INFO)
            if not _bt.BluetoothFindNextDevice(wintypes.HANDLE(h), ctypes.byref(di)):
                break
    finally:
        _bt.BluetoothFindDeviceClose(wintypes.HANDLE(h))
        ctypes.windll.kernel32.CloseHandle(radio)
    return out


def enable_services(device, services=(SPP, DUN)):
    """Phone par SPP (COM port) aur DUN (modem) ON karo. Return: {service: error_code}"""
    radio = _radio()
    res = {}
    try:
        for s in services:
            g = GUID.from_uuid(s)
            info = device["_info"]
            rc = _bt.BluetoothSetServiceState(radio, ctypes.byref(info), ctypes.byref(g), BLUETOOTH_SERVICE_ENABLE)
            res["SPP" if s == SPP else "DUN"] = rc   # 0 = OK, 5 = admin chahiye, 1060 = phone me ye service nahi
    finally:
        ctypes.windll.kernel32.CloseHandle(radio)
    return res


def set_service(device, service, enable):
    """Kisi aik service ko ON/OFF karo. 0 = OK, 5 = admin chahiye."""
    radio = _radio()
    try:
        g = GUID.from_uuid(service)
        info = device["_info"]
        return _bt.BluetoothSetServiceState(radio, ctypes.byref(info), ctypes.byref(g),
                                            BLUETOOTH_SERVICE_ENABLE if enable else BLUETOOTH_SERVICE_DISABLE)
    finally:
        ctypes.windll.kernel32.CloseHandle(radio)


def phones():
    return [d for d in paired_devices() if d["paired"] and d["phone"]] or [d for d in paired_devices() if d["paired"]]


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False
