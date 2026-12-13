# One-time download of llama.cpp (Windows, CUDA 13.5 build for RTX 40/50 series) and Qwen3.5-9B Q4_K_M (~6.6 GB).
# For older GPUs/drivers swap "cuda-13.5" for "cuda-12.4" below.
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$bin = "$here\bin"; $models = "$here\models"
New-Item -ItemType Directory -Force $bin, $models | Out-Null

$build = "b13171"
$base = "https://github.com/ggml-org/llama.cpp/releases/download/$build"
foreach ($zip in @("llama-$build-bin-win-cuda-13.5-x64.zip", "cudart-llama-bin-win-cuda-13.5-x64.zip")) {
    Write-Host "Downloading $zip"
    curl.exe -L --ssl-no-revoke -o "$bin\$zip" "$base/$zip"
    Expand-Archive -Force "$bin\$zip" $bin
    Remove-Item "$bin\$zip"
}

$hf = "https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main"
foreach ($f in @("mmproj-F16.gguf", "Qwen3.5-9B-Q4_K_M.gguf")) {
    Write-Host "Downloading $f"
    curl.exe -L --ssl-no-revoke -o "$models\$f" "$hf/$f"
}
Write-Host "Done. Start the model with .\llm\start-llm.ps1"
