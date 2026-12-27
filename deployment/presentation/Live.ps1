param([ValidateSet('open','check','restart','stop','bootstrap','stop-bootstrap')][string]$Action='check')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path "$PSScriptRoot\..\..").Path
$ws=Split-Path $repo
$env:PYTHONPATH="$repo;$env:LOCALAPPDATA\KMG\production-windows\packages;$ws\kmg-security-hardening\.local-pilot\security-qa\tools;$ws\kmg-security-hardening\.local-pilot\security-qa\release-deps"
$env:PYTHONDONTWRITEBYTECODE='1'
$lock=[Threading.Mutex]::new($false,'Local\KmgLive736')
if(!$lock.WaitOne(0)){throw 'Demo operation in progress'}
Push-Location $repo
try {& "$ws\clubevent\venv\Scripts\python.exe" -B -m deployment.presentation.live $Action;exit $LASTEXITCODE}
finally {Pop-Location;$lock.ReleaseMutex();$lock.Dispose()}
