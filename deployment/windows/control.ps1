param([Parameter(Mandatory)][ValidateSet('Start','Boot','Stop','Restart','Status','Backup','Open','Maintenance','Rollback')][string]$Action)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot\..\..").Path
$local=Join-Path $env:LOCALAPPDATA 'KMG\phase01-staging'
$python='D:\clubevent\clubevent\venv\Scripts\python.exe'
$workerConfig=Join-Path $root 'deployment\cloudflare\worker\wrangler.jsonc'
# Stopping the connector and backing up the runtime must also work without the Worker config.
if ($Action -notin 'Stop','Backup') {
    $settings = Get-Content -LiteralPath $workerConfig -Raw | ConvertFrom-Json
    if ($settings.name -ne 'kmg-v73-staging' -or $settings.vars.PUBLIC_HOST -notmatch '^kmg-v73-staging\.[a-z0-9-]+\.workers\.dev$') {
        throw 'Sai cấu hình staging'
    }
    $url = 'https://' + $settings.vars.PUBLIC_HOST
}
$fixture=Join-Path $root 'deployment\cloudflare\worker\tests\fixture.mjs'
$connector=Join-Path $env:LOCALAPPDATA 'KMG\cloudflared-2026.12.2.exe'
$paused=Join-Path $local 'stopped'
$maintenance=Join-Path $local 'maintenance'
if (!(Test-Path $local -PathType Container)){throw 'Chưa cấu hình staging cho tài khoản Windows này.'}
function Listener([int]$Port) {
    Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -First 1
}
function Owned([int]$Port) {
    $listener=Listener $Port
    if (!$listener){return}
    $p=Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
    if ($Port -eq 19873 -and $p.Name -eq 'node.exe' -and $p.CommandLine.Contains($fixture)){return $p}
    if ($Port -eq 19874 -and $p.ExecutablePath -eq $connector -and $p.CommandLine.Contains('127.0.0.1:19874')){return $p}
    throw "Cổng $Port đang do tiến trình khác sử dụng."
}
function Stop-Owned([int]$Port) {
    $p=Owned $Port
    if ($p){Stop-Process -Id $p.ProcessId -ErrorAction Stop; Wait-Process -Id $p.ProcessId -Timeout 10 -ErrorAction SilentlyContinue}
}
function Probe($Uri, [switch]$CheckFixture) {
    try {
        $response = Invoke-WebRequest $Uri -UseBasicParsing -TimeoutSec 8 -MaximumRedirection 0
        if ($CheckFixture -and ($response.Headers['X-KMG-Fixture'] -ne 'phase01' -or
            ($response.Content | ConvertFrom-Json).ok -ne $true)) {
            return 0
        }
        return $response.StatusCode
    }
    catch { if ($_.Exception.Response){return [int]$_.Exception.Response.StatusCode};return 0 }
}
function Start-Staging {
    if (!(Owned 19873)){Start-Process (Get-Command node.exe).Source -ArgumentList ('"'+$fixture+'"') -WorkingDirectory $root -WindowStyle Hidden}
    if (!(Owned 19874)){
        $credential=Import-Clixml (Join-Path $local 'connector.xml')
        $start=New-Object Diagnostics.ProcessStartInfo
        $start.FileName=$connector
        $start.Arguments='tunnel --no-autoupdate --metrics 127.0.0.1:19874 run'
        $start.WorkingDirectory=$local
        $start.UseShellExecute=$false
        $start.CreateNoWindow=$true
        $start.EnvironmentVariables['TUNNEL_TOKEN']=$credential.GetNetworkCredential().Password
        [Diagnostics.Process]::Start($start).Dispose()
    }
    foreach ($delay in 1,2,4,8,10) {
        if ((Owned 19873) -and (Owned 19874) -and (Probe "$url/health/" -CheckFixture) -eq 200) {
            Write-Host "Staging online $url"
            return
        }
        Start-Sleep -Seconds $delay
    }
    throw 'Staging chưa sẵn sàng.'
}
function Backup-Live {
    $dir=Join-Path 'D:\KMG-Backups' ('phase01-'+(Get-Date -Format yyyyMMdd-HHmmss))
    New-Item -ItemType Directory $dir |Out-Null
    $user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
    & icacls $dir /inheritance:r /grant:r ("${user}:(OI)(CI)F") '*S-1-5-18:(OI)(CI)F' |Out-Null
    if ($LASTEXITCODE){throw 'ACL failed'}
    & cipher.exe /e $dir |Out-Null
    if ($LASTEXITCODE){throw 'EFS failed'}
    & $python -B "$PSScriptRoot\backup_windows.py" capture $dir
    if ($LASTEXITCODE){throw 'Backup failed'}
    & $python -B "$PSScriptRoot\backup_windows.py" rehearse $dir
    if ($LASTEXITCODE){throw 'Restore verification failed'}
    Write-Host "Bản sao lưu đã đối soát: $dir"
}
$lock=[IO.File]::Open((Join-Path $local 'operations.lock'),'OpenOrCreate','ReadWrite','None')
try {
    switch($Action){
        'Start' {
            Start-Staging
            foreach ($flag in $paused,$maintenance) {
                if (Test-Path $flag) { Remove-Item -LiteralPath $flag }
            }
        }
        'Boot' {if (!(Test-Path $paused) -and !(Test-Path $maintenance)){Start-Staging}}
        'Stop' {Set-Content $paused 'stopped';Stop-Owned 19874;Stop-Owned 19873;Write-Host 'Đã tắt staging'}
        'Restart' {
            if (Test-Path $maintenance) { throw 'Hãy tắt bảo trì trước.' }
            Set-Content $paused 'stopped'
            Stop-Owned 19874
            Stop-Owned 19873
            Start-Staging
            Remove-Item -LiteralPath $paused
        }
        'Maintenance' {
            if (Test-Path $paused) { throw 'Staging đang tắt. Dùng nút 01 để mở.' }
            if (Test-Path $maintenance) {
                Start-Staging
                Remove-Item -LiteralPath $maintenance
            } else {
                Set-Content $maintenance 'maintenance'
                Stop-Owned 19874
                Write-Host 'Đã bật bảo trì staging'
            }
        }
        'Open' {Start-Process $url}
        'Backup' {Backup-Live}
        'Status' {
            $edge = Probe "$url/health/" -CheckFixture
            $ready = Probe 'http://127.0.0.1:19874/ready'
            $node = Owned 19873
            $tunnel = Owned 19874
            $status = if ((Test-Path $paused) -and !$tunnel -and !$node) {
                'Offline'
            } elseif ((Test-Path $maintenance) -and !$tunnel) {
                'Maintenance'
            } elseif ($edge -eq 200 -and $ready -eq 200 -and $node -and $tunnel) {
                'Online'
            } else { 'Degraded' }
            $backup = Get-ChildItem D:\KMG-Backups -Directory -Filter 'phase01-*' -ErrorAction SilentlyContinue |
                Where-Object { Test-Path (Join-Path $_.FullName 'restore-result.json') } |
                Sort-Object Name -Descending | Select-Object -First 1
            $system = Get-CimInstance Win32_OperatingSystem
            $free = [math]::Round((Get-PSDrive D).Free/1GB,1)
            $web = Probe 'http://127.0.0.1:8080/health/'
            $mysql = Get-Service MySQL84 -ErrorAction SilentlyContinue
            $redis = [bool](Listener 16379)
            $scheduler = Get-ScheduledTask -TaskName 'KMG-Production-scheduler' -ErrorAction SilentlyContinue
            [pscustomobject]@{
                'Staging' = $status
                'URL thử nghiệm' = $url
                'Worker HTTP' = $edge
                'Tunnel readiness HTTP' = $ready
                'Commit công cụ' = (git -C $root rev-parse --short HEAD)
                'Waitress nội bộ HTTP' = $web
                'MySQL' = $mysql.Status
                'Redis cổng 16379' = $redis
                'Tác vụ scheduler' = if ($scheduler) { $scheduler.State } else { 'Chưa đăng ký' }
                'Sao lưu đã phục hồi' = $backup.Name
                'Windows đã chạy' = ((Get-Date) - $system.LastBootUpTime).ToString('d\.hh\:mm\:ss')
                'RAM trống GiB' = [math]::Round($system.FreePhysicalMemory / 1MB, 2)
                'CPU %' = (Get-CimInstance Win32_Processor).LoadPercentage
                'Ổ D trống GiB' = $free
            } | Format-List
            if ($mysql.Status -ne 'Running' -or !$redis -or $web -ne 200) { Write-Warning 'Kiểm tra dịch vụ nội bộ.' }
            if ($free -lt 10) { Write-Warning 'Ổ D còn dưới 10 GiB.' }
            if ($status -eq 'Degraded') { Write-Warning 'Kiểm tra mạng, fixture và Tunnel staging.' }
            if (!$backup -or $backup.LastWriteTime -lt (Get-Date).AddDays(-1)) { Write-Warning 'Chưa có bản sao lưu đã xác minh trong 24 giờ qua.' }
        }
        'Rollback' {
            $env:npm_config_prefix=Join-Path $env:LOCALAPPDATA 'KMG\cloudflare-staging-tools'
            $wrangler=Join-Path $env:npm_config_prefix 'node_modules\.bin\wrangler.cmd'
            $config=Join-Path $root 'deployment\cloudflare\worker\wrangler.jsonc'
            & $wrangler deployments list --name kmg-v73-staging --config $config
            if ($LASTEXITCODE){throw 'Loi doc lich su Worker'}
            $version=Read-Host 'Nhập UUID bản staging đã nghiệm thu, Enter để hủy'
            if (!$version){return}
            if($version -notmatch '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$'){throw 'UUID khong hop le'}
            if((Read-Host "Gõ ROLLBACK để khôi phục Worker staging $version") -eq 'ROLLBACK'){& $wrangler rollback $version --name kmg-v73-staging --config $config --message 'Owner-confirmed staging rollback'; if($LASTEXITCODE){throw 'Rollback failed'}}
        }
    }
} finally {$lock.Dispose()}
