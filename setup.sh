#!/usr/bin/env bash
# S7R-d [PHONE-PC] setup (Ubuntu 22.04+/Debian, PipeWire wala system)
set -e
sudo apt update
sudo apt install -y bluez bluez-obexd ofono pipewire wireplumber \
  libspa-0.2-bluetooth network-manager python3-dbus python3-gi python3-flask libnotify-bin pulseaudio-utils
sudo apt install -y python3-webview || echo "pywebview nahi mila, app browser me khulegi"

# PipeWire ko bolo k HFP calls oFono ke through handle kare (laptop = handsfree)
mkdir -p ~/.config/wireplumber/wireplumber.conf.d
cat > ~/.config/wireplumber/wireplumber.conf.d/51-phonepc-hfp.conf <<'CONF'
monitor.bluez.properties = {
  bluez5.hfphsp-backend = "ofono"
  bluez5.roles = [ a2dp_sink a2dp_source hfp_hf hsp_hs ]
}
CONF

sudo systemctl enable --now bluetooth ofono
systemctl --user restart wireplumber pipewire pipewire-pulse || true
# Desktop shortcut + login par auto-start
DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p ~/.local/share/applications ~/.config/autostart
cat > ~/.local/share/applications/phonepc.desktop <<DESK
[Desktop Entry]
Name=S7R-d [PHONE-PC]
Comment=Laptop ko smartphone banao
Exec=bash -c 'cd "$DIR" && python3 -m phonepc'
Icon=phone
Terminal=false
Type=Application
Categories=Network;Telephony;
DESK
cp ~/.local/share/applications/phonepc.desktop ~/.config/autostart/
echo "Setup mukammal. Ab: python3 -m phonepc   ya Apps menu me \"Phone on PC\""
