# S7R-d [PHONE-PC]

**Turn a laptop into a full smartphone interface.** Keep the SIM in a cheap phone; connect it to your PC over Bluetooth and use calls (HFP), SMS (MAP), contacts (PBAP), mobile data (PAN) and a Wi-Fi hotspot from the laptop. Python/Flask backend, React web UI, Windows installer and Ubuntu setup script. Docs below are in Roman Urdu.


> **Windows + keypad phone:** bas `INSTALL-WINDOWS.bat` chalayein. Sab tools khud download honge aur setup wizard sab set kar dega. Tafseel: [WINDOWS-KEYPAD-PHONE.md](WINDOWS-KEYPAD-PHONE.md)
> **Ubuntu:** `./setup.sh` (neeche dekhein)

> **Offline install (bina internet):** Release page se [S7R-d-PHONE-PC-offline-wheels.1.zip](https://github.com/Sah7r-Khan/S7R-d-PHONE-PC/releases/tag/v1.0-wheels) download karein aur extract karein, taake `offline\wheels` folder `INSTALL-WINDOWS.bat` ke saath wali jagah par aa jaye. Internet na ho to installer Python packages isi se install kar leta hai. Python pehle se install hona chahiye.

**Idea:** SIM aik simple/sasta phone me rahe. Phone sirf Bluetooth se laptop se juda ho.
Call sunna/bolna laptop ke **mic aur speaker** se, SMS, contacts, mobile data aur WiFi hotspot sab **laptop par**.

```
[SIM] → [Simple phone] ──Bluetooth──► [Laptop]
                                        ├─ Calls  (HFP)  → laptop mic/speaker
                                        ├─ SMS    (MAP)
                                        ├─ Contacts (PBAP)
                                        ├─ Mobile data (PAN) → laptop internet
                                        └─ WiFi Hotspot  → doosre devices
```

## Screenshots

<p align="center"><img src="screenshots/v3/desktop-phone-master.png" alt="Phone Master dashboard" width="48%"> <img src="screenshots/v4/windows11-dark-in-call.png" alt="Windows 11 dark theme" width="48%"></p>
<p align="center"><img src="screenshots/latest-ios-android.png" alt="iOS and Android style themes" width="96%"></p>

<sub>Screenshots use demo data.</sub>

## Phone = "SIM jacket"
Phone ka kaam sirf itna hai: SIM pakde aur Bluetooth se laptop se juda rahe.
Phone ko charger par laga kar screen off chhor dein, uspe koi app ya kaam nahi karna. App khud phone ko dobara connect karti rehti hai agar connection toote.

## App ke features
- **Style chunein:** pehli dafa khulne par **iOS latest (Liquid Glass)**, **Android latest (Material 3 Expressive)**, ya iOS/Android classic chunein, aur Dark mode (Auto/ON/OFF). Baad me Settings se badal sakte hain. (`screenshots/` folder dekhein)
- **Phone:** keypad (laptop keyboard se bhi number type ho), call, Recents (incoming/outgoing/missed, duration)
- **Call screen:** mute, keypad (DTMF, e.g. helpline menu), speaker/volume, hold/swap, add call, merge (conference), end
- **Incoming call:** full screen Accept/Decline + desktop notification, call waiting
- **Messages:** conversation (chat bubbles), naya SMS, naye SMS par notification
- **Contacts:** phone se sync, search, aik click se call ya message
- **Internet:** phone ka mobile data laptop par (toggle), laptop se Personal Hotspot (naam/password)
- **Status bar:** operator, signal, phone ki battery
- Desktop shortcut aur login par auto-start

## 1) Phone kaunsa lein (sab se zaroori)
Phone me ye Bluetooth profiles hone chahiyein (spec sheet / gsmarena par "Bluetooth" dekhein):

| Kaam | Profile | Zaroori? |
|---|---|---|
| Calls laptop par | **HFP** | Har Bluetooth phone me hota hai ✅ |
| SMS laptop par | **MAP** | Kuch phones me; check karein |
| Contacts | **PBAP** | Aksar hota hai |
| Mobile data laptop par | **PAN / Bluetooth tethering** | KaiOS / 4G feature phones me milta hai |

Behtareen choice: **4G KaiOS phone** (e.g. Nokia 8110 4G / 2720 Flip type) ya koi **sasta purana Android** (Android me sab profiles hote hain, aur sab se reliable hai).
Note: Bluetooth internet ki speed ~1–2 Mbps hoti hai (WhatsApp/browsing theek, video HD nahi).

## 2) Laptop
Ye project **Linux (Ubuntu 22.04 ya naya)** par chalta hai, kyun ke Linux me laptop ko "Bluetooth handsfree" banana mumkin hai (oFono + PipeWire).
Windows par ye khud banana practical nahi; wahan sirf Microsoft **Phone Link** hai jo Android/iPhone ke saath chalta hai (simple phone ke saath nahi).
Windows wale: Ubuntu ko USB se dual-boot kar lein.

## 3) Install
```bash
cd phone-on-pc
./setup.sh
```

## 4) Phone pair karein (aik dafa)
```bash
bluetoothctl
  power on
  scan on            # phone ka naam aur address (AA:BB:..) nazar aayega
  pair AA:BB:CC:DD:EE:FF
  trust AA:BB:CC:DD:EE:FF
  connect AA:BB:CC:DD:EE:FF
  quit
```
Phone par jo bhi "allow contacts / messages access" pooche, **Allow** karein.
Phone me Bluetooth tethering / "Internet sharing" ON karein.

## 5) Chalayein
```bash
cd phone-on-pc
python3 -m phonepc
```
App phone jaisi window me khulegi (ya browser me **http://127.0.0.1:8765**). Pehle style chunein, phir Settings me phone ka Bluetooth address daal kar Save.

Ab:
- **Dialer** se call karein; incoming call par screen par "Uthao" aayega. Awaaz laptop se.
- **SMS** bhejein / inbox dekhein (agar phone MAP support kare).
- **Contacts** phone se laptop par.
- **Internet ON** → phone ka mobile data laptop par.
- **Hotspot ON** → laptop WiFi hotspot bana dega, doosre mobiles us se connect ho jayenge.

## Masle aur hal
- *"Koi phone connect nahi"* → `systemctl status ofono` chal raha ho, aur phone `bluetoothctl connect` se juda ho.
- *Call lagti hai lekin awaaz nahi* → `~/.config/wireplumber/wireplumber.conf.d/51-phonepc-hfp.conf` mojood ho, phir `systemctl --user restart wireplumber`. Sound settings me "Handsfree" device select karein.
- *SMS error* → phone MAP support nahi karta. (Android phone me ye chalega.)
- *Hotspot nahi banta* → laptop ka WiFi card AP mode support na kare, ya WiFi pehle se kisi network par busy ho.

## Aage kya add ho sakta hai
Ringtone awaaz, WhatsApp Web shortcut, contacts me naya contact add karna.

## SIM features aur secret codes (naya)
Dialer me koi bhi `*...#` code likh kar call dabayein. App Android ki tarah khud pehchan leti hai:

| Code | Kya hota hai |
|---|---|
| `*#06#` | IMEI (type karte hi khul jata hai) |
| `*111#`, `*123#` waghera | USSD: balance, packages, offers. Menu aaye to jawab (1, 2…) popup me likhein |
| `*#21#` / `**21*number#` / `##21#` | Har call forward: check / ON / OFF |
| `*#67#`, `*#61#`, `*#62#` | Busy / na uthane / band hone par forwarding (`**67*num#` waghera bhi) |
| `*#43#` / `*43#` / `#43#` | Call waiting check / ON / OFF |
| `*#31#` / `*31#` / `#31#` | Apna number chupana check / ON / OFF |
| `*#30#` | Caller ID status |
| `**04*purana*naya*naya#` | SIM PIN badalna |
| `**05*PUK*naya*naya#` | PUK se SIM unlock |

**Settings > SIM card** page par: apna number, SIM status, IMSI, ICCID, IMEI, phone model, PIN unlock, call forwarding buttons, call waiting, number chupana, aur **Quick codes** (apne operator ke balance/package codes aik dafa add karein, phir aik click). Right-click se quick code delete hota hai.

**Linux par:** ye features phone ke Bluetooth serial port se chalte hain (HFP me USSD nahi hota). Aik dafa:
```bash
sdptool browse AA:BB:CC:DD:EE:FF | grep -A8 -E "Dial-Up|Serial Port"   # "Channel: N" dekhein
sudo rfcomm bind 0 AA:BB:CC:DD:EE:FF N
```
Phir Settings me port `/dev/rfcomm0` daal kar Save karein.
**Windows par:** wahi COM port kaam karta hai, alag setup nahi.

## ⚡ Fast 4G mode (poori 4G speed)
Bluetooth se sirf 1-2 Mbps aata hai. Is liye internet ke liye phone ka **WiFi hotspot** (ya USB cable par **USB tethering**) use hota hai, jab ke calls, SMS aur USSD Bluetooth par hi rehte hain. Phone phir bhi sirf SIM jacket rehta hai.

1. Phone me aik dafa: Settings > Network/Connectivity > **Internet sharing / Wi-Fi hotspot** ON karein, naam aur password set karein. Phone charger par rakhein.
2. App > **Internet** tab > hotspot ka naam aur password likhein > **Fast 4G mode** ON.
3. Laptop khud us WiFi se connect ho jata hai, aur connection toote to har 30 second baad dobara connect karta hai. USB tethering ho to app use khud pehchan leti hai.
4. **Speed test** button se speed check karein. **Personal Hotspot** se ye 4G internet laptop se doosre devices ko bhi share hota hai (agar laptop ka WiFi card aik saath connect aur hotspot dono support kare. Na kare to doosre devices seedha phone ke hotspot se judein).

**Kaunse phone:** jin 4G keypad phones me "Wi-Fi hotspot" ho, jaise Nokia 4G models (2720 Flip, 6300 4G, 8000 4G, 225 4G, 110 4G waghera, model ki spec check karein). 2G/3G phone se 4G speed nahi milegi.

## 📱 Apps, Play Store, Accounts (v2.0)
- **Apps tab:** Play Store, Phone, Messages, Contacts, Camera (laptop webcam), Calculator, Clock (alarm, stopwatch), Notes, Internet, SIM Toolkit, Browser, WhatsApp Web, YouTube, Gmail, Maps, Files, Settings.
- **Play Store + Android apps:** Google ka official **Android Emulator** (Android 15, Google Play ke saath) "Android engine" ke taur par install hota hai (~4 GB, installer ke aakhir me ya Apps tab se). Phir Play Store se WhatsApp, JazzCash, Easypaisa, TikTok waghera install karein. Ye Apps tab me nazar aati hain aur wahin se khulti hain. OTP SMS ya call aap ke keypad wale number par aata hai jo S7R-d me laptop par nazar aata hai.
  Shart: 8 GB+ RAM, aur BIOS me virtualization ON (installer check karta hai).
- **App Store (iOS apps):** ye mumkin nahi. Apple iOS apps sirf iPhone/iPad/Mac par chalne deta hai, aur Windows ke liye koi jaiz iOS emulator nahi hai. Zyada tar apps ke Android ya web versions Apps tab se chal jate hain.
- **Accounts:** SIM number, aur Google accounts (Play Store, Gmail, YouTube). Google sign-in Android ke andar hota hai, S7R-d password nahi dekhta.
- **Settings:** Network & internet, SIM card & codes, Accounts, Sound & ringtone (4 ringtones + volume, incoming call par bajti hai), Display & style, Dark mode, phone connection, About phone.
- **Linux:** Android apps ke liye Waydroid (`sudo apt install waydroid`).

## v2.2 features
- **OTP auto-copy:** code wala SMS (WhatsApp, Google, bank, JazzCash) aate hi code clipboard me copy ho jata hai aur notification aati hai. Ctrl+V se paste karein.
- **Blocklist:** number ya prefix (`0300123*`) block, hidden/private calls block, "jo contacts me nahi sab block". Blocked call khud kaat di jati hai aur Recents me halki dikhti hai. Recents me right-click se block.
- **Data usage:** phone ke internet ka MB meter (aaj / mahina, 14 din ka chart). Package limit daalein to 80% aur 100% par alert.
- **Contacts:** naya contact, edit, delete, SIM me bhi save, `.vcf` backup aur import. Phone/SIM sync se contacts merge hote hain.
- **Doosre phone se chalayein:** Settings > Remote ON, phir ghar ke kisi bhi phone/tablet ke browser me `http://<laptop-ip>:8766` kholein aur 6-digit PIN daalein.

## 🪟 v4.0: Windows 11 (Fluent) design
- **Naya default look:** Microsoft ki apni apps (Phone Link, Settings) jaisa Fluent 2 design. Mica background, Segoe UI Variable font, left NavigationView (selection pill ke saath), Settings-style cards, Fluent buttons, toggles aur text boxes, Light/Dark dono.
- **Title bar:** app logo, beech me search (contact ya number likhein, Enter = call), daayein phone ka status pill (operator, signal, battery) aur Do not disturb.
- **Phone Link jaisa layout:** left me phone card (connected/signal), beech me content, daayein Dialpad. Call chalte waqt daayein pane me hi call controls (mute, keypad, speaker, hold, add, merge, End call) aate hain, poori screen nahi rukti.
- **Incoming call:** Windows notification ki tarah neeche daayein card, Accept / Decline ke saath.
- **Breadcrumb pages:** "Settings › SIM card" jaisa header, back button. Setup wizard bhi Windows OOBE jaisa steps me.
- **Har window size:** bari window = poora layout, darmiyani = sirf icons wala nav, chhoti = neeche nav.
- Purane styles (iOS, Android) Settings > Display & themes me ab bhi mojood. Screenshots: `screenshots/v4/`.

## 🚀 v3.0: React, realtime, responsive
- **ReactJS UI** (Vite build, `phonepc/static/app` me tayyar, Node.js ki zaroorat nahi). Purana UI `http://127.0.0.1:8765/?ui=classic` par.
- **Realtime:** Server-Sent Events. Call, SMS, OTP aur status bina refresh foran screen par aate hain.
- **Responsive:** chhoti window ya mobile par phone layout (bottom nav). Bari screen par desktop layout: sidebar, beech me content, daayein taraf hamesha dialer. Messages desktop par 2 panes me khulte hain.
- **Themes:** iOS latest (Liquid Glass), Android latest (Expressive), iOS classic, Android classic, 8 accent colors, 7 wallpapers, Dark mode (Auto/ON/OFF), Do not disturb. Store me 9 ready theme packs.
- **Sounds:** 8 ringtones, 4 SMS tones, asli DTMF keypad tones, touch sounds aur volume. Sab app ke andar bante hain, koi file download nahi hoti.
- **S7R-d Store:** S7R-d mini apps (Voice Recorder, Screen Light, QR Maker, Unit Converter…), web apps (WhatsApp Web, YouTube, Facebook, Daraz…), Android apps (Play Store me khulti hain), themes aur ringtones. Install/Remove karne se Apps screen par aati/jaati hain.
- **Phone Master:** health score, phone ka signal/battery/data, laptop ki battery/RAM/CPU/storage, quick toggles (Fast 4G, Hotspot, DND, Hidden block, OTP copy, Balance), safe cleaner (sirf TEMP ki 24 ghante purani files), 14 din data chart, security.

## v3.1: offline, mazboot, tested
- **Offline install:** tamam Python packages `offline/wheels` me hain (Python 3.11, 3.12, 3.13, Windows 64-bit). Installer pehle inhi se install karta hai, internet sirf tab use hota hai jab ye na chalein. Doctor bhi pehle yahin se repair karta hai.
- **Mazbooti:** phone ka port gir jaye to app crash nahi hoti, 5 second baad khud dobara koshish karti hai. Ek waqt me aik hi command phone tak jati hai (lock). Status cache hai taake UI tez rahe.
- **Hifazat:** number, SMS, USSD aur PIN me ghalat characters (jaise line break se chhupi AT commands) rok diye jate hain. Doosri websites app ko command nahi bhej saktin (Origin check). Remote control PIN ke bagair nahi khulta. Sirf http/https links khulte hain.
- **Tests:** `pip install pytest` phir `python -m pytest -q tests` (24 tests, nakli phone par: calls, SMS, USSD, codes, contacts, blocklist, OTP, security, realtime).
- **Size:** zip lagbhag 6 MB hai. Size barhana quality nahi; Python khud (~27 MB) aur Android engine (~4 GB) installer zaroorat par download karta hai.

## v3.3: Android engine naya downloader + S7R-d boot screen
- Android engine ab sdkmanager/Java ke bagair, seedha Google (dl.google.com) se platform-tools, emulator aur Google Play image download karta hai.
  Har download ruk jaye to `.part` file se wahin se resume hota hai, SHA-1 se check hota hai, aur live rangeen progress bar dikhata hai.
  Virtual phone "S7R-d" ki settings khud likhi jati hain (avdmanager ki zaroorat nahi).
- Boot screen: app khulne par aur Android (emulator) boot hone tak "S7R-d" aur neeche "[Built Different]" wali screen, fade/zoom animation aur startup chime (sound) ke saath.
  (Google Play wali Android image ke andar ki boot animation badli nahi ja sakti, is liye ye screen emulator ke upar dikhti hai.)
- iPhone: asli iOS Windows par na qanooni taur par chal sakta hai na technically. App me iOS 26 style mojood hai.
