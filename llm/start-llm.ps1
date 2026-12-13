# Starts the local LLM (Qwen3.5-9B Q4_K_M + vision) with llama.cpp on the GPU.
# OpenAI-compatible API at http://127.0.0.1:8080/v1  (health: /health)
# First-time setup: run .\llm\setup-llm.ps1 to download llama.cpp + the model.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
& "$here\bin\llama-server.exe" `
    -m "$here\models\Qwen3.5-9B-Q4_K_M.gguf" `
    --mmproj "$here\models\mmproj-F16.gguf" `
    --alias qwen3.5-9b `
    -ngl 99 -c 8192 -fa on -np 1 `
    --reasoning off `
    --host 127.0.0.1 --port 8080
