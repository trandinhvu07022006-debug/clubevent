function Get-KmgListener([int]$Port) {
    Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -First 1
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
