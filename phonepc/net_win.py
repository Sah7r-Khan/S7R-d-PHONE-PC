"""Windows: mobile data (phone ka Bluetooth dial-up) aur Mobile Hotspot, dono app se khud."""
from . import net, win_setup


def internet_on(addr=None):
    return win_setup.internet_on()


def internet_off():
    return win_setup.internet_off()


def hotspot_on(ssid="S7R-d PHONE-PC", password=None):
    password = password or net._random_password()
    win_setup.hotspot("on", ssid, password)
    return f"Hotspot ON. Name: {ssid}  Password: {password}"


def hotspot_off():
    return win_setup.hotspot("off")
