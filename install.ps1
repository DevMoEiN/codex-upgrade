# Installs the guide and skills for Codex. Everything replaced is backed up first.
param([string]$UserHome = $env:USERPROFILE)
$ErrorActionPreference = 'Stop'
$codex = Join-Path $UserHome '.codex'
$skills = Join-Path $UserHome '.agents\skills'
$backup = Join-Path $codex ('backup-codex-upgrade-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$utf8 = New-Object System.Text.UTF8Encoding($false)
New-Item -ItemType Directory -Force -Path $codex, $skills, $backup | Out-Null

$guide = Join-Path $codex 'AGENTS.md'
$begin = '<!-- codex-upgrade begin -->'
$end = '<!-- codex-upgrade end -->'
$own = ''
if (Test-Path -LiteralPath $guide) {
    # Your own rules stay: only the part between the two marks is replaced.
    Copy-Item -LiteralPath $guide -Destination $backup
    $own = [IO.File]::ReadAllText($guide)
    $own = [regex]::Replace($own, '(?s)' + [regex]::Escape($begin) + '.*?' + [regex]::Escape($end), '').Trim()
}
$new = $begin + "`n" + [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'AGENTS.md')).Trim() + "`n" + $end + "`n"
if ($own) { $new += "`n" + $own + "`n" }
[IO.File]::WriteAllText($guide, $new, $utf8)

foreach ($src in Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'skills') -Directory) {
    $dst = Join-Path $skills $src.Name
    if (Test-Path -LiteralPath $dst) {
        New-Item -ItemType Directory -Force -Path (Join-Path $backup 'skills') | Out-Null
        Copy-Item -LiteralPath $dst -Destination (Join-Path $backup 'skills') -Recurse
    }
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    Get-ChildItem -LiteralPath $src.FullName | Copy-Item -Destination $dst -Recurse -Force
}

# Codex's sandbox may not open the folder ffmpeg is installed in, so give it a copy inside .codex.
$media = Join-Path $codex 'media-tools'
New-Item -ItemType Directory -Force -Path $media | Out-Null
foreach ($name in 'ffmpeg', 'ffprobe') {
    $target = Join-Path $media "$name.exe"
    if (Test-Path -LiteralPath $target) { continue }
    $cmd = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $cmd) { Write-Warning "$name was not found. Video and remix need it: winget install Gyan.FFmpeg, then run this installer again."; continue }
    $link = @((Get-Item -LiteralPath $cmd.Source).Target)[0]
    Copy-Item -LiteralPath $(if ($link) { $link } else { $cmd.Source }) -Destination $target
}

# Top-level settings must stand before the first [table] in config.toml.
$config = Join-Path $codex 'config.toml'
$text = ''
if (Test-Path -LiteralPath $config) {
    Copy-Item -LiteralPath $config -Destination $backup
    $text = [IO.File]::ReadAllText($config)
}
$table = [regex]::Match($text, '(?m)^[ \t]*\[')
if ($table.Success) { $top = $text.Substring(0, $table.Index); $rest = $text.Substring($table.Index) } else { $top = $text; $rest = '' }

function Add-Setting([string]$block, [string]$key, [string]$value) {
    $pattern = '(?m)^[ \t]*' + $key + '[ \t]*=[ \t]*([^\r\n]*)'
    $found = [regex]::Match($block, $pattern)
    if (-not $found.Success) { return "$key = $value`r`n" + $block }
    Write-Host "Kept your existing setting: $($found.Value.Trim())"
    return $block
}
$top = Add-Setting $top 'project_doc_fallback_filenames' '["CLAUDE.md"]'
$top = Add-Setting $top 'project_doc_max_bytes' '98304'
[IO.File]::WriteAllText($config, $top + $rest, $utf8)

Write-Host "Installed. Backup: $backup"
Write-Host 'Restart Codex and start a new chat.'
