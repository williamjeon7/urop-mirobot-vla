# 로봇 노트북 원격 접속 — <SERVER_HOST> 역터널 (`ssh robot`)

> **절차** · 확인 2026-11-16 · 로봇 노트북 `kmucs_laptop` (Windows 11, Mirobot COM6, D405 두 대) · <SERVER_HOST>
> 연구실에 로봇 노트북만 켜 두고, 어디서든 <SERVER_HOST> 에 들어가 로봇 노트북의 스크립트(수집 등)를 실행하려고 만든 연결. 팀원 A의 Tailscale 연결([../../Mirobot_data/W11/REMOTE_RUN.md](../../Mirobot_data/W11/REMOTE_RUN.md))과는 따로이고, 같은 sshd 로 들어간다.

**지금 상태 (11/16 12:50)** — 재부팅 뒤 로그인 없이 터널이 열리고, <SERVER_HOST> 에서 `ssh robot` 이 된다. sshd 는 재부팅 때 사라져서 다시 등록했다(4절).

## 1. 구조

```
아무 컴퓨터 ── SSH ──▶ <SERVER_HOST>
                        └─ ssh robot = 127.0.0.1:22122 ◀── 역터널 ── 로봇 노트북 (OasysTunnel 예약 작업)
                                                                     └─ sshd(22) → PowerShell → collect_wide.ps1 등 → Mirobot · D405
```

- 연결은 로봇 노트북이 먼저 <SERVER_HOST> 로 건다(SSH 포트 100). 연구실 망에서 <SERVER_HOST> 로는 나갈 수 있지만, <SERVER_HOST> 에서 노트북으로는 길이 없어서다.
- <SERVER_HOST> 는 명령을 보내고 기록 · 사진을 보는 자리다. 로봇과 카메라는 로봇 노트북이 직접 잡는다.
- `ssh robot` 은 노트북 `<USER>`(관리자) 권한, 높은 무결성 수준으로 들어간다. 관리자 작업도 여기서 된다.

## 2. 설정한 것

### <SERVER_HOST> (`<SERVER_USER>`)

| 파일 | 내용 |
| --- | --- |
| `~/.ssh/id_robot` | <SERVER_HOST> → 노트북 전용 키 (11/16 새로 만듦, `oasys-to-robot-laptop`) |
| `~/.ssh/config` | `Host robot` → `127.0.0.1:22122`, `User user`, `IdentityFile ~/.ssh/id_robot`, `HostKeyAlias robot-laptop` |
| `~/.ssh/authorized_keys` | 노트북 터널 키(`mirobot-windows-tunnel`, W10 에 등록, 지문 `SHA256:L0BPPna…`) 줄에 `permitlisten="127.0.0.1:22122"` 추가. 포트 전달만 되고 로그인 · 명령은 막혀 있다. 바꾸기 전 파일 `authorized_keys.bak_20261116` |

### 로봇 노트북

| 항목 | 내용 |
| --- | --- |
| `C:\ProgramData\ssh\administrators_authorized_keys` | <SERVER_HOST> 공개키 한 줄 추가 (`from="127.0.0.1,::1"` — 역터널로 들어올 때만 쓸 수 있다). 줄 수 3 (팀원 A 키 2 + 이것) |
| 예약 작업 `OasysTunnel` | `<USER>`, 비밀번호 저장 안 함(S4U), 켜질 때 + 5분마다. `<USER_PATH>\AppData\Local\mirobot-tunnel\tunnel.ps1` 이 ssh 를 띄우고 끝나면 10초 뒤 다시 띄운다. 기록 `tunnel-runs.log`, ssh 로그 `tunnel-<날짜>.log` (돌고 있는 동안은 ssh 가 잡고 있어 못 읽는다) |
| 예약 작업 `EnsureSshd` | SYSTEM, 켜질 때 + 5분마다. `C:\ProgramData\mirobot-tunnel\ensure_sshd.ps1` 이 sshd 를 자동 시작으로 맞추고 꺼져 있으면 켠다. 기록 `ensure_sshd.log` |
| sshd 서비스 | `C:\Program Files\OpenSSH\sshd.exe` (OpenSSH 10.4, 팀원 A가 winget 으로 설치), 자동 시작 |

로봇 노트북에서 `config/connection.local.json`을 작성한 뒤 관리자 PowerShell에서 `robot_remote/install_tasks.ps1`을 실행한다. 터널은 로봇 계정의 `~\.ssh\mirobot_oasys` 키와 `mirobot_oasys_known_hosts`를 쓴다. [설치 스크립트](robot_remote/install_tasks.ps1)

## 3. 쓰는 법 (<SERVER_HOST> 에서)

```bash
ssh robot hostname                                   # kmucs_laptop
ssh robot "cd C:\mirobot-vla; git pull"
ssh robot "Start-ScheduledTask MirobotCollect"       # 로봇이 움직인다 — 사용자가 직접
ssh robot "Get-Content C:\mirobot-vla\Mirobot_data\W11\collect_wide_log.jsonl -Tail 5"
```

- 여러 줄 PowerShell 은 따옴표가 꼬이니 스크립트 파일을 UTF-16LE base64 로 바꿔 `powershell -NoProfile -EncodedCommand <…>` 로 보낸다.
- `MirobotCollect` · `MirobotBridge` 는 **Windows 에 로그인해 있을 때만** 돈다(로그온 방식 Interactive). 노트북은 자동 로그인이 꺼져 있으니, 재부팅되면 누군가 로그인해야 수집을 시작할 수 있다. 화면 잠금은 괜찮고 로그아웃은 안 된다.

## 4. 11/16 sshd 가 사라진 일

- **증상** — 관리자 PowerShell 에서 `Set-Service sshd -StartupType Automatic` 가 "지정된 서비스가 지워진 것으로 표시되었습니다"(1072)로 실패. 재부팅 뒤 `ssh robot` 이 `Connection closed by 127.0.0.1 port 22122` 로 바로 끊겼다.
- **원인** — OpenSSH 가 두 가지 깔려 있었다. 11/14 20:07 winget 의 OpenSSH 10.4(`C:\Program Files\OpenSSH`)가 sshd 를 자동 시작으로 등록해 돌고 있었고, 그 뒤 Windows 기본 OpenSSH Server(9.5) 설치가 재부팅 대기(`InstallPending`)로 남아 sshd 서비스를 삭제 예정으로 바꿔 놓았다. 재부팅하자 기본 OpenSSH 는 `Installed` 가 됐지만 sshd 서비스는 없어졌다. 터널은 로그인 없이 정상으로 열렸다(12:43:52).
- **고친 것** (관리자 PowerShell) — `install-sshd.ps1` 은 돌고 있는 ssh-agent 까지 지웠다 다시 만들어 같은 꼬임이 날 수 있어 쓰지 않았다.

  ```powershell
  New-Service -Name sshd -DisplayName 'OpenSSH SSH Server' -BinaryPathName '"C:\Program Files\OpenSSH\sshd.exe"' -StartupType Automatic
  sc.exe privs sshd SeAssignPrimaryTokenPrivilege/SeTcbPrivilege/SeBackupPrivilege/SeRestorePrivilege/SeImpersonatePrivilege
  Start-Service sshd
  ```

- **결과** — `Running`, `Auto`, 재부팅 대기 없음. 설정 · 호스트 키 · 등록 키(`C:\ProgramData\ssh`)는 그대로라 다시 등록한 것은 없다.

## 5. 안 될 때

| 증상 | 볼 것 |
| --- | --- |
| `Connection closed by 127.0.0.1 port 22122` | 터널은 있고 노트북 sshd 가 없다/꺼졌다. `ensure_sshd.log` 에 `sshd service missing` 이면 4절처럼 다시 등록 (연구실에서) |
| `Connection refused` (22122) | 터널이 없다. 노트북이 꺼졌거나 인터넷이 끊겼다. 켜지면 5분 안에 다시 열린다 |
| `ssh robot` 이 멈춰서 안 끝남 | 노트북 망이 갑자기 끊겨 <SERVER_HOST> 쪽에 죽은 터널이 남은 경우. <SERVER_HOST> sshd 가 알아챌 때까지(최대 약 2시간) 22122 를 잡고 있어 새 터널이 못 붙는다. 세션의 `[priv]` 프로세스는 root 소유지만, 그 아래 `sshd: <SERVER_USER>` 프로세스는 우리 계정이라 끝낼 수 있다(11/23 12:24, 노트북에 랜선을 꽂아 Wi-Fi 터널이 죽었을 때). `ss -ltne 'sport = :22122'` 의 `session-<번호>.scope` 를 보고, `/proc/<pid>/cgroup` 이 같은 세션인 `sshd: <SERVER_USER>`(셸 없이 포트만 전달해 `@notty` 가 붙지 않는다)에 `kill -TERM`. 포트가 곧바로 풀리고 노트북 터널이 10초 안에 다시 붙었다. 브리지가 꺼져 있으면 `ssh robot "Start-ScheduledTask -TaskName MirobotBridge"` |
| 브리지가 `WriteFile failed (PermissionError(13 …))` | 로봇 USB(COM6)가 다시 연결돼 브리지가 끊긴 포트를 잡고 있다(11/17 09:26, 로봇 전원을 껐다 켬 등). 브리지를 다시 켠다(`Stop-ScheduledTask MirobotBridge`, 브리지 python 종료, `Start-ScheduledTask MirobotBridge`). 전원을 껐다 켰으면 `Alarm` 이라 호밍도 한다 |
| 노트북 쪽 확인 | 로그인해서 `Get-Content <USER_PATH>\AppData\Local\mirobot-tunnel\tunnel-runs.log -Tail 5` (`start` 뒤에 `exit 255` 가 반복되면 <SERVER_HOST> 에 못 붙는 것) |

## 6. 남은 일

- 재부팅 뒤 로그인 없이 수집을 시작하려면 `MirobotCollect` 를 S4U 로 바꾸거나 자동 로그인을 켜야 한다. 수집 스크립트가 로그인 없는 세션에서 카메라 · 키 입력을 쓸 수 있는지 먼저 봐야 한다. 아직 정하지 않았다.
- Windows 기본 OpenSSH Server(9.5)가 설치된 채 남아 있다. 업데이트가 sshd 를 다시 등록하려 할 수 있어, 수집이 끝난 뒤 지울지 정한다.
- 로봇 노트북을 같이 쓰는 팀원 A에게 알릴 것: <SERVER_HOST> 키가 하나 늘었고, 예약 작업 두 개가 생겼고, sshd 를 다시 등록했다.
