# S7R-d installer: live progress bar (MB, speed, time left) for downloads.
function Format-Size([double]$b) {
    if ($b -ge 1GB) { return "{0:N2} GB" -f ($b / 1GB) }
    return "{0:N1} MB" -f ($b / 1MB)
}
function Format-Eta([double]$s) {
    if ($s -lt 0 -or [double]::IsInfinity($s) -or [double]::IsNaN($s)) { return "--:--" }
    $t = [TimeSpan]::FromSeconds([math]::Round($s))
    if ($t.TotalHours -ge 1) { return "{0}h {1:D2}m" -f [int][math]::Floor($t.TotalHours), $t.Minutes }
    return "{0:D2}:{1:D2}" -f [int][math]::Floor($t.TotalMinutes), $t.Seconds
}
# ---------- Rangeen terminal UI ----------
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
$script:Fancy = [bool]($env:WT_SESSION -or $PSVersionTable.PSVersion.Major -ge 7 -or [Environment]::OSVersion.Version.Build -ge 18362)
$script:CFull  = if ($script:Fancy) { [string][char]0x2588 } else { "#" }   # full block
$script:CEmpty = if ($script:Fancy) { [string][char]0x2591 } else { "-" }   # light shade
$script:Spin   = if ($env:WT_SESSION) { @(0x280B,0x2819,0x2839,0x2838,0x283C,0x2834,0x2826,0x2827,0x2807,0x280F) | ForEach-Object { [string][char]$_ } } else { @("|", "/", "-", "\") }
$script:BarW = 30

function Show-Banner([string]$title, [string]$sub) {
    $w = [math]::Max($title.Length, $sub.Length) + 6
    $line = "=" * $w
    Write-Host ""
    Write-Host "  $line" -ForegroundColor DarkCyan
    Write-Host "  ||" -ForegroundColor DarkCyan -NoNewline; Write-Host (" " + $title.PadRight($w - 5)) -ForegroundColor White -BackgroundColor DarkBlue -NoNewline; Write-Host "||" -ForegroundColor DarkCyan
    if ($sub) { Write-Host "  ||" -ForegroundColor DarkCyan -NoNewline; Write-Host (" " + $sub.PadRight($w - 5)) -ForegroundColor Cyan -NoNewline; Write-Host "||" -ForegroundColor DarkCyan }
    Write-Host "  $line" -ForegroundColor DarkCyan
}

function Show-Step([int]$n, [int]$total, [string]$t) {
    Write-Host ""
    Write-Host " " -NoNewline
    Write-Host (" STEP {0}/{1} " -f $n, $total) -ForegroundColor Black -BackgroundColor Cyan -NoNewline
    Write-Host " $t" -ForegroundColor Cyan
    # overall pipeline bar
    $f = [int]([math]::Round(($n - 1) / $total * 20))
    Write-Host "   " -NoNewline
    Write-Host ($script:CFull * $f) -ForegroundColor DarkGreen -NoNewline
    Write-Host ($script:CEmpty * (20 - $f)) -ForegroundColor DarkGray -NoNewline
    Write-Host (" kul kaam {0}%" -f [int](($n - 1) * 100 / $total)) -ForegroundColor DarkGray
}

function Bar-Color([double]$pct) {
    if ($pct -ge 100) { return "Green" }
    if ($pct -ge 66) { return "Cyan" }
    if ($pct -ge 33) { return "Blue" }
    return "Magenta"
}

# parts = @( @("text","Color"), ... )
function Show-Bar([string]$what, [double]$pct, [object[]]$parts) {
    $w = $script:BarW
    Write-Host "`r   " -NoNewline
    if ($pct -ge 0) {
        $f = [int]([math]::Min(100, $pct) / 100 * $w)
        Write-Host ($script:CFull * $f) -ForegroundColor (Bar-Color $pct) -NoNewline
        Write-Host ($script:CEmpty * ($w - $f)) -ForegroundColor DarkGray -NoNewline
        Write-Host (" {0,3}% " -f [int]$pct) -ForegroundColor Yellow -NoNewline
    } else {
        # andaza nahi: chalta hua block (bounce)
        $pos = [int](([Environment]::TickCount / 120) % (2 * ($w - 6)))
        if ($pos -ge ($w - 6)) { $pos = 2 * ($w - 6) - $pos }
        Write-Host ($script:CEmpty * $pos) -ForegroundColor DarkGray -NoNewline
        Write-Host ($script:CFull * 6) -ForegroundColor Cyan -NoNewline
        Write-Host ($script:CEmpty * ($w - 6 - $pos)) -ForegroundColor DarkGray -NoNewline
        Write-Host "  ... " -ForegroundColor Yellow -NoNewline
    }
    $used = $w + 9
    $max = [math]::Max(40, [Console]::WindowWidth - 2)
    foreach ($pt in $parts) {
        $txt = [string]$pt[0] + "  "
        if ($used + $txt.Length -gt $max) { $txt = $txt.Substring(0, [math]::Max(0, $max - $used)) }
        if ($txt) { Write-Host $txt -ForegroundColor $pt[1] -NoNewline }
        $used += $txt.Length
    }
    if ($used -lt $max) { Write-Host (" " * ($max - $used)) -NoNewline }
}
function End-Bar([string]$what) {
    Write-Host ""
}

function Show-Spinner([string]$what, [double]$secs, [int]$i) {
    $c = $script:Spin[$i % $script:Spin.Count]
    Show-Bar $what -1 @(@("$c $what", "White"), @((Format-Eta $secs), "DarkGray"))
}

function Quote-Arg([string]$a) { if ($a -match '[\s"]') { return '"' + ($a -replace '"', '\"') + '"' } else { return $a } }

# Koi bhi bahar ka program chalao, aur jab tak chale spinner + waqt dikhao. Return: exit code.
function Invoke-WithSpinner([string]$what, [string]$file, [string[]]$argv, [switch]$ShowOutput) {
    $o = Join-Path $env:TEMP ("s7rd-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
    $argLine = ($argv | ForEach-Object { Quote-Arg $_ }) -join " "
    $sp = @{ FilePath = $file; NoNewWindow = $true; PassThru = $true; RedirectStandardOutput = "$o.out"; RedirectStandardError = "$o.err" }
    if ($argLine) { $sp.ArgumentList = $argLine }
    try { $p = Start-Process @sp } catch { Write-Host "   $what shuru nahi hua: $($_.Exception.Message)" -ForegroundColor Red; return 1 }
    $sw = [Diagnostics.Stopwatch]::StartNew(); $i = 0
    while (-not $p.HasExited) { Show-Spinner $what ($sw.ElapsedMilliseconds / 1000) $i; $i++; Start-Sleep -Milliseconds 120 }
    $p.WaitForExit()
    $code = $p.ExitCode
    Write-Host "`r   " -NoNewline
    if ($code -eq 0) { Write-Host "[OK]" -ForegroundColor Black -BackgroundColor Green -NoNewline } else { Write-Host "[!!]" -ForegroundColor White -BackgroundColor DarkRed -NoNewline }
    Write-Host (" $what  ({0})" -f (Format-Eta ($sw.ElapsedMilliseconds / 1000))).PadRight([math]::Max(40, [Console]::WindowWidth - 8)) -ForegroundColor $(if ($code -eq 0) { "Green" } else { "Yellow" })
    if ($ShowOutput -or $code -ne 0) {
        foreach ($f in @("$o.out", "$o.err")) {
            Get-Content $f -Tail ($(if ($code -ne 0) { 6 } else { 40 })) -ErrorAction SilentlyContinue | Where-Object { $_.Trim() } | ForEach-Object { Write-Host "      $_" -ForegroundColor DarkGray }
        }
    }
    Remove-Item "$o.out", "$o.err" -ErrorAction SilentlyContinue
    return $code
}

# Ek URL ko live bar ke saath download karo. Return $true/$false
function Download-WithBar([string]$url, [string]$out, [string]$what) {
    # Resume support: adhoora download "$out.part" me rehta hai, agli dafa wahin se aage chalta hai.
    $resp = $null; $in = $null; $fs = $null
    $part = "$out.part"
    try {
        $have = 0.0
        if (Test-Path $part) { $have = [double](Get-Item $part).Length }
        $req = [Net.HttpWebRequest]::Create($url)
        $req.UserAgent = "S7R-d-Installer"
        $req.Timeout = 60000; $req.ReadWriteTimeout = 60000      # 60 sec tak kuch na aaye to dobara (resume)
        $req.AllowAutoRedirect = $true
        if ($have -gt 0) { $req.AddRange([long]$have) }
        $resp = $req.GetResponse()
        $code = [int]$resp.StatusCode
        if ($have -gt 0 -and $code -eq 206) {
            Write-Host ("   Pichla adhoora download mila: {0} se aage chal raha hai" -f (Format-Size $have)) -ForegroundColor DarkCyan
            $fs = New-Object IO.FileStream($part, [IO.FileMode]::Append, [IO.FileAccess]::Write)
            $total = $have + [double]$resp.ContentLength
        } else {
            $have = 0.0
            $fs = [IO.File]::Create($part)
            $total = [double]$resp.ContentLength
        }
        $in = $resp.GetResponseStream()
        $buf = New-Object byte[] 262144
        $done = $have; $sw = [Diagnostics.Stopwatch]::StartNew(); $last = -1000
        $winBytes = $done; $winT = 0.0; $speed = 0.0
        while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) {
            $fs.Write($buf, 0, $n); $done += $n
            $ms = $sw.ElapsedMilliseconds
            if ($ms - $last -ge 400) {
                $dt = ($ms - $winT) / 1000.0
                if ($dt -gt 0) { $inst = ($done - $winBytes) / $dt; $speed = if ($speed -eq 0) { $inst } else { 0.7 * $speed + 0.3 * $inst } }
                $winBytes = $done; $winT = $ms; $last = $ms
                $sp = (Format-Size $speed) + "/s"
                if ($total -gt 0) {
                    $eta = if ($speed -gt 0) { ($total - $done) / $speed } else { -1 }
                    Show-Bar $what ($done * 100 / $total) @(@(("{0} / {1}" -f (Format-Size $done), (Format-Size $total)), "White"), @($sp, "Magenta"), @(("baqi " + (Format-Eta $eta)), "Green"))
                } else {
                    Show-Bar $what -1 @(@((Format-Size $done), "White"), @($sp, "Magenta"))
                }
            }
        }
        $fs.Close(); $fs = $null
        if ($total -gt 0 -and $done -lt $total) { throw ("Download adhoora: {0} / {1} (agli koshish yahin se)" -f (Format-Size $done), (Format-Size $total)) }
        Show-Bar $what 100 @(@((Format-Size $done), "White"), @(("mukammal, " + (Format-Eta ($sw.ElapsedMilliseconds / 1000))), "Green"))
        End-Bar $what
        if (Test-Path $out) { Remove-Item $out -Force }
        Move-Item $part $out
        return $true
    } catch {
        End-Bar $what
        $m = $_.Exception.Message
        if ($m -match "416") { Remove-Item $part -ErrorAction SilentlyContinue }   # part file kharab: naye sire se
        Write-Host "     [!!] ruk gaya: $m" -ForegroundColor Yellow
        return $false
    } finally {
        if ($fs) { $fs.Close() }
        if ($in) { $in.Close() }
        if ($resp) { $resp.Close() }
    }
}

function Get-DirBytes([string]$p) {
    if (-not (Test-Path $p)) { return 0.0 }
    $s = (Get-ChildItem $p -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
    if ($s) { return [double]$s } else { return 0.0 }
}

# sdkmanager ko background me chalao aur us ke % + folder ki growth se live bar dikhao.
# $expectBytes = andaza (kitna download hoga), sirf baqi waqt ke liye.
function Run-SdkWithBar([string]$sm, [string[]]$smArgs, [string]$sdk, [double]$expectBytes, [string]$what) {
    $log = Join-Path $env:TEMP "s7rd-sdk.log"; $err = Join-Path $env:TEMP "s7rd-sdk.err"
    Remove-Item $log, $err -ErrorAction SilentlyContinue
    $argLine = ($smArgs | ForEach-Object { '"' + $_ + '"' }) -join " "
    $yes = Join-Path $env:TEMP "s7rd-yes.txt"
    Set-Content $yes ("y`r`n" * 50) -Encoding ASCII        # har license sawal ka jawab "y"
    # IPv6 / proxy wale networks par sdkmanager "Fetch remote repository" par atak jata hai
    $env:SDKMANAGER_OPTS = "-Djava.net.preferIPv4Stack=true -Djava.net.preferIPv4Addresses=true"
    $p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"`"$sm`" $argLine`"" -NoNewWindow -PassThru `
        -RedirectStandardOutput $log -RedirectStandardError $err -RedirectStandardInput $yes
    # sdkmanager pehle <sdk>\.temp me download karta hai, phir extract. .temp ka size = jo download ho raha hai.
    $tmpDirs = @((Join-Path $sdk ".temp"), (Join-Path $sdk ".downloadIntermediates"))
    $start = Get-DirBytes $sdk
    $sw = [Diagnostics.Stopwatch]::StartNew(); $prevB = 0.0; $prevT = 0.0; $speed = 0.0
    $completed = 0.0; $lastTmp = 0.0; $sawTmp = $false
    $lastMove = 0.0; $prevLog = -1; $StallSec = 300
    while (-not $p.HasExited) {
        Start-Sleep -Milliseconds 1500
        $tmp = 0.0; foreach ($d in $tmpDirs) { $tmp += (Get-DirBytes $d) }
        if ($tmp -gt 0) { $sawTmp = $true }
        if ($tmp -lt $lastTmp) { $completed += $lastTmp }      # aik package download ho kar extract hua
        $lastTmp = $tmp
        $got = if ($sawTmp) { $completed + $tmp } else { [math]::Max(0, (Get-DirBytes $sdk) - $start) }
        $t = $sw.ElapsedMilliseconds / 1000.0
        if ($t - $prevT -gt 0) { $inst = [math]::Max(0, ($got - $prevB) / ($t - $prevT)); $speed = if ($speed -eq 0) { $inst } else { 0.8 * $speed + 0.2 * $inst } }
        if ($got -gt $prevB + 64KB) { $lastMove = $t }
        $logLen = (Get-Item $log -ErrorAction SilentlyContinue).Length
        if ($logLen -ne $prevLog) { $lastMove = $t; $prevLog = $logLen }
        if ($t - $lastMove -gt $StallSec) {
            End-Bar $what
            Write-Host "   $([int]($StallSec/60)) minute se kuch download nahi hua. Atka hua process band karke dobara shuru kar raha hoon..." -ForegroundColor Yellow
            try { & taskkill /PID $p.Id /T /F | Out-Null } catch {}
            $tl = (Get-Content $log -Tail 3 -ErrorAction SilentlyContinue) -join " | "
            if ($tl) { Write-Host "   Aakhri message: $tl" -ForegroundColor DarkGray }
            return 99
        }
        $prevB = $got; $prevT = $t
        $pct = -1; $item = ""
        try {
            $tail = (Get-Content $log -Raw -ErrorAction SilentlyContinue)
            if ($tail) {
                $ms = [regex]::Matches($tail, '(\d{1,3})%\s*([^\r\n\[]*)')
                if ($ms.Count) { $pct = [int]$ms[$ms.Count - 1].Groups[1].Value; $item = $ms[$ms.Count - 1].Groups[2].Value.Trim() }
            }
        } catch {}
        $overall = if ($expectBytes -gt 0) { [math]::Min(99, $got * 100 / $expectBytes) } else { $pct }
        $eta = if ($speed -gt 0 -and $expectBytes -gt $got) { ($expectBytes - $got) / $speed } else { -1 }
        $info = @(@(("{0} / ~{1}" -f (Format-Size $got), (Format-Size $expectBytes)), "White"), @(((Format-Size $speed) + "/s"), "Magenta"), @(("baqi ~" + (Format-Eta $eta)), "Green"))
        if ($item) { $info += , @($item, "DarkGray") }
        Show-Bar $what $overall $info
    }
    Show-Bar $what 100 @(, @(("mukammal, " + (Format-Eta ($sw.ElapsedMilliseconds / 1000))), "Green"))
    End-Bar $what
    return $p.ExitCode
}
