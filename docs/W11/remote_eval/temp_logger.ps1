# 관리자 권한으로 돈다 (예약 작업 MirobotTemp). 5초마다 CPU 열 영역 온도와 GPU 온도를 한 줄씩 적는다.
# thermal_guard.sh 가 이 파일의 마지막 줄을 읽어 CPU 온도도 같이 본다.
$out = "C:\ProgramData\mirobot_temp.txt"
while ($true) {
    $cpu = @(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction SilentlyContinue |
             ForEach-Object { [math]::Round($_.CurrentTemperature / 10 - 273.15, 1) })
    $gpu = (& nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits 2>$null | Select-Object -First 1)
    $max = if ($cpu.Count) { ($cpu | Measure-Object -Maximum).Maximum } else { "" }
    "{0} cpu_max={1} cpu_zones={2} gpu={3}" -f (Get-Date -Format "HH:mm:ss"), $max, ($cpu -join ","), $gpu |
        Out-File -FilePath $out -Encoding ascii
    Start-Sleep 5
}
