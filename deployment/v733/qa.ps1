param([ValidateSet('Start','Status','Stop','Open')][string]$Action='Status')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot\..\..").Path
$workspace=Split-Path $root
$evidence=Join-Path $workspace 'kmg-v733-qa'
$sha=(Get-Content -LiteralPath "$evidence\release.sha" -Raw).Trim()
$python=Join-Path $workspace 'clubevent\venv\Scripts\python.exe'
$runtime = Join-Path $env:LOCALAPPDATA 'KMG\production-windows'
if ($sha -notmatch '^[0-9a-f]{40}$') { throw 'Invalid release.sha' }
$instance = (Resolve-Path ([IO.File]::ReadAllText((Join-Path (Join-Path $workspace "kmg-v732-qa") 'backup.txt')).Trim())).Path
if ($instance -notmatch '^D:\\KMG-Backups\\v732-\d{8}-\d{6}$' -or
    !((Get-Item -LiteralPath $instance).Attributes -band [IO.FileAttributes]::Encrypted)) { throw 'Invalid EFS instance' }
$env:KMG_V732_HOME = $instance
$env:KMG_V732_PROFILE = 'qa'
$env:DJANGO_SETTINGS_MODULE = 'config.settings_v733_mysql_qa'
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = "$root;$runtime\packages;$workspace\kmg-security-hardening\.local-pilot\security-qa\tools;$workspace\kmg-security-hardening\.local-pilot\security-qa\release-deps"
$url='http://127.0.0.1:19833'
Set-Location -LiteralPath $root
function Listener {Get-NetTCPConnection -State Listen -LocalPort 19833 -ErrorAction SilentlyContinue | Select-Object -First 1}
function Identity {
    $tcp=Listener
    if(!$tcp -or $tcp.LocalAddress -ne '127.0.0.1'){throw 'No QA loopback listener'}
    $v=Invoke-RestMethod "$url/__kmg_version__/" -TimeoutSec 5
    $proc=Get-CimInstance Win32_Process -Filter ("ProcessId="+$tcp.OwningProcess)
    if($v.commit -cne $sha -or $v.pid -ne $tcp.OwningProcess -or $v.profile -ne 'MYSQL QA' -or
       $proc.CommandLine -notlike "*deployment.v733.qa web --sha $sha*"){throw 'QA listener identity mismatch'}
    return $v
}
if($Action -eq 'Stop'){if(Listener){$v=Identity; Stop-Process -Id $v.pid}; return}
if ((git rev-parse HEAD) -cne $sha -or (git branch --show-current) -ne 'fix/kmg-v7.3.3-final-production' -or
    (git status --porcelain --untracked-files=all)) {throw 'Wrong revision or changed QA tree'}
. "$PSScriptRoot\..\v732\qa_databases.ps1"
if ($Action -eq 'Start'){Start-KmgDatabases}
& $python -B -m deployment.v733.qa database --sha $sha
if($LASTEXITCODE){throw 'Pinned QA preflight failed'}
if($Action -eq 'Start' -and !(Listener)){
    $stamp=Get-Date -Format yyyyMMdd-HHmmss-fff
    $child=Start-Process $python -WorkingDirectory $root -ArgumentList "-B -m deployment.v733.qa web --sha $sha" -WindowStyle Hidden -PassThru -RedirectStandardError "$evidence\qa-$stamp.err" -RedirectStandardOutput "$evidence\qa-$stamp.out"
    for($i=0;$i -lt 90;$i++){
        if($child.HasExited){throw 'QA process exited'}
        if(Listener){break}
        Start-Sleep -Milliseconds 500
    }
}
$v=Identity
if(!(Invoke-RestMethod "$url/health/" -TimeoutSec 5).ok){throw 'QA health failed'}
$v | ConvertTo-Json -Compress
if($Action -eq 'Open'){Start-Process $url}
