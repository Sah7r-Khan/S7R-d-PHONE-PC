# S7R-d [PHONE-PC]: Windows Mobile Hotspot ON/OFF (WinRT API). Windows PowerShell 5.1 se chalta hai.
param([string]$Action = "on", [string]$Ssid = "S7R-d PHONE-PC", [string]$Pass = "phonepc123")
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$m = [System.WindowsRuntimeSystemExtensions].GetMethods()
$asTaskOp = ($m | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asTaskAct = ($m | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Await($op, $type) { $t = $asTaskOp.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }
function AwaitAction($a) { $t = $asTaskAct.Invoke($null, @($a)); $t.Wait(-1) | Out-Null }

$null = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType = WindowsRuntime]
$cp = [Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType = WindowsRuntime]::GetInternetConnectionProfile()
if (-not $cp) { "Laptop par internet nahi hai (pehle Mobile data ON karein)"; exit 2 }
$tm = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($cp)
$resType = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult]

if ($Action -eq "off") { $r = Await ($tm.StopTetheringAsync()) $resType; "Success off"; exit 0 }
if ($Action -eq "status") { "$($tm.TetheringOperationalState) $($tm.ClientCount)"; exit 0 }

$cfg = $tm.GetCurrentAccessPointConfiguration()
$cfg.Ssid = $Ssid
$cfg.Passphrase = $Pass
AwaitAction ($tm.ConfigureAccessPointAsync($cfg))
$r = Await ($tm.StartTetheringAsync()) $resType
"$($r.Status) $($r.AdditionalErrorMessage)"
