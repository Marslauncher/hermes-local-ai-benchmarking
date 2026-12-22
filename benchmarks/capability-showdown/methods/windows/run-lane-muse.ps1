param(
    [Parameter(Mandatory=$true)][ValidateSet('A','B')][string]$HostAlias,
    [Parameter(Mandatory=$true)][string]$Models,
    [string]$RunId='muse-glimmer-primary',
    [ValidateSet(300,600,900,7200)][int]$Deadline=7200,
    [string]$Cases='',
    [ValidateSet(20,40,60,64)][int]$MaxTurns=64,
    [string]$ContinueFrom=''
)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$recordPath=Join-Path $root "lifecycle-$RunId.private.json"
$record=[ordered]@{
    started_utc=[DateTimeOffset]::UtcNow.ToString('o')
    pre_gpu=@(nvidia-smi --query-gpu=memory.free,utilization.gpu --format=csv,noheader,nounits)
    pre_ram_mib=[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)
    pre_vm_workers=@(Get-Process vmwp -ErrorAction SilentlyContinue).Count
}
$before=@()
$paused=$false
function Save-Record {$record|ConvertTo-Json -Depth 8 -Compress|Set-Content -Encoding UTF8 $recordPath}
try {
    if($HostAlias -eq 'A'){
        $before=@(docker ps -q --no-trunc)
        if($LASTEXITCODE -ne 0){throw 'Unable to record original Docker workload'}
        $record.original_ids=$before
        $record.pre_container_count=$before.Count
        Save-Record
        if($before.Count -gt 0){
            $paused=$true
            docker desktop stop
            if($LASTEXITCODE -ne 0){throw 'Graceful Docker pause failed'}
        }
    }
    $ready=$false
    for($i=0;$i -lt 45;$i++){
        $fields=(@(nvidia-smi --query-gpu=memory.free,utilization.gpu --format=csv,noheader,nounits)[0] -split ',')
        $ram=[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)
        if([int]$fields[0] -ge 22500 -and [int]$fields[1] -le 12 -and $ram -ge 32768){$ready=$true;break}
        Start-Sleep 2
    }
    if(!$ready){throw 'Benchmark admission blocked by GPU or host RAM headroom'}
    $record.admission_gpu=$fields
    $record.admission_ram_mib=$ram
    Save-Record
    $modelList=$Models -split ','
    $caseArgs=@()
    if($Cases){$caseArgs=@('--cases')+($Cases -split ',')}
    if($ContinueFrom){$caseArgs+=@('--continue-from',$ContinueFrom)}
    py -3.14 -u (Join-Path $root 'run-muse-hermes.py') --host $HostAlias --models @modelList --run-id $RunId --deadline $Deadline --max-turns $MaxTurns @caseArgs
    $record.exit=$LASTEXITCODE
} finally {
    if($paused){
        docker desktop start
        $record.restart_exit=$LASTEXITCODE
        $actual=@()
        for($i=0;$i -lt 80;$i++){
            $actual=@(docker ps -q --no-trunc 2>$null)
            $status=@(docker ps --format '{{.Status}}' 2>$null)
            if($actual.Count -ge $before.Count -and @($status|Where-Object{$_ -match 'health: starting'}).Count -eq 0){break}
            Start-Sleep 3
        }
        $record.running_after=$actual.Count
        $record.same_original_ids=!(Compare-Object $before $actual)
        $record.healthy=@($status|Where-Object{$_ -match '\(healthy\)'}).Count
        $record.starting=@($status|Where-Object{$_ -match 'health: starting'}).Count
        $record.unhealthy=@($status|Where-Object{$_ -match '\(unhealthy\)'}).Count
    }
    $record.finished_utc=[DateTimeOffset]::UtcNow.ToString('o')
    $record.post_gpu=@(nvidia-smi --query-gpu=memory.free,utilization.gpu --format=csv,noheader,nounits)
    $record.post_vm_workers=@(Get-Process vmwp -ErrorAction SilentlyContinue).Count
    Save-Record
    Write-Output 'LIFECYCLE_DONE'
}
