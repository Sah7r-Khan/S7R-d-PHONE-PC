# Laptop par asli Ubuntu install karein (Windows bhi rahega)

Waqt: ~1 ghanta · Chahiye: 8 GB+ USB, internet, laptop charger

## 0) Pehle backup
Zaroori files (photos, documents) USB / Google Drive par copy kar lein. Aam taur par kuch delete nahi hota, lekin backup ke bagair partition ka kaam nahi karna chahiye.

## 1) Ubuntu download
- https://ubuntu.com/download/desktop se **Ubuntu 24.04 LTS** ki ISO file download karein (~6 GB).
- https://rufus.ie se **Rufus** download karein.

## 2) Bootable USB
Rufus kholein → USB select → "SELECT" se Ubuntu ISO → Partition scheme **GPT** → **START**. (USB ka data mit jayega.)

## 3) Windows me jagah khaali karein
- Start par right-click karein → **Disk Management**
- C: drive par right-click karein → **Shrink Volume** → **50000 MB** (50 GB) ya zyada → Shrink
- "Unallocated" jagah ban jayegi. Use waise hi rehne dein.
- **BitLocker** ON ho to: Settings → Privacy & security → Device encryption → Off (ya recovery key kahin likh lein).

## 4) USB se boot
- Laptop restart karein, aur shuru hote hi boot menu wali key dabate rahein:
  HP: **F9** · Dell: **F12** · Lenovo: **F12** ya Novo button · Acer/ASUS: **F12 / Esc / F8**
- USB select karein → "Try or Install Ubuntu".

## 5) Install
- Language: English → **Install Ubuntu**
- Internet connect karein, "Install third-party software" ✔ (WiFi/Bluetooth drivers ke liye zaroori)
- Installation type: **"Install Ubuntu alongside Windows Boot Manager"** chunein
  (Ye option na aaye aur sirf "Erase disk" aaye to **ruk jayein**, aur mujhe screenshot bhejein.)
- Naam/password bana kar install karein → restart → USB nikaal dein.

Ab har dafa laptop on hone par menu aayega: **Ubuntu** ya **Windows Boot Manager**.

## 6) Phone on PC chalayein (Ubuntu ke andar)
```bash
cd ~/Downloads
unzip phone-on-pc.zip
cd phone-on-pc
chmod +x setup.sh
./setup.sh
python3 -m phonepc
```
Phir README.md ke step 4 se phone pair karein.
