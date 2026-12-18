param([Parameter(Mandatory=$true)][string]$StageRoot)
$ErrorActionPreference='Stop'
New-Item -ItemType Directory -Force $StageRoot | Out-Null
$hf='https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/resolve/916bf4e6737f6e99751310a7d4c569f21da516aa/'
$release='https://github.com/ggml-org/llama.cpp/releases/download/b13468/'
$weights=@(
    @{Name='Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf'; Bytes=15686273440; SHA='ded20b3bb3e98b9872a53e6e4c59b4b2e4c77d793c9559ac5c534d415addeb91'},
    @{Name='dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf'; Bytes=1883980192; SHA='f60ab6dee1087d830cea161e8b9aa0190fe4e1dd857a78caa892aa2664f461d2'}
)
$runtime=@(
    @{Name='llama-b13468-bin-win-cuda-12.4-x64.zip'; Bytes=395365030; SHA='69409c9bc524b81140e5ea00151855740554eb2f8a993b93cd18a0e5a3e105a9'},
    @{Name='cudart-llama-bin-win-cuda-12.4-x64.zip'; Bytes=391443627; SHA='8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6'}
)
function Get-PinnedFile($Base,$Descriptor) {
    $path=Join-Path $StageRoot $Descriptor.Name
    if (!(Test-Path $path) -or (Get-Item $path).Length -ne $Descriptor.Bytes) {
        & curl.exe -L --fail --retry 5 --retry-delay 5 --connect-timeout 20 -C - --silent --show-error -o $path ($Base+$Descriptor.Name)
        if ($LASTEXITCODE -ne 0) {throw "Download failed: $($Descriptor.Name)"}
    }
    if ((Get-Item $path).Length -ne $Descriptor.Bytes) {throw "Size mismatch: $($Descriptor.Name)"}
    $actual=(Get-FileHash $path -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $Descriptor.SHA) {throw "SHA256 mismatch: $($Descriptor.Name)"}
    Write-Host "Verified $($Descriptor.Name) ($($Descriptor.Bytes) bytes) $actual"
    return $path
}
foreach($weight in $weights) { $null=Get-PinnedFile $hf $weight }
$bin=Join-Path $StageRoot 'runtime-b13468'
New-Item -ItemType Directory -Force $bin | Out-Null
foreach($archive in $runtime) {
    $path=Get-PinnedFile $release $archive
    Expand-Archive -LiteralPath $path -DestinationPath $bin -Force
}
$exe=@(Get-ChildItem $bin -Recurse -Filter llama-server.exe)
if ($exe.Count -ne 1) {throw 'Expected exactly one llama-server.exe'}
if ((Get-FileHash $exe[0].FullName -Algorithm SHA256).Hash.ToLower() -ne '995f66222bbfe5118c35ebc4e4850e8569ac630770dfc80bc86acd95b14c7aa3') {throw 'Runtime executable hash mismatch'}
& $exe[0].FullName --version
