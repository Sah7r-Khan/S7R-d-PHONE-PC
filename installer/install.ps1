# S7R-d [PHONE-PC] one-click installer / repair.
# Tamam zaroori cheezein internet se khud download, PATH khud set, COM port khud, masle khud fix.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
. (Join-Path $PSScriptRoot "progress.ps1")
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$App = "S7R-d [PHONE-PC]"
$Src = Split-Path -Parent $PSScriptRoot
$Dest = Join-Path $env:LOCALAPPDATA "S7R-d-PHONE-PC"
New-Item -ItemType Directory -Force $Dest | Out-Null
$Log = Join-Path $Dest "install.log"
try { Start-Transcript -Path $Log -Force | Out-Null } catch {}
$Mode = if (Test-Path (Join-Path $Dest "phonepc")) { "REPAIR / UPDATE" } else { "NEW INSTALL" }
Show-Banner "S7R-d [PHONE-PC]  Installer" "Keypad phone = SIM jacket, laptop = smartphone"
Write-Host "  Mode: $Mode   (log: $Log)" -ForegroundColor DarkGray

function Step($n, $t) { Show-Step $n 8 $t }
function Ok($t) { Write-Host "   " -NoNewline; Write-Host "[OK]" -ForegroundColor Black -BackgroundColor Green -NoNewline; Write-Host " $t" -ForegroundColor Green }
function Warn($t) { Write-Host "   " -NoNewline; Write-Host "[!!]" -ForegroundColor Black -BackgroundColor Yellow -NoNewline; Write-Host " $t" -ForegroundColor Yellow }
function Retry([scriptblock]$b, [int]$n = 3) {
    for ($i = 1; $i -le $n; $i++) { try { return & $b } catch { if ($i -eq $n) { throw }; Warn "Dobara try ($i)..."; Start-Sleep 3 } }
}
function Add-UserPath([string]$dir) {
    if (-not $dir -or -not (Test-Path $dir)) { return }
    $p = [Environment]::GetEnvironmentVariable("Path", "User"); if (-not $p) { $p = "" }
    $parts = $p.Split(";") | Where-Object { $_ }
    if ($parts -notcontains $dir) { [Environment]::SetEnvironmentVariable("Path", (($parts + $dir) -join ";"), "User"); Ok "PATH + $dir" }
    if (($env:Path.Split(";")) -notcontains $dir) { $env:Path += ";$dir" }
}
function Find-Python {
    foreach ($c in @("py -3", "python")) {
        try {
            $exe = & ([scriptblock]::Create("$c -c `"import sys;print(sys.executable)`"")) 2>$null
            if ($LASTEXITCODE -eq 0 -and $exe -and (Test-Path $exe.Trim()) -and $exe -notlike "*WindowsApps*") { return $exe.Trim() }
        } catch {}
    }
    $g = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1
    if ($g) { return $g.FullName }; return $null
}

Step 1 "Execution policy + files unblock"
try { Set-ExecutionPolicy -Scope CurrentUser RemoteSigned -Force -ErrorAction Stop; Ok "CurrentUser: RemoteSigned" } catch { Warn "Policy group policy se locked hai; Bypass mode se chal raha hai" }
$files = @(Get-ChildItem -LiteralPath $Src -Recurse -File); $k = 0
foreach ($f in $files) { Unblock-File -LiteralPath $f.FullName -ErrorAction SilentlyContinue; $k++; if ($k % 10 -eq 0 -or $k -eq $files.Count) { Show-Bar "unblock" ($k * 100 / $files.Count) @(, @("$k / $($files.Count) files", "White")) } }
End-Bar "unblock"
Ok "Files unblock"

Step 2 "Internet check"
try { Retry { Invoke-WebRequest "https://pypi.org/simple/pyserial/" -UseBasicParsing -TimeoutSec 20 | Out-Null }; Ok "Internet theek hai" }
catch { $Offline = $true; Warn "Internet nahi mila. Offline packages se koshish karunga (Python pehle se install hona chahiye)." }

Step 3 "Python"
$py = Find-Python
if (-not $py) {
    Write-Host "   Python download ho raha hai..."
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        [void](Invoke-WithSpinner "winget se Python install ho raha hai" (Get-Command winget).Source @("install", "-e", "--id", "Python.Python.3.12", "--scope", "user", "--silent", "--accept-package-agreements", "--accept-source-agreements"))
        $py = Find-Python
    }
    if (-not $py) {
        $tmp = Join-Path $env:TEMP "python-installer.exe"
        Retry { $ProgressPreference = "Continue"; if (-not (Download-WithBar "https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe" $tmp "Python 3.12")) { throw "Python download nahi hua" } }
        [void](Invoke-WithSpinner "Python install ho raha hai" $tmp @("/quiet", "InstallAllUsers=0", "PrependPath=1", "Include_launcher=1", "Include_test=0"))
        $py = Find-Python
    }
    if (-not $py) { Write-Host "   Python install nahi hua. Log dekhein: $Log" -ForegroundColor Red; exit 1 }
}
$PyDir = Split-Path $py; $pyw = Join-Path $PyDir "pythonw.exe"
Add-UserPath $PyDir; Add-UserPath (Join-Path $PyDir "Scripts")
Ok "Python: $py"

Step 4 "Tools download"
$ErrorActionPreference = "Continue"
[void](Invoke-WithSpinner "pip tayyar ho raha hai" $py @("-m", "ensurepip", "--upgrade"))
$pk = @("flask", "pyserial", "plyer", "pywebview", "psutil")
$wh = Join-Path $Src "offline\wheels"
$rc = 1
if (Test-Path $wh) {
    $rc = Invoke-WithSpinner "Offline packages (zip ke andar) install" $py (@("-m", "pip", "install", "--no-index", "--find-links", $wh, "--disable-pip-version-check") + $pk)
    if ($rc -eq 0) { Ok "Offline install (internet ki zaroorat nahi padi)" }
}
if ($rc -ne 0) { $rc = Invoke-WithSpinner "Packages internet se download + install" $py (@("-m", "pip", "install", "--upgrade", "--disable-pip-version-check") + $pk) }
if ($rc -ne 0) { $rc = Invoke-WithSpinner "Packages (user mode) install" $py (@("-m", "pip", "install", "--user", "--upgrade") + $pk) }
if ($rc -ne 0) { [void](Invoke-WithSpinner "Zaroori packages install" $py @("-m", "pip", "install", "--user", "flask", "pyserial", "plyer")); Warn "pywebview nahi laga, app browser me khulegi" }
$ErrorActionPreference = "Stop"
Ok "Tools ready"

Step 5 "Microsoft WebView2"
$wvKey = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
$wv = (Get-ItemProperty "HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\$wvKey" -ErrorAction SilentlyContinue) -or (Get-ItemProperty "HKCU:\Software\Microsoft\EdgeUpdate\Clients\$wvKey" -ErrorAction SilentlyContinue)
if (-not $wv) {
    try { $tmp = Join-Path $env:TEMP "webview2.exe"; Retry { $ProgressPreference = "Continue"; if (-not (Download-WithBar "https://go.microsoft.com/fwlink/p/?LinkId=2124703" $tmp "WebView2")) { throw "WebView2 download nahi hua" } }
        [void](Invoke-WithSpinner "WebView2 install ho raha hai" $tmp @("/silent", "/install")); Ok "WebView2 install" } catch { Warn "WebView2 nahi laga, app browser me khulegi" }
} else { Ok "Pehle se mojood" }

Step 6 "App copy + shortcuts + PATH"
Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$PyDir*" } | Stop-Process -Force -ErrorAction SilentlyContinue
foreach ($d in @("phonepc", "installer", "offline")) { $t = Join-Path $Dest $d; if (Test-Path $t) { Remove-Item $t -Recurse -Force }; if (Test-Path (Join-Path $Src $d)) { Copy-Item (Join-Path $Src $d) $Dest -Recurse } }
Copy-Item (Join-Path $Src "*.md") $Dest -Force -ErrorAction SilentlyContinue
# 's7rd' command: koi bhi terminal se app / doctor
Set-Content (Join-Path $Dest "s7rd.cmd") "@echo off`r`ncd /d `"%~dp0`"`r`nif /i `"%1`"==`"doctor`" (`"$py`" -m phonepc.doctor & pause & exit /b)`r`nstart `"`" `"$pyw`" -m phonepc" -Encoding ASCII
Add-UserPath $Dest
$ws = New-Object -ComObject WScript.Shell
foreach ($t in @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("Programs"), [Environment]::GetFolderPath("Startup"))) {
    $s = $ws.CreateShortcut((Join-Path $t "$App.lnk"))
    $s.TargetPath = $pyw; $s.Arguments = "-m phonepc"; $s.WorkingDirectory = $Dest
    $s.IconLocation = "$env:SystemRoot\System32\shell32.dll,197"; $s.Description = "Keypad phone = SIM jacket, laptop = smartphone"; $s.Save()
}
$s = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath("Programs")) "S7R-d Doctor (auto-fix).lnk"))
$s.TargetPath = (Join-Path $Dest "s7rd.cmd"); $s.Arguments = "doctor"; $s.WorkingDirectory = $Dest; $s.Save()
Ok "Desktop, Start menu, auto-start, 's7rd' command"

Step 7 "Bluetooth"
try { Set-Service bthserv -StartupType Automatic; Start-Service bthserv; Ok "Bluetooth service ON" } catch { Warn "Bluetooth service start nahi hui" }
$bt = Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq "OK" }
if ($bt) { Ok "Bluetooth adapter mojood" } else { Warn "Bluetooth adapter nahi mila / band hai. Settings > Bluetooth ON karein." }

Step 8 "Doctor: check + auto-fix (PATH, tools, COM port, dial-up)"
Push-Location $Dest; $ErrorActionPreference = "Continue"
& $py -m phonepc.doctor
$ErrorActionPreference = "Stop"; Pop-Location

Write-Host "`n[Optional] Play Store + Android apps ke liye Android engine (~4 GB)." -ForegroundColor Cyan
$ans = Read-Host "   Abhi install karein? (Y/N, baad me Apps tab se bhi ho sakta hai)"
if ($ans -match '^[Yy]') { & (Join-Path $Dest "installer\android-engine.ps1") }

Show-Bar "done" 100 @(, @("Installation 100% mukammal", "Green")); End-Bar "done"
Write-Host "`n  $App tayyar!  Masla ho to Start menu > 'S7R-d Doctor' ya terminal me: s7rd doctor`n" -ForegroundColor Green
try { Stop-Transcript | Out-Null } catch {}
# App normal user ke taur par kholo (admin window se nahi)
$exp = "$env:WINDIR\explorer.exe"; Start-Process $exp -ArgumentList "`"$(Join-Path ([Environment]::GetFolderPath('Desktop')) "$App.lnk")`""
