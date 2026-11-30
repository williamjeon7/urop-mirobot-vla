# 참고용 사본. 로봇 노트북에는 install_tasks.ps1 이 만든다.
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
