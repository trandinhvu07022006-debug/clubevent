<#
.SYNOPSIS
Công cụ vận hành V7.3.5 trên QA tổng hợp, chỉ lắng nghe loopback.
.DESCRIPTION
Chạy Check, Prepare, Start, Health, Status, Restart, Recover, Logs, BackupTest,
RollbackTest hoặc Stop. Dùng -DryRun để kiểm tra kế hoạch mà không thay đổi dịch vụ.
Ví dụ: .\deployment\v735\Kmg-QA.ps1 -Action Status -Sha <SHA đã xác minh>
#>
param(
    [Parameter(Mandatory)]
    [ValidateSet('Check','Prepare','Start','Stop','Restart','Recover','Health','Status','Logs','BackupTest','RollbackTest')]
    [string]$Action,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$Sha,
    [string]$BackupTime,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$workspace = Split-Path $root
$python = (Resolve-Path "$workspace\clubevent\venv\Scripts\python.exe").Path
$basePython = (& $python -B -c 'import sys; print(sys._base_executable)').Trim()
$instance = (Get-Content -LiteralPath "$workspace\kmg-v732-qa\backup.txt" -Raw).Trim()
$runtime = Join-Path $env:LOCALAPPDATA 'KMG\production-windows'
$log = Join-Path $instance 'v735-status.log'
$url = 'http://127.0.0.1:19835'

function Write-KmgStatus([string]$Message) {
    $event = "$(Get-Date -Format o) QA $Sha $Action $Message"
    Write-Output $event
    if (!$DryRun) {Add-Content -LiteralPath $log -Value $event -Encoding UTF8}
}

function Get-KmgWebProcess {
    $listeners = @(Get-NetTCPConnection -State Listen -LocalPort 19835 -ErrorAction SilentlyContinue)
    if (!$listeners.Count) {return}
    if ($listeners.Count -ne 1 -or $listeners[0].LocalAddress -ne '127.0.0.1') {throw 'Sai listener QA'}
    $idNumber = [int]$listeners[0].OwningProcess
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$idNumber"
    $owner = Invoke-CimMethod -InputObject $proc -MethodName GetOwnerSid
    $currentSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    if ($owner.ReturnValue -ne 0 -or $owner.Sid -ne $currentSid -or
        $proc.ExecutablePath -notin @($python,$basePython) -or
        !$proc.CommandLine.TrimEnd().EndsWith(" -B -m deployment.v735.qa serve --sha $Sha")) {
        throw 'Sai chủ sở hữu hoặc tiến trình'
    }
    $manifest = Invoke-RestMethod "$url/health/version/" -TimeoutSec 5
    if ($manifest.commit -cne $Sha -or $manifest.profile -cne 'MYSQL QA' -or
        $manifest.pid -ne $idNumber -or $manifest.port -ne 19835) {throw 'Sai danh tính bản chạy'}
    $verified = Get-Process -Id $idNumber
    if ([Math]::Abs(($verified.StartTime - $proc.CreationDate).TotalSeconds) -gt 1) {throw 'PID đã đổi'}
    return $verified
}

function Test-KmgReady {
    foreach ($probe in @('live','ready')) {
        if (!(Invoke-RestMethod "$url/health/$probe/" -TimeoutSec 5).ok) {throw 'Lỗi health'}
    }
}

function Start-KmgWeb {
    $before = Get-KmgWebProcess
    if (!$before) {
        $child = Start-Process -FilePath $python -WorkingDirectory $root -WindowStyle Hidden -PassThru -ArgumentList "-B -m deployment.v735.qa serve --sha $Sha"
        for ($i=0; $i -lt 60; $i++) {
            Start-Sleep -Milliseconds 500
            if ($child.HasExited) {throw 'QA thoát trong lúc mở'}
            if (Get-KmgWebProcess) {break}
        }
    }
    if (!(Get-KmgWebProcess)) {throw 'Chờ QA quá hạn'}
    Test-KmgReady
}

function Stop-KmgWeb {
    $web = Get-KmgWebProcess
    if ($web) {
        Stop-Process -InputObject $web -ErrorAction Stop
        if (!$web.WaitForExit(10000)) {throw 'QA chưa dừng'}
    }
}

Push-Location $root
$operation = $null
$held = $false
try {
    if ($instance -notmatch '^D:\\KMG-Backups\\v732-\d{8}-\d{6}$' -or
        !((Get-Item -LiteralPath $instance).Attributes -band [IO.FileAttributes]::Encrypted) -or
        (git rev-parse HEAD) -cne $Sha -or (git branch --show-current) -cne 'fix/kmg-v7.3.5-production-readiness') {
        throw 'Sai worktree hoặc hồ sơ QA'
    }
    if ($DryRun) {Write-KmgStatus 'DRY_RUN';exit 0}
    $operation = New-Object Threading.Mutex($false, 'Local\KmgV735QaOwner')
    $held = $operation.WaitOne(0)
    if (!$held) {throw 'QA đang được thao tác'}
    $env:PYTHONPATH = "$root;$runtime\packages;$workspace\kmg-security-hardening\.local-pilot\security-qa\tools;$workspace\kmg-security-hardening\.local-pilot\security-qa\release-deps"
    $env:KMG_V732_HOME = $instance
    $env:KMG_V732_PROFILE = 'qa'
    $env:DJANGO_SETTINGS_MODULE = 'config.settings_v733_mysql_qa'
    $env:PYTHONUTF8 = '1'
    if ($Action -eq 'Logs') {
        if (Test-Path $log) {Get-Content -LiteralPath $log -Tail 20}
    } elseif ($Action -eq 'Stop') {
        Stop-KmgWeb
    } elseif ($Action -eq 'Status') {
        $params = @('--sha',$Sha)
        if ($BackupTime) { $params += @('--backup-time',$BackupTime) }
        & $python -B -m deployment.v735.monitor @params
        if ($LASTEXITCODE) {throw 'Có cảnh báo QA'}
        if (!(Get-KmgWebProcess)) {throw 'QA đang tắt'}
        Write-Output 'Web, MySQL và Redis QA sẵn sàng. Cloudflare chưa được xác minh.'
    } elseif ($Action -eq 'BackupTest') {
        & $python -B -m unittest deployment.test_backup_restore deployment.test_scheduler -q
        if ($LASTEXITCODE) {throw 'Bài thử backup lỗi'}
    } elseif ($Action -eq 'RollbackTest') {
        & $python -B -m unittest deployment.v735.test_qa deployment.v733.test_release -q
        if ($LASTEXITCODE) {throw 'Kiểm tra điều kiện rollback lỗi'}
    } elseif ($Action -eq 'Prepare') {
        if (Get-KmgWebProcess) {throw 'Cần dừng QA trước khi chuẩn bị static'}
        & $python -B -m deployment.v735.qa prepare --sha $Sha
        if ($LASTEXITCODE) {throw 'Chưa tạo được manifest'}
    } else {
        & $python -B -m deployment.v735.qa verify --sha $Sha
        if ($LASTEXITCODE) {throw 'Kiểm tra manifest hoặc phụ thuộc thất bại'}
        switch ($Action) {
            'Start' {Start-KmgWeb}
            'Restart' {Stop-KmgWeb; Start-KmgWeb}
            'Recover' {Start-KmgWeb}
            'Health' {if (!(Get-KmgWebProcess)) {throw 'QA đang tắt'}; Test-KmgReady}
        }
    }
    Write-KmgStatus 'PASS'
} catch {
    Write-Output ('{0:o} QA FAIL {1} line {2}' -f (Get-Date), $_.Exception.GetType().Name, $_.InvocationInfo.ScriptLineNumber)
    Write-Error 'QA chưa đạt điều kiện. Kiểm tra profile, SHA, listener, tài khoản và tình trạng phụ thuộc.' -ErrorAction Continue
    exit 1
} finally {
    if ($held) {$operation.ReleaseMutex()}
    if ($operation) {$operation.Dispose()}
    Pop-Location
}
