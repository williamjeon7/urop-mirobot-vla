# 로봇 노트북에 OASYS 역터널 예약 작업 두 개를 만든다 (11/16 OASYS 에서 ssh robot 으로 실행한 것과 같은 내용).
# config/connection.local.json 을 작성한 뒤, 로봇 계정의 관리자 PowerShell 에서 실행한다.
# 설명: docs/W12/README.md#doc-robot-remote
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'Stop'
$tdir = (Join-Path $env:LOCALAPPDATA 'mirobot-tunnel')
$sdir = 'C:\ProgramData\mirobot-tunnel'
New-Item -ItemType Directory -Force $tdir, $sdir | Out-Null
$connectionFile = Join-Path $PSScriptRoot '..\..\..\config\connection.local.json'
if (-not (Get-Content -Raw -LiteralPath $connectionFile | ConvertFrom-Json).tunnel_port) { throw 'config/connection.local.json needs tunnel_port' }
Copy-Item -LiteralPath $connectionFile -Destination $tdir -Force

# 1. tunnel loop (runs as user, S4U). One ssh at a time; restarts 10 s after it exits.
@'
# OASYS 역터널: OASYS 127.0.0.1:<tunnel_port> -> 이 노트북 sshd(22). 예약 작업 OasysTunnel 이 실행한다 (docs/W12).
$dir = (Join-Path $env:LOCALAPPDATA 'mirobot-tunnel')
$ssh = @('C:\Program Files\OpenSSH\ssh.exe', 'C:\Windows\System32\OpenSSH\ssh.exe') | Where-Object { Test-Path $_ } | Select-Object -First 1
$runs = Join-Path $dir 'tunnel-runs.log'
$connection = Get-Content -Raw (Join-Path $dir 'connection.local.json') | ConvertFrom-Json
$destination = "$($connection.server_user)@$($connection.server_address)"
if (-not $connection.tunnel_port) { throw 'connection.local.json needs tunnel_port' }
while ($true) {
    $log = Join-Path $dir ('tunnel-' + (Get-Date -Format yyyyMMdd) + '.log')
    Add-Content $runs "$(Get-Date -Format s) start $ssh"
    & $ssh -i "$env:USERPROFILE\.ssh\mirobot_oasys" -o IdentitiesOnly=yes -o BatchMode=yes -o ExitOnForwardFailure=yes `
        -o ServerAliveInterval=15 -o ServerAliveCountMax=3 -o ConnectTimeout=8 `
        -o "UserKnownHostsFile=$env:USERPROFILE\.ssh\mirobot_oasys_known_hosts" -o StrictHostKeyChecking=yes `
        -E $log -p $connection.ssh_port -N -R "127.0.0.1:$($connection.tunnel_port):127.0.0.1:22" $destination
    Add-Content $runs "$(Get-Date -Format s) exit $LASTEXITCODE"
    Start-Sleep -Seconds 10
}
'@ | Set-Content -Encoding UTF8 (Join-Path $tdir 'tunnel.ps1')

# 2. sshd guard (runs as SYSTEM): automatic start + start if stopped
@'
# sshd 를 자동 시작으로 맞추고 꺼져 있으면 켠다. 예약 작업 EnsureSshd 가 실행한다 (docs/W12).
$log = 'C:\ProgramData\mirobot-tunnel\ensure_sshd.log'
$s = Get-Service sshd -ErrorAction SilentlyContinue
if (-not $s) { Add-Content $log "$(Get-Date -Format s) sshd service missing"; exit 1 }
$path = (Get-CimInstance Win32_Service -Filter "Name='sshd'").PathName
if ($s.StartType -ne 'Automatic') { $r = sc.exe config sshd start= auto 2>&1; Add-Content $log "$(Get-Date -Format s) set auto ($path): $r" }
if ($s.Status -ne 'Running') { try { Start-Service sshd; Add-Content $log "$(Get-Date -Format s) started ($path)" } catch { Add-Content $log "$(Get-Date -Format s) start failed: $_" } }
'@ | Set-Content -Encoding UTF8 (Join-Path $sdir 'ensure_sshd.ps1')

function Every5MinTrigger {
    $t = New-ScheduledTaskTrigger -Daily -At 00:00
    $t.Repetition = (New-ScheduledTaskTrigger -Once -At 00:00 -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration (New-TimeSpan -Days 1)).Repetition
    $t
}
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)

$a1 = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$tdir\tunnel.ps1`""
$p1 = New-ScheduledTaskPrincipal -UserId "$env:COMPUTERNAME\$env:USERNAME" -LogonType S4U -RunLevel Limited
Register-ScheduledTask -TaskName OasysTunnel -Action $a1 -Principal $p1 -Settings $settings `
    -Trigger @((New-ScheduledTaskTrigger -AtStartup), (Every5MinTrigger)) `
    -Description 'OASYS reverse tunnel -> sshd 22 (docs/W12)' -Force | Out-Null

$a2 = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$sdir\ensure_sshd.ps1`""
$p2 = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
$s2 = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName EnsureSshd -Action $a2 -Principal $p2 -Settings $s2 `
    -Trigger @((New-ScheduledTaskTrigger -AtStartup), (Every5MinTrigger)) `
    -Description 'Keep sshd automatic and running (docs/W12)' -Force | Out-Null

Get-ScheduledTask OasysTunnel, EnsureSshd | ForEach-Object { "$($_.TaskName): $($_.State) / $($_.Principal.UserId) $($_.Principal.LogonType) / triggers $($_.Triggers.Count)" }
Start-ScheduledTask EnsureSshd
Start-ScheduledTask OasysTunnel
