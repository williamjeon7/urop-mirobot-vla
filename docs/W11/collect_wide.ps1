# 넓은 범위 학습 데이터 자동 수집 (로봇 노트북, 사람 없이). 사용법: Mirobot_data/W11/COLLECT_WIDE.md
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File docs\W11\collect_wide.ps1 T31 T32 T33
#   powershell -NoProfile -ExecutionPolicy Bypass -File docs\W11\collect_wide.ps1 -All
#   powershell -NoProfile -ExecutionPolicy Bypass -File docs\W11\collect_wide.ps1 -DryRun T31
#
# 배치마다: ① 브리지(MirobotBridge) 켜기 → ② docs/W11/remote_eval/rearrange.py 로 블록을 그 배치로 옮기기
# → ③ 브리지 끄기 (COM 포트·카메라를 capture 에 넘긴다) → ④ 빨·초·파 capture --auto --wide --yes (T31 부터 자동 번호).
# 끝난 배치·색은 기록(Mirobot_data/W11/collect_wide_log.jsonl)을 보고 건너뛴다.
# 재배치가 -MaxArrangeTries(3)번 실패한 배치는 layout_given_up 으로 적고 건너뛰며, 연달아 -MaxLayoutFailsInRow(2)개면 멈춘다 (11/17).
# 끝나면(멈춰도) 브리지를 다시 켜 둔다 (-LeaveBridgeOff 로 끈 채 둘 수 있다).
param(
    [Parameter(Position = 0, ValueFromRemainingArguments = $true)][string[]]$Layouts = @(),
    [switch]$All,
    [switch]$DryRun,
    [switch]$LeaveBridgeOff,
    [string]$LayoutsJson = "docs/W11/data/train_layouts_wide.json",
    [string]$Port = "COM6",
    [string]$TrialRoot = "Mirobot_data/W11",
    # 녹화 번호를 T<FirstTrial> 부터 매긴다 (capture --first-trial). 그보다 작은 번호의 폴더는 건드리지 않는다.
    # T1–T30 = W11 첫 학습 데이터라 기본 31. 빈 폴더(예: -TrialRoot Mirobot_data/W12)에 넣어도 T31 부터 (11/17).
    # 1 이면 예전처럼 T1 부터 (11/16 W12 시험 수집 TEST1)
    [int]$FirstTrial = 31,
    # 11/17 사용자: 재배치를 이만큼 해도 안 되면 그 배치는 실패로 적고 다음 배치로 (예전: 될 때까지)
    [int]$MaxArrangeTries = 3,
    # 배치를 연달아 이만큼 건너뛰면 전체를 멈춘다 (블록이 매트 밖으로 떨어지는 등 구조적인 문제)
    [int]$MaxLayoutFailsInRow = 2,
    # 11/18 사용자: 사람이 연구실에서 블록을 배치 좌표대로 놓는다. 재배치(rearrange) 대신 브리지를 켜 두고
    # <TrialRoot>/place_ok.txt 에 배치 이름이 적히기를 기다렸다가 녹화한다 (원격 채팅이 손목 카메라로 확인한 뒤 적는다)
    [switch]$ManualPlace
)
$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $Repo
$Python = Join-Path $Repo "docs\W9\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force -Path (Join-Path $Repo $TrialRoot) | Out-Null   # 기록 파일보다 먼저 (새 폴더일 때)
$Log = Join-Path $Repo "$TrialRoot\collect_wide_log.jsonl"
$Converted = Join-Path $Repo "$TrialRoot\collect_wide_layouts_rearrange.json"
# 버린 녹화: Mirobot_data/<저장 폴더> -> Mirobot_data/trash/<저장 폴더> (기본 W11 은 예전과 같은 trash\W11)
$Trash = Join-Path $Repo ("Mirobot_data\trash\" + (($TrialRoot -replace '^Mirobot_data[\\/]', '') -replace '/', '\'))
$Colors = @("red", "green", "blue")

function Say($text) { Write-Host "$(Get-Date -Format HH:mm:ss) [collect] $text" }
function Write-Log($row) {
    $row["at"] = (Get-Date).ToString("yyyy-MM-ddTHH:mm:sszzz")
    Add-Content -Path $Log -Value ($row | ConvertTo-Json -Compress -Depth 5) -Encoding UTF8
}

# --- 배치 좌표: train_layouts_wide.json [가로, 세로] -> rearrange.py 가 읽는 [세로, 가로] ---
$doc = Get-Content $LayoutsJson -Raw -Encoding UTF8 | ConvertFrom-Json
$names = @($doc.layouts.PSObject.Properties.Name)
$rearrange = [ordered]@{}
foreach ($name in $names) {
    $l = $doc.layouts.$name
    $rearrange[$name] = [ordered]@{}
    foreach ($c in $Colors) { $rearrange[$name][$c] = @([double]$l.$c[1], [double]$l.$c[0]) }
}
if ($All) { $Layouts = $names }
if (-not $Layouts) { throw "배치 이름을 주거나 -All 을 붙인다 (예: collect_wide.ps1 T31 T32)." }
$unknown = @($Layouts | Where-Object { $_ -notin $names })
if ($unknown) { throw "$LayoutsJson 에 없는 배치: $($unknown -join ', ')" }

# --- 이미 끝난 배치 · 색 (기록에서) ---
$done = @{}
if (Test-Path $Log) {
    foreach ($line in Get-Content $Log -Encoding UTF8) {
        if (-not $line.Trim()) { continue }
        $r = $line | ConvertFrom-Json
        if ($r.event -eq "capture_ok") { $done["$($r.layout)/$($r.color)"] = $r.trial }
        if ($r.event -in @("grasp_missed", "discarded")) { $done.Remove("$($r.layout)/$($r.color)") }   # 버린 녹화는 다시 찍는다
    }
}

function Pending($name) { @($Colors | Where-Object { -not $done.ContainsKey("$name/$_") }) }

# --- 사전 검사: 남은 배치마다 세 색 경로를 계산해 본다. 하나라도 안 되면 로봇을 움직이기 전에 멈춘다 ---
$pendingLayouts = @($Layouts | Where-Object { (Pending $_).Count -gt 0 })
foreach ($name in $Layouts) { if (-not (Pending $name)) { Say "$name : 세 색 모두 끝남 — 건너뜀" } }
if ($pendingLayouts) {
    & $Python docs/W11/collect_wide_check.py $LayoutsJson @pendingLayouts
    $checkFailed = $LASTEXITCODE -ne 0
} else { $checkFailed = $false }
if ($DryRun) {
    Say "-DryRun: 로봇 · 브리지 · 카메라는 건드리지 않았다."
    return
}
if ($checkFailed) {
    throw "경로를 만들 수 없는 배치가 있어 시작하지 않는다 (위 CHECK_FAIL). 배치 파일을 다시 뽑거나 그 배치를 빼고 실행한다."
}
if (-not $pendingLayouts) { Say "남은 배치가 없다."; return }
$rearrange | ConvertTo-Json -Depth 5 | Set-Content -Path $Converted -Encoding UTF8

# --- 브리지 켜기 / 끄기 (docs/W11/remote_eval/bridge_restart.sh 와 같은 방법) ---
function Stop-Bridge {
    Stop-ScheduledTask -TaskName MirobotBridge -ErrorAction SilentlyContinue
    Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -match "robot\.policy_bridge" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    for ($i = 0; $i -lt 30; $i++) {
        if (-not (Get-NetTCPConnection -LocalPort 8891 -State Listen -ErrorAction SilentlyContinue)) { break }
        Start-Sleep 1
    }
    Start-Sleep 3   # COM 포트와 카메라가 풀릴 시간
}
function Start-Bridge {
    Stop-Bridge
    Start-ScheduledTask -TaskName MirobotBridge
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep 2
        try {
            $h = Invoke-RestMethod -Uri http://127.0.0.1:8891/health -TimeoutSec 5
            if ($h.ok -and -not $h.fault -and -not $h.camera_error -and -not $h.external_camera_error) { return }
        } catch { }
    }
    throw "브리지가 120초 안에 정상으로 켜지지 않음 (브리지 폴더의 bridge.log 확인)"
}

function Trial-Folders {
    @(Get-ChildItem -Path $TrialRoot -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^T\d+_(red|green|blue)$' } | ForEach-Object { $_.Name })
}

function Capture($name, $color) {
    $before = Trial-Folders
    $cargs = @("-m", "docs.W9.d405.capture", "--teleop", "--auto", "--wide", "--yes", "--start-on-motion",
        "--color", $color, "--seed", "2",
        "--reference", "docs/W6/poses/pickup-$color-s2.jsonl",
        "--mapping-gcode", "trajectories/2026_10_11-w6-pickup-$color-s2-e5.gcode",
        "--color-profile", "docs/W9/data/calibration/classic_mini.json",
        "--external-serial", "262422270733",
        "--external-color-profile", "docs/W9/data/calibration/classic_mini_270733.json",
        "--initial-s", "40", "--open-s", "40", "--closed-s", "60", "--gripper-seconds", "1.0",
        "--port", $Port, "--serial", "262422272124", "--execute", "--trial-root", $TrialRoot, "--first-trial", $FirstTrial)
    Say "$name $color : capture 시작"
    $ErrorActionPreference = "Continue"   # PowerShell 5.1: 파이썬 stderr 한 줄이 Stop 에서 스크립트를 끊는다 (11/15)
    & $Python @cargs | Out-Host   # 함수 반환값($true/$false)에 섞이지 않게
    $code = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
    $new = @(Trial-Folders | Where-Object { $_ -notin $before })
    $folder = if ($new.Count -eq 1) { $new[0] } else { $null }
    if ($code -eq 0 -and $folder -and $folder -match "^T(\d+)_") {
        if ([int]$Matches[1] -lt $FirstTrial) {
            Write-Log ([ordered]@{ event = "stopped"; layout = $name; color = $color; trial = $folder;
                    reason = "trial number below T$FirstTrial — T1–T30 has a gap" })
            throw "$folder 로 저장됐다 (T$FirstTrial 보다 작음): T1–T30 에 빈 번호가 있다. 확인 전까지 멈춘다."
        }
        # 11/16: 녹화가 블록을 실제로 집었는지 손목 마지막 사진으로 본다. 놓쳤으면 버리고 다시 찍는다 (사용자: 잘못된 건 버려)
        $ErrorActionPreference = "Continue"
        $check = & $Python docs/W11/check_grasp.py (Join-Path $TrialRoot $folder) $color 2>&1 | ForEach-Object { "$_" }
        $held = $LASTEXITCODE -eq 0
        $ErrorActionPreference = "Stop"
        if ($held) {
            # 11/16: 밝기 · 색이 T1–T30 과 다르면 버리고 노출 · 화이트밸런스를 다시 맞춘 뒤 다시 찍는다
            $ErrorActionPreference = "Continue"
            $light = & $Python docs/W11/check_lighting.py (Join-Path $TrialRoot $folder) 2>&1 | ForEach-Object { "$_" }
            $lightOk = $LASTEXITCODE -eq 0
            $ErrorActionPreference = "Stop"
            if (-not $lightOk) {
                New-Item -ItemType Directory -Force -Path $Trash | Out-Null
                $moved = Join-Path $Trash ("{0}_wide_lighting_{1}" -f $folder, (Get-Date -Format yyyyMMdd_HHmmss))
                Move-Item -Path (Join-Path $TrialRoot $folder) -Destination $moved
                Write-Log ([ordered]@{ event = "lighting_out"; layout = $name; color = $color; trial = $folder; lighting = "$light"; moved_to = $moved })
                Say "$name $color : 밝기 · 색이 기준 밖 ($light) — 녹화를 버리고 카메라를 다시 맞춘다"
                Calibrate-Cameras | Out-Null
                return $false
            }
            Write-Log ([ordered]@{ event = "capture_ok"; layout = $name; color = $color; trial = $folder; grasp = "$check"; lighting = "$light" })
            $done["$name/$color"] = $folder
            Say "$name $color : $folder 저장 ($check)"
            return $true
        }
        New-Item -ItemType Directory -Force -Path $Trash | Out-Null
        $moved = Join-Path $Trash ("{0}_wide_missed_{1}" -f $folder, (Get-Date -Format yyyyMMdd_HHmmss))
        Move-Item -Path (Join-Path $TrialRoot $folder) -Destination $moved
        Write-Log ([ordered]@{ event = "grasp_missed"; layout = $name; color = $color; trial = $folder; grasp = "$check"; moved_to = $moved })
        Say "$name $color : 집기 놓침 ($check) — 녹화를 버리고 다시 찍는다"
        return $false
    }
    # 실패: 녹화 폴더를 trash 로 옮겨 다음 번호가 밀리지 않게 하고 멈춘다
    $moved = $null
    if ($folder) {
        New-Item -ItemType Directory -Force -Path $Trash | Out-Null
        $moved = Join-Path $Trash ("{0}_wide_failed_{1}" -f $folder, (Get-Date -Format yyyyMMdd_HHmmss))
        Move-Item -Path (Join-Path $TrialRoot $folder) -Destination $moved
    }
    Write-Log ([ordered]@{ event = "capture_failed"; layout = $name; color = $color; exit_code = $code;
            trial = $folder; moved_to = $moved })
    Say "$name $color : capture 실패 (종료 코드 $code) — 블록을 다시 맞추고 다시 찍는다"
    return $false
}

function Calibrate-Cameras {
    # 브리지를 끈 상태에서 두 카메라의 노출 · 화이트밸런스를 T1–T30 밝기 · 색에 맞춘다 (docs/W11/remote_eval/calib_exposure.py).
    # 결과는 이 저장소와 브리지 사본 루트의 camera_exposure.json 에 써서 녹화 · 브리지가 같은 값을 쓴다.
    Stop-Bridge
    $ErrorActionPreference = "Continue"
    $out = & $Python docs/W11/remote_eval/calib_exposure.py $Repo "$env:USERPROFILE\mirobot-vla" 2>&1 | ForEach-Object { "$_" }
    $ErrorActionPreference = "Stop"
    $last = ($out | Where-Object { $_ -match "CALIB_DONE" } | Select-Object -Last 1)
    Write-Log ([ordered]@{ event = "camera_calibrated"; result = "$last" })
    Say "카메라 노출 · 화이트밸런스 맞춤: $last"
}

function Arrange-Layout($name) {
    # 브리지를 켜고 rearrange 로 블록을 배치에 맞춘 뒤 브리지를 끈다. 실패하면 호밍하고 다시, $MaxArrangeTries 번까지
    # (11/16 사용자: 될 때까지 → 11/17 사용자: 3번 해도 안 되면 실패로 적고 다음 배치로). 결과는 $script:arrangeOk
    if ($ManualPlace) {
        Start-Bridge   # 원격에서 손목 · 외부 카메라로 놓인 자리를 재 볼 수 있게. 로봇은 움직이지 않는다
        $go = Join-Path $TrialRoot "place_ok.txt"
        Remove-Item $go -ErrorAction SilentlyContinue
        Write-Log ([ordered]@{ event = "await_placement"; layout = $name; colors = @(Pending $name) })
        Say "$name : 사람이 블록을 놓기를 기다린다 ($go 에 '$name' 이 적히면 녹화)"
        while (-not ((Test-Path $go) -and ((Get-Content $go -Raw).Trim() -eq $name))) { Start-Sleep 2 }
        Remove-Item $go
        Write-Log ([ordered]@{ event = "placed_by_hand"; layout = $name })
        $script:arrangeOk = $true
        Stop-Bridge
        return
    }
    Start-Bridge
    $script:arrangeOk = $false
    $last = ""
    for ($attempt = 1; $attempt -le $MaxArrangeTries; $attempt++) {
        $env:WIDE = "1"
        $env:C_SIGN = "0"        # 30° 넘게 돌아간 블록은 손목 C 로 못 세운다 (C 한계 30°, 홈 파인 손가락). 자리만 맞춘다
        $env:YAW_OK_DEG = "45"   # 돌아간 블록도 C 0 으로 집힌다 (손목 사진으로 확인) — 각도는 layout.json 에 남는다
        $ErrorActionPreference = "Continue"
        $out = & $Python docs/W11/remote_eval/rearrange.py $Converted $name 2>&1 | ForEach-Object { "$_" }
        $code = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        Remove-Item Env:WIDE, Env:C_SIGN, Env:YAW_OK_DEG
        $out | ForEach-Object { Write-Host "    $_" }
        $last = ($out | Where-Object { $_.Trim() } | Select-Object -Last 1)
        if ($code -eq 0 -and $last -match "^REARRANGED $name ") { $script:arrangeOk = $true; break }
        Write-Log ([ordered]@{ event = "rearrange_failed"; layout = $name; attempt = $attempt; exit_code = $code; last_line = $last })
        Say "$name : 배치 실패 ($attempt / $MaxArrangeTries 번째) — 브리지를 다시 켜고 호밍한다"
        Start-Bridge
        $ErrorActionPreference = "Continue"
        & $Python -c "import sys; sys.path.insert(0, '.'); from server.policy_client import PolicyClient; print(PolicyClient('http://127.0.0.1:8891', timeout_s=300).prepare()['state'])" 2>&1 | ForEach-Object { Write-Host "    homing: $_" }
        $ErrorActionPreference = "Stop"
    }
    if ($script:arrangeOk) {
        Write-Log ([ordered]@{ event = "rearranged"; layout = $name; result = $last })
    } else {
        Write-Log ([ordered]@{ event = "layout_given_up"; layout = $name; tries = $MaxArrangeTries; last_line = $last })
        Say "$name : 배치를 $MaxArrangeTries 번 해도 맞추지 못해 이 배치는 건너뛴다 (다시 실행하면 다시 시도)"
    }
    Stop-Bridge
}

$bridgeWanted = -not $LeaveBridgeOff
try {
    Calibrate-Cameras | Out-Null   # 시작할 때 한 번 맞춘다 (사용자 11/16: 밝기 같은 조건을 일정하게)
    $failsInRow = 0
    $skippedLayouts = @()
    foreach ($name in $pendingLayouts) {
        $todo = Pending $name
        Say "$name : 남은 색 $($todo -join ', ') — 브리지를 켜고 블록을 배치로 옮긴다"
        Arrange-Layout $name
        $skipped = -not $script:arrangeOk
        if (-not $skipped) {
            foreach ($color in $todo) {
                $tries = 0
                while (-not (Capture $name $color)) {   # 놓치거나 실패하면 블록을 다시 맞추고 다시 찍는다
                    $tries++
                    if ($tries -ge 10) {
                        Write-Log ([ordered]@{ event = "color_given_up"; layout = $name; color = $color; tries = $tries })
                        Say "$name $color : 10 번 실패해 이 색은 넘어간다"
                        break
                    }
                    Arrange-Layout $name
                    if (-not $script:arrangeOk) { $skipped = $true; break }
                }
                if ($skipped) { break }
            }
        }
        if ($skipped) {   # 11/17: 이 배치는 건너뛴다. 연달아 $MaxLayoutFailsInRow 개면 전체를 멈춘다
            $skippedLayouts += $name
            $failsInRow++
            if ($failsInRow -ge $MaxLayoutFailsInRow) {
                Write-Log ([ordered]@{ event = "stopped"; layout = $name; reason = "$failsInRow layouts in a row could not be arranged" })
                Say "배치를 연달아 $failsInRow 개 맞추지 못해 전체를 멈춘다 — 매트 위 블록을 확인할 것"
                break
            }
            continue
        }
        $failsInRow = 0
        Write-Log ([ordered]@{ event = "layout_done"; layout = $name;
                trials = @($Colors | ForEach-Object { $done["$name/$_"] }) })
        Say "$name : 끝 ($(@($Colors | ForEach-Object { $done["$name/$_"] }) -join ', '))"
    }
    if ($skippedLayouts) { Say "건너뛴 배치: $($skippedLayouts -join ', ') (같은 명령으로 다시 실행하면 다시 시도)" }
    Say "끝났다."
} finally {
    if ($bridgeWanted) {
        try { Start-Bridge; Say "브리지를 다시 켜 두었다." } catch { Say "브리지를 다시 켜지 못함: $_" }
    } else {
        Stop-Bridge
        Say "-LeaveBridgeOff: 브리지를 끈 채 둔다."
    }
}
