# S7R-d [PHONE-PC]: Windows + Keypad phone guide

Ye version **Windows** par chalta hai aur **keypad phone** ko Bluetooth ke "serial port" (COM port) se control karta hai, wahi AT commands jo purane PC-suite software use karte the.

## Kya kya chalega
| Feature | Windows + keypad phone |
|---|---|
| Laptop se number dial, call uthana, kaatna | ✅ |
| Incoming call screen + notification, caller ka naam | ✅ |
| Recents (missed / incoming / outgoing) | ✅ |
| SMS parhna aur bhejna | ✅ |
| Phone/SIM contacts laptop par | ✅ |
| Signal, operator, phone battery | ✅ (agar phone bataye) |
| iOS / Android style GUI | ✅ |
| **Call ki awaaz laptop ke mic/speaker se** | ⚠ Bluetooth se nahi (neeche "Awaaz" dekhein) |
| Internet (phone ka data) | ⚠ Sirf agar phone "Dial-up Networking" support kare, aur speed 2G/3G jitni |
| Hotspot | ✅ Windows Mobile hotspot (jab laptop par internet ho) |

### Awaaz ka masla, aur hal
Windows kisi bhi app ko Bluetooth ke zariye laptop ko phone ka "handsfree" banane nahi deta. Ye sirf Microsoft ki apni Phone Link app kar sakti hai, aur wo keypad phone se connect nahi hoti. Is liye do raste hain:
1. **Cable trick (sasta):** phone ke headphone jack se laptop ke audio jack tak **3.5mm TRRS cable + splitter** lagayein. Phone ki awaaz laptop ke speaker par aur laptop ka mic phone tak jayega. (Phone me 3.5mm jack hona chahiye.)
2. **Ubuntu USB:** jab poori Bluetooth awaaz chahiye, laptop ko Ubuntu USB se chalayein ([UBUNTU-DUAL-BOOT.md](UBUNTU-DUAL-BOOT.md)). Wahan wahi app awaaz ke saath chalti hai.

## Phone check karein (2 minute)
Sab keypad phones me ye "serial port" nahi hota. Check karne ka tareeqa:
1. Windows Settings > Bluetooth & devices > **Add device** > phone pair karein.
2. **Control Panel > Hardware and Sound > Devices and Printers** me phone par right-click karein > **Properties > Services/Hardware** dekhein. Wahan **"Serial port (SPP)"** ya **"Dial-up Networking (DUN)"** ho to ✅.
   Ya: Settings > Bluetooth > **More Bluetooth settings > COM Ports > Add > Outgoing** > apna phone chunein.
3. **Device Manager > Ports (COM & LPT)** me "Standard Serial over Bluetooth link (**COM5**)" jaisa naam nazar aayega. Ye number yaad rakhein. (Do aayein to pehle aik, na chale to doosra.)

## Install (one-click)
1. Zip extract karein.
2. **INSTALL-WINDOWS.bat** par double-click karein. Installer internet se ye sab khud download aur install karega:
   Python, Flask, pyserial, notifications, app window (pywebview) aur Microsoft WebView2, phir Desktop, Start menu aur auto-start shortcuts bhi bana dega.
3. App khud khulegi: style chunein (iOS / Android), phir **Setup wizard**:
   - **Step 1:** Bluetooth settings khulengi, phone pair karein.
   - **Step 2:** "Phone dhoondo": app tamam Bluetooth COM ports test kar ke sahi port khud chun legi.
   - **Step 3:** "Internet setup": phone ke Bluetooth modem se Windows ka dial-up connection (`PHONE-PC Internet`, `*99#`) khud ban jayega.
4. **Internet tab:** "Mobile data" toggle se phone ka internet laptop par ON/OFF. "Personal Hotspot" toggle Windows Mobile Hotspot ko aap ke naam/password ke saath khud ON karta hai.

## ⚡ Fast 4G mode
Phone ka WiFi hotspot ON karein, phir Internet tab me naam aur password daal kar **Fast 4G mode** ON karein. Is se poori 4G speed milti hai (Bluetooth se sirf 1-2 Mbps). Tafseel README.md me hai.

## Auto-fix (v2.1)
- **Execution policy error khatam:** `INSTALL-WINDOWS.bat` khud Admin permission leta hai, zip ki tamam files "unblock" karta hai, is user ke liye policy `RemoteSigned` set karta hai, aur scripts `Bypass` se chalata hai. `.ps1` file par seedha right-click ki zaroorat nahi, bas `.bat` chalayein.
- **PATH khud:** Python, Python\Scripts, S7R-d folder (`s7rd` command), aur Android engine ho to `adb`, `emulator`, `sdkmanager`, Java. Saath `JAVA_HOME`, `ANDROID_SDK_ROOT` bhi.
- **COM port khud:** phone pair hone ke baad app Windows Bluetooth API se phone par **Serial Port (SPP)** aur **Dial-up (DUN)** services ON karti hai. Windows khud COM port aur modem bana deta hai, phir app test kar ke save karti hai. Manual "COM Ports > Add" ki zaroorat nahi.
- **Doctor:** Settings > Doctor, Start menu > *S7R-d Doctor*, ya terminal me `s7rd doctor`. Ye Python tools, PATH, Bluetooth service, COM port, dial-up aur internet check karta hai, aur jo kharab ho use khud theek karta hai.
- **Background auto-heal:** phone ka jawab band ho jaye (port badal gaya, phone restart hua) to app har 40 second baad khud naya port dhoond kar jod leti hai.
- **Repair:** `INSTALL-WINDOWS.bat` dobara chalane se sab repair/update ho jata hai. Log: `%LOCALAPPDATA%\S7R-d-PHONE-PC\install.log`.

## Masle
- *"Phone se jawab nahi aaya"*: Settings > Doctor chalayein. Phir bhi na bane to Doctor batayega ke phone me SPP service hai ya nahi.
- *SMS ya contacts error*: kuch sastay phones ye AT commands nahi jaante. Calls phir bhi chalengi.
- Phone ko charger par rakhein aur laptop ke paas (5 meter) rakhein.

## SIM features aur secret codes
Dialer me `*#06#`, balance/package USSD codes, call forwarding (`**21*number#`), call waiting (`*43#`) waghera seedha chalte hain. Settings > **SIM card** me SIM ki poori info, quick codes aur forwarding buttons hain. Tafseel README.md me hai.

## v3.2: Hands-Free (HFP) mode, un phones ke liye jin me COM port nahi
Agar Device Manager / PowerShell list me phone ki sirf "Hands-Free" (111F) service ho aur Serial Port (1101) na ho:
1. Phone pair karein, app kholein, Setup wizard me **Phone dhoondo** dabayein (ya Settings > Doctor > Check aur fix).
2. App pehle COM port dhoondti hai. Na mile to phone ke Hands-Free channel se seedha judti hai.
   Agar Windows ka apna Hands-Free driver phone ko pakde ho, to app use band kar deti hai (Admin permission maang sakti hai, Yes dabayein).
3. Kamyab hone par Doctor me "Phone (Hands-Free mode): connected" aata hai.

Is mode me kya chalega:
- Laptop se number dial, incoming call ki screen + caller ID, uthana, kaatna, hold/swap, keypad (DTMF), volume
- Signal, battery aur operator ka naam
- `*123#` jaise codes phone ko bhej diye jate hain, lekin jawab phone ki screen par aata hai

Kya nahi chalega: call ki awaaz laptop par (Windows bahar ki apps ko Bluetooth call audio nahi deta; 3.5mm cable use karein), SMS, contacts, Bluetooth internet.
Ye mode tajurbati hai: asli phone par test nahi hua. Masla ho to Doctor ka screenshot bhejein.
