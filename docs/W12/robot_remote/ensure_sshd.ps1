# 참고용 사본. 로봇 노트북에는 install_tasks.ps1 이 만든다.
# sshd 를 자동 시작으로 맞추고 꺼져 있으면 켠다. 예약 작업 EnsureSshd 가 실행한다 (docs/W12).
$log = 'C:\ProgramData\mirobot-tunnel\ensure_sshd.log'
$s = Get-Service sshd -ErrorAction SilentlyContinue
if (-not $s) { Add-Content $log "$(Get-Date -Format s) sshd service missing"; exit 1 }
$path = (Get-CimInstance Win32_Service -Filter "Name='sshd'").PathName
if ($s.StartType -ne 'Automatic') { $r = sc.exe config sshd start= auto 2>&1; Add-Content $log "$(Get-Date -Format s) set auto ($path): $r" }
if ($s.Status -ne 'Running') { try { Start-Service sshd; Add-Content $log "$(Get-Date -Format s) started ($path)" } catch { Add-Content $log "$(Get-Date -Format s) start failed: $_" } }
