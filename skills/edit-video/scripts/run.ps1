# run.ps1 SCRIPT.py [arguments]  Runs Python with numpy and these scripts importable.
$env:PATH = (Join-Path $env:USERPROFILE '.codex\media-tools') + ';' + $env:PATH      # ffmpeg that Codex's sandbox may run
$kit = Join-Path $env:USERPROFILE '.codex\remix-toolkit'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONPATH = $PSScriptRoot
$script = $args[0]; if (-not (Test-Path -LiteralPath $script)) { $script = Join-Path $PSScriptRoot $script }
$rest = @($args | Select-Object -Skip 1)
$venv = Join-Path $kit 'venv\Scripts\python.exe'; $py = Join-Path $kit 'py\python.exe'
if (Test-Path -LiteralPath $venv) { & $venv -B $script @rest }
elseif (Test-Path -LiteralPath $py) { $env:PYTHONPATH += ';' + (Join-Path $kit 'sp'); & $py -B $script @rest }
else { uv run --no-cache --no-project --with numpy python -B $script @rest }
exit $LASTEXITCODE
