param([ValidateSet('setup','start','open','backup','reset','stop','accounts')][string]$Action='open')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path "$PSScriptRoot\..\..").Path
$workspace=Split-Path $repo
$python=Join-Path $workspace 'clubevent\venv\Scripts\python.exe'
$demoHome="$env:LOCALAPPDATA\KMG\presentation-v7351"
$env:PYTHONPATH="$repo;$env:LOCALAPPDATA\KMG\production-windows\packages;$workspace\kmg-security-hardening\.local-pilot\security-qa\tools;$workspace\kmg-security-hardening\.local-pilot\security-qa\release-deps"
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$mutex=[Threading.Mutex]::new($false,'Local\KmgPresentation7351')
if (!$mutex.WaitOne(0)){throw 'Presentation command already running.'}
Push-Location $repo
try {
 if($Action -eq 'accounts'){
    Start-Process notepad.exe -ArgumentList ('"'+$demoHome+'\accounts.json"')
 } elseif($Action -eq 'stop'){
    $basePython=(& $python -c 'import sys;print(sys._base_executable)').Trim()
    foreach($port in 18451,19851){
        $listener=Get-NetTCPConnection -LocalPort $port -State Listen -EA SilentlyContinue
        if(!$listener){continue}
        $p=Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
        $owner=(Invoke-CimMethod -InputObject $p -MethodName GetOwnerSid).Sid
        if($owner -ne [Security.Principal.WindowsIdentity]::GetCurrent().User.Value -or $listener.LocalAddress -ne '127.0.0.1'){throw 'Sai owner/listener'}
        if($port -eq 19851 -and ($p.ExecutablePath -notin @($python,$basePython) -or !$p.CommandLine.TrimEnd().EndsWith(' -B -m deployment.presentation.present web'))){throw 'Sai origin'}
        if($port -eq 18451 -and ($p.ExecutablePath -ne (Get-Command node.exe).Source -or !$p.CommandLine.Contains("$repo\deployment\presentation\tls.cjs"))){throw 'Sai TLS proxy'}
        Stop-Process -Id $p.ProcessId
    }
 } else {
    & $python -B -m deployment.presentation.present $Action
    if($LASTEXITCODE){exit $LASTEXITCODE}
 }
} finally {Pop-Location;$mutex.ReleaseMutex();$mutex.Dispose()}
