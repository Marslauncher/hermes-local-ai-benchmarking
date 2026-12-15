$ErrorActionPreference = 'Stop'
$root = Join-Path $env:LOCALAPPDATA 'HermesBench\cuda-dec14'
$runtime = Join-Path $root 'runtime-b13265-cuda124'
$weights = Join-Path $root 'weights'
$receipts = Join-Path $root 'stage.log'
New-Item -ItemType Directory -Force -Path $root,$runtime,$weights | Out-Null
$lock = [System.IO.File]::Open((Join-Path $root 'stage.lock'),'OpenOrCreate','ReadWrite','None')

function Record([string] $message) {
    $line = [DateTimeOffset]::UtcNow.ToString('o') + ' ' + $message
    Add-Content -LiteralPath $receipts -Value $line
    Write-Output $line
}

function Get-BenchmarkSha256([string] $file) {
    $result = & py.exe -3.14 (Join-Path $root 'fetch-ranges.py') --sha256 $file
    if ($LASTEXITCODE -ne 0) { throw ('Cannot hash ' + (Split-Path -Leaf $file)) }
    return $result.Trim()
}

function Get-CheckedFile([string] $uri, [string] $file, [int64] $size, [string] $digest) {
    if (Test-Path -LiteralPath $file) {
        if ((Get-Item -LiteralPath $file).Length -eq $size -and (Get-BenchmarkSha256 $file) -eq $digest) {
            Record ('verified existing ' + (Split-Path -Leaf $file))
            return
        }
        throw ('Existing file failed verification ' + (Split-Path -Leaf $file))
    }
    $partial = $file + '.part'
    if ((Test-Path -LiteralPath $partial) -and (Get-Item -LiteralPath $partial).Length -gt $size) { throw 'Partial file larger than the pinned artifact' }
    if ($size -gt 2GB -and $env:HERMES_BENCH_MODEL_SHARE -and $uri.StartsWith('https://huggingface.co/')) {
        $cached = Join-Path $env:HERMES_BENCH_MODEL_SHARE (Split-Path -Leaf $file)
        if ((Test-Path -LiteralPath $cached) -and (Get-Item -LiteralPath $cached).Length -eq $size -and
            (!(Test-Path -LiteralPath $partial) -or (Get-Item -LiteralPath $partial).Length -lt $size)) {
            Record ('copying public checkpoint from existing share ' + (Split-Path -Leaf $file))
            Copy-Item -LiteralPath $cached -Destination $partial -Force
        }
    }
    $verifiedByRange = $false
    if (!(Test-Path -LiteralPath $partial) -or (Get-Item -LiteralPath $partial).Length -lt $size) {
        Record ('fetching ' + (Split-Path -Leaf $file))
        if ($size -gt 2GB -and $uri.StartsWith('https://huggingface.co/')) {
            & py.exe -3.14 -u (Join-Path $root 'fetch-ranges.py') $uri $partial $size $digest
            $verifiedByRange = $LASTEXITCODE -eq 0
        } else {
            & curl.exe --fail --silent --show-error --location --retry 2 --retry-delay 4 --connect-timeout 20 --max-time 3600 --continue-at '-' --output $partial $uri
        }
        if ($LASTEXITCODE -ne 0) { throw ('curl exit ' + $LASTEXITCODE + ' for ' + (Split-Path -Leaf $file)) }
    }
    if ((Get-Item -LiteralPath $partial).Length -ne $size) { throw ('Unexpected size ' + (Split-Path -Leaf $file)) }
    if (!$verifiedByRange -and (Get-BenchmarkSha256 $partial) -ne $digest) { throw ('Digest mismatch ' + (Split-Path -Leaf $file)) }
    Move-Item -LiteralPath $partial -Destination $file
    Record ('verified ' + (Split-Path -Leaf $file))
}

try {
    if ((Get-Item -LiteralPath $root).PSDrive.Free -lt 80GB -and !(Test-Path (Join-Path $root 'weights.ready'))) { throw 'Less than 80 GiB available for verified staging' }
    $release = 'https://github.com/ggml-org/llama.cpp/releases/download/b13265/'
    $cuda = 'cudart-llama-bin-win-cuda-12.4-x64.zip'
    $server = 'llama-b13265-bin-win-cuda-12.4-x64.zip'
    Get-CheckedFile ($release + $server) (Join-Path $root $server) 367554487 '3b80a7342e1ae96529f29718ed45241bbdbc38eea8022e85397a319f193aa813'
    Get-CheckedFile ($release + $cuda) (Join-Path $root $cuda) 391443627 '8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6'
    if (!(Test-Path (Join-Path $root 'runtime.ready'))) {
        & py.exe -3.14 -m zipfile -e (Join-Path $root $server) $runtime
        if ($LASTEXITCODE -ne 0) { throw 'Cannot extract portable server archive' }
        & py.exe -3.14 -m zipfile -e (Join-Path $root $cuda) $runtime
        if ($LASTEXITCODE -ne 0) { throw 'Cannot extract CUDA library archive' }
        $binary = Get-ChildItem -LiteralPath $runtime -Recurse -Filter 'llama-server.exe' | Select-Object -First 1
        if (!$binary) { throw 'Release archive lacks llama-server.exe' }
        Set-Content -LiteralPath (Join-Path $root 'runtime.ready') -Value $binary.FullName -Encoding Ascii
        Record 'verified portable llama.cpp build and CUDA 12.4 libraries unpacked'
    }
    $qwen = 'https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/resolve/3491e7cd686ae33d406931faf76db98fc6cb9c06/'
    $shard1 = 'Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf'
    $shard2 = 'Qwen4-35B-A3B-Q4_K_M-00002-of-00003.gguf'
    $shard3 = 'Qwen4-35B-A3B-Q4_K_M-00003-of-00003.gguf'
    Get-CheckedFile ($qwen + $shard1) (Join-Path $weights $shard1) 10948032 '3541f3a49fa532033534566924d059f408365636fb0bb7e43743e3a1868e972c'
    Get-CheckedFile ($qwen + $shard2) (Join-Path $weights $shard2) 27989660224 '5adee87dac6970b651dae0221d822f8ffbe99f3dbd49b9f654c750ae091a0634'
    Get-CheckedFile ($qwen + $shard3) (Join-Path $weights $shard3) 4897230240 '70d8ede707bb6c36bdd91c3d728b76378e61a991177cdcc7b65bee70dde5f5e7'
    Set-Content -LiteralPath (Join-Path $root 'qwen.ready') -Value $shard1 -Encoding Ascii
    $self = 'SelfForge-35B-gen3.2-Q4_K_M.gguf'
    $selfRepo = 'https://huggingface.co/joshuaswarren/SelfForge-35B/resolve/7bad7ad6fdcc9b4e78c652d69016644efc3ee17d/'
    Get-CheckedFile ($selfRepo + $self) (Join-Path $weights $self) 36078191840 'cf5c27a9c58bbeb81757fb7b149936f2bd8103412392b88953aca8391a171f7e'
    Set-Content -LiteralPath (Join-Path $root 'selfforge.ready') -Value $self -Encoding Ascii
    Set-Content -LiteralPath (Join-Path $root 'weights.ready') -Value 'verified' -Encoding Ascii
    Record 'both Q4_K_M checkpoints verified'
} catch {
    Record ('stage stopped: ' + $_.Exception.Message)
    throw
} finally {
    $lock.Dispose()
}
