param([Parameter(Mandatory)][ValidateSet('Start','Open','Status','Backup','Restart','Stop','Maintenance','Rollback')][string]$Action)
$ErrorActionPreference='Stop'
$runtime=Join-Path $env:LOCALAPPDATA 'KMG\production-windows'
$state=Join-Path $runtime 'approved-release'
$current=Join-Path $state 'current.json'
$mutex=[Threading.Mutex]::new($false,'Local\KMG-Production-Release-Control')
if (!$mutex.WaitOne(0)){throw 'A production release operation is already running'}
function Read-Selection($file) {
    $selection=Get-Content -LiteralPath $file -Raw -Encoding UTF8 | ConvertFrom-Json
    $dir=(Resolve-Path -LiteralPath $selection.checkout).Path
    $repo=git -C $dir remote get-url origin
    if (!$selection.branch -or (git -C $dir branch --show-current) -cne $selection.branch -or
        $selection.profile -ne 'PROD' -or $selection.sha -notmatch '^[0-9a-f]{40}$' -or
        $repo -notin @('https://github.com/trandinhvu07022006-debug/clubevent.git','https://github.com/trandinhvu07022006-debug/clubevent') -or
        (git -C $dir rev-parse HEAD) -cne $selection.sha -or (git -C $dir status --porcelain) -or
        !(Test-Path "$dir\deployment\v733\release.py") -or $selection.port -lt 1024 -or
        $selection.port -gt 65535 -or $selection.port -in @(19832,19833,19881)){throw 'Invalid release selection'}
    return $selection
}
function Listener {Get-NetTCPConnection -LocalPort $release.port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1}
function Identity {
    $tcp=Listener
    if (!$tcp -or $tcp.LocalAddress -ne '127.0.0.1'){throw 'Expected a loopback listener'}
    $process=Get-CimInstance Win32_Process -Filter ("ProcessId="+$tcp.OwningProcess)
    $v=Invoke-RestMethod "$origin/__kmg_version__/" -TimeoutSec 3
    if ($process.Name -ne 'python.exe' -or $process.CommandLine -notmatch 'deployment\.v733\.release web' -or
        $v.branch -cne $release.branch -or $v.port -ne $release.port -or $v.commit -cne $release.sha -or $v.environment -ne 'PROD' -or $v.pid -ne $tcp.OwningProcess){throw 'Listener identity mismatch'}
    return $v
}
function Health {
    $v=Identity
    if (!(Invoke-RestMethod "$origin/health/" -TimeoutSec 5).ok){throw 'Health check failed'}
    $v | Add-Member -NotePropertyName server -NotePropertyValue 'RUNNING'
    $v | Add-Member -NotePropertyName health -NotePropertyValue 'OK'
    $v | ConvertTo-Json -Compress
}
function Stop-Selected {
    if (Listener){
        $v=Identity
        Stop-Process -Id $v.pid -ErrorAction Stop
        Wait-Process -Id $v.pid -Timeout 15 -ErrorAction SilentlyContinue
        if (Listener){throw 'Port is still occupied'}
    }
}
function Start-Selected {
    if (Test-Path "$state\maintenance"){throw 'Maintenance active'}
    if (!(Listener)){
        & $python -B -m deployment.v733.release check
        if ($LASTEXITCODE){throw 'Production preflight failed'}
        $stamp=Get-Date -Format yyyyMMdd-HHmmss-fff
        $child=Start-Process -FilePath $python -WorkingDirectory $release.checkout -ArgumentList '-B -m deployment.v733.release web' -WindowStyle Hidden -PassThru -RedirectStandardError "$runtime\logs\web-$stamp.err" -RedirectStandardOutput "$runtime\logs\web-$stamp.out"
        for ($i=0;$i -lt 90;$i++){
            if ($child.HasExited){throw 'Production process exited'}
            if (Listener){break}
            Start-Sleep -Milliseconds 500
        }
    }
    Health
}
try {
    $release=Read-Selection $current
    $origin="http://127.0.0.1:$($release.port)"
    Set-Location -LiteralPath $release.checkout
    $python=Join-Path (Split-Path $release.checkout) 'clubevent\venv\Scripts\python.exe'
    $env:PYTHONPATH="$($release.checkout);$runtime\packages;$runtime\coach-runtime;$runtime"
    $env:PYTHONUTF8='1'
    switch($Action){
        'Start' {Start-Selected}
        'Open' {Health; Start-Process $release.url}
        'Status' {& $python -B -m deployment.v733.release check; if($LASTEXITCODE){throw 'Preflight failed'}; Health}
        'Backup' {& $python -B -m deployment.v733.release backup; if($LASTEXITCODE){throw 'Backup failed'}}
        'Restart' {Stop-Selected; Start-Selected}
        'Stop' {Stop-Selected}
        'Maintenance' {
            $flag=Join-Path $state 'maintenance'
            if(Test-Path $flag){Move-Item -LiteralPath $flag -Destination ($flag+'.ended.'+[guid]::NewGuid())}
            else{New-Item -ItemType File -Path $flag | Out-Null}
        }
        'Rollback' {
            if(!(Test-Path "$state\maintenance")){throw 'Enable maintenance and preserve post-cutover data first'}
            $next=Read-Selection "$state\rollback-approved.json"
            if($next.port -ne $release.port -or $next.mysql_uuid -ne $release.mysql_uuid -or $next.sha -eq $release.sha){throw 'Rollback target mismatch'}
            Stop-Selected
            $temp=Join-Path $state ([guid]::NewGuid().ToString()+'.json')
            Copy-Item -LiteralPath "$state\rollback-approved.json" -Destination $temp
            [IO.File]::Replace($temp,$current,("$current."+[guid]::NewGuid().ToString()+'.bak'))
            Write-Output 'Rollback selection restored. Verify while maintenance is active.'
        }
    }
} finally {$mutex.ReleaseMutex(); $mutex.Dispose()}
