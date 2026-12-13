# Starts the local LLM (Qwen3.5-9B Q4_K_M + vision) with llama.cpp on the GPU.
# OpenAI-compatible API at http://127.0.0.1:8080/v1  (health: /health)
# First-time setup: run .\llm\setup-llm.ps1 to download llama.cpp + the model.
#
#   .\llm\start-llm.ps1            default: everything on the GPU (~7.2 GB VRAM, ~2 GB RAM)
#   .\llm\start-llm.ps1 -LowVram   vision encoder in system RAM instead (~5.7 GB VRAM, ~3 GB RAM);
#                                  use it when a game/other GPU app needs VRAM. Images get ~5x slower.
#
# Memory notes (measured on an RTX 5050 Laptop 8 GB + 24 GB RAM, 13 Dec 2026):
#   --load-mode none  don't memory-map the model file. With mmap, Windows kept a 4-5 GB copy of the
#                     weights in RAM even though they run on the GPU. Same speed, ~4.3 GB less RAM.
#   --cache-ram 512   cap llama.cpp's prompt cache in RAM (default 8 GB). Every offer is different, so a
#                     big cache buys nothing; the shared system prompt is reused from the GPU slot anyway.
#   -c 8192 -np 1     one request at a time with room for a ~20,000-character offer plus the answer.
#   KV cache stays f16: q8_0 saved only ~100 MB here (Qwen3.5 has few attention layers), not worth the risk.
param([switch]$LowVram)

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$llamaArgs = @(
    "-m", "$here\models\Qwen3.5-9B-Q4_K_M.gguf",
    "--mmproj", "$here\models\mmproj-F16.gguf",
    "--alias", "qwen3.5-9b",
    "-ngl", "99", "-c", "8192", "-fa", "on", "-np", "1",
    "--load-mode", "none", "--cache-ram", "512",
    "--reasoning", "off",
    "--host", "127.0.0.1", "--port", "8080"
)
if ($LowVram) {
    $llamaArgs += "--no-mmproj-offload"
    Write-Host "Low-VRAM mode: vision encoder runs on the CPU (image checks are slower)."
}
& "$here\bin\llama-server.exe" @llamaArgs
