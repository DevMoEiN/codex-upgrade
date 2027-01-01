# run.ps1 SCRIPT [arguments]  Runs one of these scripts, or your own arrangement, with the audio toolkit.
$env:PATH = (Join-Path $env:USERPROFILE '.codex\media-tools') + ';' + $env:PATH      # ffmpeg that Codex's sandbox may run
$kit = if ($env:REMIX_TOOLKIT) { $env:REMIX_TOOLKIT } else { Join-Path $env:USERPROFILE '.codex\remix-toolkit' }
$py = @('venv\Scripts\python.exe', 'py\python.exe') | ForEach-Object { Join-Path $kit $_ } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $py) { Write-Error "Audio toolkit not found in $kit. Run setup.ps1 first."; exit 1 }
$env:REMIX_TOOLKIT = $kit; $env:TORCH_HOME = Join-Path $kit 'torch'; $env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONPATH = $PSScriptRoot + $(if (Test-Path -LiteralPath (Join-Path $kit 'sp')) { ';' + (Join-Path $kit 'sp') })
$script = $args[0]; if (-not (Test-Path -LiteralPath $script)) { $script = Join-Path $PSScriptRoot $script }
$rest = @($args | Select-Object -Skip 1)
& $py -B $script @rest
exit $LASTEXITCODE
