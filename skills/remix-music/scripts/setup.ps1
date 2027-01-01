# Builds the audio toolkit (about 1.5 GB) in .codex\remix-toolkit. Needs uv and ffmpeg. Run once.
param([string]$Kit = (Join-Path $env:USERPROFILE '.codex\remix-toolkit'), [switch]$Lyrics)
$ErrorActionPreference = 'Stop'
foreach ($t in 'uv', 'ffmpeg') { if (-not (Get-Command $t -ErrorAction SilentlyContinue)) { throw "$t is not installed." } }
New-Item -ItemType Directory -Force -Path $Kit | Out-Null
$py = Join-Path $Kit 'venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) {
    uv venv --python 3.12 (Join-Path $Kit 'venv'); if ($LASTEXITCODE) { throw 'uv venv failed' }
}
uv pip install --python $py --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchaudio==2.6.0; if ($LASTEXITCODE) { throw 'torch install failed' }
uv pip install --python $py demucs==4.0.1 soundfile scipy numpy; if ($LASTEXITCODE) { throw 'demucs install failed' }
$env:TORCH_HOME = Join-Path $Kit 'torch'
& $py -c "from demucs.pretrained import get_model; get_model('htdemucs')"; if ($LASTEXITCODE) { throw 'model download failed' }
if ($Lyrics) { curl.exe -L --fail -C - -o (Join-Path $Kit 'whisper.bin') 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin'; if ($LASTEXITCODE) { throw 'lyrics model download failed' } }
Write-Host 'Toolkit ready.'
