param([Parameter(Mandatory)][ValidateSet('Start','Boot','Stop','Restart','Status','Backup','Open','Maintenance','Rollback')][string]$Action)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot\..\..").Path
$local=Join-Path $env:LOCALAPPDATA 'KMG\phase01-staging'
$runtime=Join-Path $env:LOCALAPPDATA 'KMG\production-windows'
$python='D:\clubevent\clubevent\venv\Scripts\python.exe'
$workerConfig=Join-Path $root 'deployment\cloudflare\worker\wrangler.jsonc'
$settings=Get-Content -LiteralPath $workerConfig -Raw |ConvertFrom-Json
if($settings.name -ne 'kmg-v73-staging' -or $settings.vars.PUBLIC_HOST -notmatch '^kmg-v73-staging\.[a-z0-9-]+\.workers\.dev$'){throw 'Sai cấu hình staging'}
$url='https://'+$settings.vars.PUBLIC_HOST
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
    throw "Cong $Port dang do tien trinh khac su dung."
}
function Stop-Owned([int]$Port) {
    $p=Owned $Port
    if ($p){Stop-Process -Id $p.ProcessId -ErrorAction Stop; Wait-Process -Id $p.ProcessId -Timeout 10 -ErrorAction SilentlyContinue}
}
function Probe($Uri) {
    try { return (Invoke-WebRequest $Uri -UseBasicParsing -TimeoutSec 8).StatusCode }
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
    for($attempt=0;$attempt -lt 12;$attempt++){
        if ((Probe "$url/health/") -eq 200 -and (Owned 19873) -and (Owned 19874)){Write-Host "Staging online $url";return}
        Start-Sleep -Seconds 2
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
        'Start' {Remove-Item -LiteralPath $paused,$maintenance -ErrorAction SilentlyContinue; Start-Staging}
        'Boot' {if (!(Test-Path $paused) -and !(Test-Path $maintenance)){Start-Staging}}
        'Stop' {Set-Content $paused 'stopped';Stop-Owned 19874;Stop-Owned 19873;Write-Host 'Đã tắt staging'}
        'Restart' {if(Test-Path $maintenance){throw 'Hãy tắt bảo trì trước'};Set-Content $paused 'stopped';Stop-Owned 19874;Stop-Owned 19873;Remove-Item $paused;Start-Staging}
        'Maintenance' {if(Test-Path $maintenance){Remove-Item $maintenance;if(!(Test-Path $paused)){Start-Staging}}else{Set-Content $maintenance 'maintenance';Stop-Owned 19874;Write-Host 'Đã bật bảo trì staging'}}
        'Open' {Start-Process $url}
        'Backup' {Backup-Live}
        'Status' {
            $edge=Probe "$url/health/"
            $status=if(Test-Path $maintenance){'Maintenance'}elseif(Test-Path $paused){'Offline'}elseif($edge -eq 200 -and (Owned 19873) -and (Owned 19874)){'Online'}else{'Degraded'}
            $backup=Get-ChildItem D:\KMG-Backups -Directory |Where-Object {Test-Path (Join-Path $_.FullName 'restore-result.json')}|Sort-Object Name -Descending|Select-Object -First 1
            [pscustomobject]@{Staging=$status;URL=$url;WorkerHTTP=$edge;TunnelReady=(Probe 'http://127.0.0.1:19874/ready');Git=(git -C $root rev-parse --short HEAD);WebLocalHTTP=(Probe 'http://127.0.0.1:8080/health/');MySQL=(Get-Service MySQL84).Status;RedisPort=[bool](Listener 16379);SchedulerTask=[bool](Get-ScheduledTask -TaskName 'KMG-Production-scheduler' -ErrorAction SilentlyContinue);Backup=$backup.Name;Boot=(Get-CimInstance Win32_OperatingSystem).LastBootUpTime;FreeRAM_KiB=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory;CPU_pct=(Get-CimInstance Win32_Processor).LoadPercentage;DiskD_free_GiB=[math]::Round((Get-PSDrive D).Free/1GB,1)}|Format-List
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
