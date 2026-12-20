# S7R-d [PHONE-PC] Android engine: Google ka official Android Emulator + Google Play Store image.
# Download ~4 GB. Laptop me 8 GB+ RAM aur virtualization (VT-x/AMD-V) ON hona chahiye.
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = "SilentlyContinue"
. (Join-Path $PSScriptRoot "progress.ps1")
Show-Banner "S7R-d [PHONE-PC]  Android engine" "Play Store + Android apps (~4 GB)"
$Root = Join-Path $env:LOCALAPPDATA "S7R-d-PHONE-PC\android"
$Sdk = Join-Path $Root "sdk"; $Dl = Join-Path $Root "downloads"
$Img = "system-images;android-35;google_apis_playstore;x86_64"
function Step($n, $t) { Show-Step $n 6 $t }
function Expand-WithSpinner($zip, $to, $what) {
    New-Item -ItemType Directory -Force $to | Out-Null
    $tar = Join-Path $env:WINDIR "System32\tar.exe"
    if (Test-Path $tar) { $c = Invoke-WithSpinner "$what extract ho raha hai" $tar @("-xf", $zip, "-C", $to) }
    else { $c = Invoke-WithSpinner "$what extract ho raha hai" "powershell.exe" @("-NoProfile", "-Command", "Expand-Archive -LiteralPath '$zip' -DestinationPath '$to' -Force") }
    if ($c -ne 0) { throw "$what extract nahi hua" }
}
New-Item -ItemType Directory -Force $Root, $Sdk, $Dl | Out-Null

function Test-Net {
    # Internet/DNS check: masla ho to saaf bata do
    foreach ($h in @("dl.google.com", "github.com", "www.microsoft.com")) {
        try { [void][Net.Dns]::GetHostAddresses($h); return $true } catch {}
    }
    Write-Host "   DNS kaam nahi kar raha (website ka naam IP me nahi badal raha). DNS cache saaf kar raha hoon..." -ForegroundColor Yellow
    ipconfig /flushdns | Out-Null
    Start-Sleep 3
    foreach ($h in @("dl.google.com", "github.com")) {
        try { [void][Net.Dns]::GetHostAddresses($h); return $true } catch {}
    }
    return $false
}

function Get-File([string[]]$urls, [string]$out, [string]$what) {
    # Har URL 3 dafa try, phir agla source
    foreach ($u in $urls) {
        if (-not $u) { continue }
        for ($i = 1; $i -le 8; $i++) {
            try {
                Write-Host "   $what download ($i/8): $(([uri]$u).Host)" -ForegroundColor DarkGray
                $ProgressPreference = "Continue"
                if ((Download-WithBar $u $out $what) -and (Get-Item $out).Length -gt 1MB) { return $true }
                throw "dobara koshish"
            } catch {
                Write-Host "     nahi hua: $($_.Exception.Message)" -ForegroundColor DarkYellow
                Start-Sleep -Seconds ([math]::Min(20, 3 * $i))
            }
        }
    }
    return $false
}

function Net-Help {
    Write-Host ""
    Write-Host "   Internet se download nahi ho saka. Ye check karein:" -ForegroundColor Red
    Write-Host "    1. Browser me google.com khul raha hai? WiFi/data ON hai?"
    Write-Host "    2. VPN / proxy / antivirus web-shield band karke dobara try karein."
    Write-Host "    3. DNS badlein: Settings > Network > WiFi > Hardware properties > DNS server assignment > Edit >"
    Write-Host "       Manual, IPv4 ON, Preferred 8.8.8.8, Alternate 1.1.1.1 > Save."
    Write-Host "    4. Phir INSTALL-WINDOWS.bat dobara chalayein (jo download ho chuka wo dobara nahi hoga)."
}

if (-not (Test-Net)) { Net-Help; exit 1 }

Step 1 "Virtualization check"
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$hv  = (Get-CimInstance Win32_ComputerSystem).HypervisorPresent
# Jab WSL2 / Hyper-V / Memory Integrity chal raha ho to Windows khud hypervisor hota hai, aur CPU
# "VirtualizationFirmwareEnabled = False" dikhata hai halan ke BIOS me VT-x ON hai. Hypervisor chal raha
# hai to iska matlab hi ye hai ke VT-x ON hai.
if ($hv) {
    Write-Host "   OK: Windows hypervisor chal raha hai (WSL2/Hyper-V), virtualization ON hai." -ForegroundColor Green
} elseif ($cpu.VirtualizationFirmwareEnabled -eq $false) {
    Write-Host "   BIOS me Virtualization (Intel VT-x / AMD SVM) band lag raha hai. Laptop restart karke BIOS me ON karein, phir dobara chalayein." -ForegroundColor Red
    Write-Host "   (Agar aap ko yaqeen hai ke ON hai to:  set S7RD_SKIP_VT_CHECK=1  karke dobara chalayein.)" -ForegroundColor Yellow
    if ($env:S7RD_SKIP_VT_CHECK -ne "1") { exit 1 }
} else {
    Write-Host "   OK: virtualization ON hai." -ForegroundColor Green
}
$whpx = (Get-WindowsOptionalFeature -Online -FeatureName HypervisorPlatform -ErrorAction SilentlyContinue).State
if ($whpx -ne "Enabled") {
    Write-Host "   Windows Hypervisor Platform ON kiya ja raha hai (Admin permission mangi jayegi)..."
    Start-Process powershell -Verb RunAs -Wait -ArgumentList "-NoProfile -Command Enable-WindowsOptionalFeature -Online -FeatureName HypervisorPlatform -All -NoRestart"
    Write-Host "   Is ke baad laptop aik dafa RESTART karna hoga." -ForegroundColor Yellow
}

Step 2 "Google se Android packages ki list"
function Get-Xml([string]$u) {
    for ($i = 1; $i -le 4; $i++) {
        try { return [xml](Invoke-WebRequest $u -UseBasicParsing -TimeoutSec 90).Content }
        catch { Write-Host "     list nahi aayi ($i/4): $($_.Exception.Message)" -ForegroundColor DarkYellow; Start-Sleep (4 * $i) }
    }
    return $null
}
function Pick($xml, [string]$path, [string]$base) {
    $pk = @($xml.GetElementsByTagName("remotePackage") | Where-Object { $_.path -eq $path })
    if (-not $pk.Count) { return $null }
    $stable = @($pk | Where-Object { $_.channelRef -and $_.channelRef.ref -eq "channel-0" })
    $p = if ($stable.Count) { $stable[0] } else { $pk[0] }
    $arc = @($p.archives.archive)
    $a = $arc | Where-Object { $_.'host-os' -eq "windows" } | Select-Object -First 1
    if (-not $a) { $a = $arc | Where-Object { -not $_.'host-os' } | Select-Object -First 1 }
    if (-not $a) { return $null }
    $ck = $a.complete.checksum; if ($ck -isnot [string]) { $ck = $ck.'#text' }
    return @{ url = $base + $a.complete.url; size = [double]$a.complete.size; sha1 = "$ck".ToUpper(); file = [IO.Path]::GetFileName($a.complete.url) }
}
$R = "https://dl.google.com/android/repository/"
$S = "https://dl.google.com/android/repository/sys-img/google_apis_playstore/"
$repo = Get-Xml ($R + "repository2-3.xml")
$sys = Get-Xml ($S + "sys-img2-3.xml")
if (-not $repo -or -not $sys) { Net-Help; exit 1 }
$pkgs = [ordered]@{}
$pkgs["platform-tools"] = Pick $repo "platform-tools" $R
$pkgs["emulator"] = Pick $repo "emulator" $R
$ImgApi = $null
foreach ($api in @(35, 36, 34)) {
    $x = Pick $sys "system-images;android-$api;google_apis_playstore;x86_64" $S
    if ($x) { $pkgs["image"] = $x; $ImgApi = $api; break }
}
foreach ($k in $pkgs.Keys) { if (-not $pkgs[$k]) { Write-Host "   $k Google ki list me nahi mila." -ForegroundColor Red; exit 1 } }
$sum = 0; foreach ($k in $pkgs.Keys) { $sum += $pkgs[$k].size }
Write-Host ("   Kul download: {0}  (platform-tools, emulator, Android {1} + Google Play)" -f (Format-Size $sum), $ImgApi) -ForegroundColor White
Write-Host "   Ye packages Android SDK License ke tehat hain: https://developer.android.com/studio/terms" -ForegroundColor DarkGray

Step 3 "Download (seedha Google se, ruk jaye to wahin se resume)"
function Sha1Ok($f, $want) {
    if (-not $want) { return $true }
    $h = (Get-FileHash $f -Algorithm SHA1).Hash
    return $h -eq $want
}
foreach ($k in $pkgs.Keys) {
    $p = $pkgs[$k]; $zip = Join-Path $Dl $p.file
    if ((Test-Path $zip) -and (Get-Item $zip).Length -eq $p.size) { Write-Host "   [OK] $k pehle se download hai" -ForegroundColor Green; continue }
    $ok = $false
    for ($t = 1; $t -le 2 -and -not $ok; $t++) {
        if (-not (Get-File @($p.url) $zip $k)) { Net-Help; exit 1 }
        Write-Host "   $k check ho raha hai (SHA-1)..." -ForegroundColor DarkGray
        if (Sha1Ok $zip $p.sha1) { $ok = $true } else { Write-Host "   File kharab nikli, dobara download..." -ForegroundColor Yellow; Remove-Item $zip -Force }
    }
    if (-not $ok) { Write-Host "   $k sahi download nahi ho saka." -ForegroundColor Red; exit 1 }
}

Step 4 "Extract"
$ImgDir = Join-Path $Sdk "system-images\android-$ImgApi\google_apis_playstore"
$targets = @{ "platform-tools" = @($Sdk, "platform-tools\adb.exe"); "emulator" = @($Sdk, "emulator\emulator.exe"); "image" = @($ImgDir, "x86_64\system.img") }
foreach ($k in $pkgs.Keys) {
    $dest, $marker = $targets[$k]
    $zip = Join-Path $Dl $pkgs[$k].file
    if ((Test-Path (Join-Path $dest $marker)) -and (Test-Path "$zip.done")) { Write-Host "   [OK] $k pehle se extract hai" -ForegroundColor Green; continue }
    $sub = Split-Path $marker -Parent
    if (Test-Path (Join-Path $dest $sub)) { Remove-Item (Join-Path $dest $sub) -Recurse -Force }
    Expand-WithSpinner $zip $dest $k
    Set-Content "$zip.done" "ok"
}

Step 5 "Virtual phone 'S7R-d' banana"
$Avd = Join-Path $Root "avd"; $AvdDir = Join-Path $Avd "S7R-d.avd"
New-Item -ItemType Directory -Force $AvdDir | Out-Null
$ini = @("avd.ini.encoding=UTF-8", "path=$AvdDir", "target=android-$ImgApi")
Set-Content (Join-Path $Avd "S7R-d.ini") $ini -Encoding ASCII
$cfg = @(
    "AvdId=S7R-d", "avd.ini.displayname=S7R-d [Built Different]", "abi.type=x86_64", "hw.cpu.arch=x86_64",
    "image.sysdir.1=system-images\android-$ImgApi\google_apis_playstore\x86_64\",
    "tag.id=google_apis_playstore", "tag.display=Google Play", "PlayStore.enabled=true",
    "hw.lcd.width=1080", "hw.lcd.height=2400", "hw.lcd.density=420", "hw.initialOrientation=portrait",
    "hw.ramSize=3072", "vm.heapSize=512", "disk.dataPartition.size=8G", "hw.cpu.ncore=4",
    "hw.keyboard=yes", "hw.gpu.enabled=yes", "hw.gpu.mode=auto", "showDeviceFrame=no",
    "hw.audioInput=yes", "hw.audioOutput=yes", "hw.camera.back=webcam0", "hw.camera.front=webcam0",
    "skin.dynamic=yes", "skin.name=1080x2400", "skin.path=_no_skin", "fastboot.forceColdBoot=no"
)
$cfgFile = Join-Path $AvdDir "config.ini"
if (-not (Test-Path $cfgFile)) { Set-Content $cfgFile $cfg -Encoding ASCII } else { Write-Host "   Pehle se bana hai (data mehfooz)" -ForegroundColor DarkGray }
$env:ANDROID_SDK_ROOT = $Sdk; $env:ANDROID_AVD_HOME = $Avd
$acc = Invoke-WithSpinner "Virtualization (WHPX) check" (Join-Path $Sdk "emulator\emulator.exe") @("-accel-check") -ShowOutput
if ($acc -ne 0) { Write-Host "   Hypervisor Platform shayad abhi ON nahi hua: laptop restart karke Android chalayein." -ForegroundColor Yellow }

Step 6 "PATH + environment variables"
function Add-UserPath([string]$dir) {
    if (-not (Test-Path $dir)) { return }
    $p = [Environment]::GetEnvironmentVariable("Path", "User"); if (-not $p) { $p = "" }
    $parts = $p.Split(";") | Where-Object { $_ }
    if ($parts -notcontains $dir) { [Environment]::SetEnvironmentVariable("Path", (($parts + $dir) -join ";"), "User") }
}
Add-UserPath "$Sdk\platform-tools"; Add-UserPath "$Sdk\emulator"
[Environment]::SetEnvironmentVariable("ANDROID_SDK_ROOT", $Sdk, "User")
[Environment]::SetEnvironmentVariable("ANDROID_AVD_HOME", $Avd, "User")
Write-Host "   [OK] adb aur emulator PATH me" -ForegroundColor Green
Write-Host "   Jagah bachane ke liye downloads folder delete kar sakte hain: $Dl" -ForegroundColor DarkGray
Show-Bar "done" 100 @(, @("Android engine 100% tayyar", "Green")); End-Bar "done"
Write-Host "`n  Android engine tayyar! S7R-d app > Apps > Play Store dabayein." -ForegroundColor Green
Write-Host "  Pehli dafa Play Store me apne Google account se sign in karein." -ForegroundColor Green
