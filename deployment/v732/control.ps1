param([Parameter(Mandatory)][ValidateSet('Start','Open','Status','Database','Stop')][string]$Action)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location -LiteralPath $root
$workspace = Split-Path $root -Parent
$local = Join-Path $workspace 'kmg-v732-qa'
$python = Join-Path $workspace 'clubevent\venv\Scripts\python.exe'
$runtime = Join-Path $env:LOCALAPPDATA 'KMG\production-windows'
$sha = [IO.File]::ReadAllText((Join-Path $local 'release.sha')).Trim()
if ($sha -notmatch '^[0-9a-f]{40}$') { throw 'Invalid release.sha' }
$instance = (Resolve-Path ([IO.File]::ReadAllText((Join-Path $local 'backup.txt')).Trim())).Path
if ($instance -notmatch '^D:\\KMG-Backups\\v732-\d{8}-\d{6}$' -or
    !((Get-Item -LiteralPath $instance).Attributes -band [IO.FileAttributes]::Encrypted)) { throw 'Invalid EFS instance' }
$env:KMG_V732_HOME = $instance
$env:KMG_V732_PROFILE = 'qa'
$env:DJANGO_SETTINGS_MODULE = 'config.settings_v732_mysql_staging'
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = "$root;$runtime\packages;$workspace\kmg-security-hardening\.local-pilot\security-qa\tools;$workspace\kmg-security-hardening\.local-pilot\security-qa\release-deps"
$url = 'http://127.0.0.1:19832'
function Get-KmgListener([int]$Port) {
    Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -First 1
}
function Get-KmgIdentity {
    $listener = Get-KmgListener 19832
    if (!$listener) { throw 'No QA listener on 19832' }
    $process = Get-CimInstance Win32_Process -Filter ("ProcessId=" + $listener.OwningProcess)
    if ($listener.LocalAddress -ne '127.0.0.1' -or $process.Name -ne 'python.exe' -or
        !$process.CommandLine.Contains('deployment.v732.staging_mysql web --sha ' + $sha)) {
        throw ("Port 19832 belongs to another process, PID " + $listener.OwningProcess)
    }
    $version = Invoke-RestMethod "$url/__kmg_version__/" -TimeoutSec 3
    if ($version.commit -cne $sha -or $version.pid -ne $listener.OwningProcess -or $version.profile -ne 'MYSQL QA') {
        throw 'Running revision or profile differs'
    }
    return $version
}
function Start-KmgDatabases {
    if (!(Get-KmgListener 18932)) {
        $exe = Join-Path $env:ProgramFiles 'MySQL\MySQL Server 8.4\bin\mysqld.exe'
        $flags = "--no-defaults --datadir=$instance\instance --log-error=$instance\mysql.log --bind-address=127.0.0.1 --port=18932 --mysqlx=0 --skip-log-bin --event-scheduler=OFF --local-infile=0 --secure-file-priv=NULL --innodb-buffer-pool-size=64M"
        Start-Process $exe -WorkingDirectory $instance -ArgumentList $flags -WindowStyle Hidden
    }
    if (!(Get-KmgListener 19932)) {
        Start-Process "$runtime\redis\redis-server.exe" -WorkingDirectory $instance -ArgumentList 'redis.conf' -WindowStyle Hidden
    }
    for ($i=0; $i -lt 30; $i++) {
        if ((Get-KmgListener 18932) -and (Get-KmgListener 19932)) { return }
        Start-Sleep -Milliseconds 500
    }
    throw 'QA MySQL or Redis did not start'
}
function Test-KmgDatabase {
    & $python -B -m deployment.v732.staging_mysql database --sha $sha
    if ($LASTEXITCODE) { throw 'QA database check failed' }
}
if ($Action -eq 'Stop') {
    if (Get-KmgListener 19832) { $identity = Get-KmgIdentity; Stop-Process -Id $identity.pid -ErrorAction Stop }
    return
}
if ((git rev-parse HEAD) -cne $sha -or (git branch --show-current) -ne 'fix/kmg-v7.3.2-mysql-production-integration' -or
    (git status --porcelain --untracked-files=all)) { throw 'Revision mismatch or changed checkout' }
if ($Action -eq 'Start') {
    Start-KmgDatabases
    Test-KmgDatabase
    if (!(Get-KmgListener 19832)) {
        $log = Join-Path $local ('web-' + (Get-Date -Format yyyyMMdd-HHmmss-fff))
        $child = Start-Process $python -WorkingDirectory $root -ArgumentList "-B -m deployment.v732.staging_mysql web --sha $sha" -PassThru -WindowStyle Hidden -RedirectStandardError "$log.err" -RedirectStandardOutput "$log.out"
        for ($i=0; $i -lt 120; $i++) {
            if ($child.HasExited) { throw "QA exited. See $log.err" }
            if (Get-KmgListener 19832) { break }
            Start-Sleep -Milliseconds 500
        }
    }
}
if ($Action -eq 'Database') { Test-KmgDatabase; return }
$identity = Get-KmgIdentity
if (!(Invoke-RestMethod "$url/health/" -TimeoutSec 5).ok) { throw 'Health check failed' }
$localFile = Join-Path $root 'static\js\kmg-chat.js'
if ((Get-FileHash -LiteralPath $localFile -Algorithm SHA256).Hash -ne $identity.chat_sha256) { throw 'Wrong static build' }
Write-Output ($identity | ConvertTo-Json -Compress)
Write-Output "DATABASE CONNECTED / HEALTH OK / $url"
if ($Action -eq 'Open') { Start-Process $url }
