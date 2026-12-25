# Sets up PotPlayer Helper in this folder. Safe to run again, for example after moving the folder.
param([switch]$SkipModels)
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$total = 5

function Step($n, $text) {
    $done = [int](($n - 1) / $total * 20)
    Write-Host ("`n[{0}{1}] {2,3}% ({3}/{4}) {5}" -f ('#' * $done), ('-' * (20 - $done)), [int](($n - 1) / $total * 100), $n, $total, $text) -ForegroundColor Cyan
}
function Stop-Install($text) { Write-Host "`n$text" -ForegroundColor Red; exit 1 }
function Test-Tool($name) { [bool](Get-Command $name -ErrorAction SilentlyContinue) }

Step 1 'Checking your PC'
$missing = @()
if (-not (Test-Tool 'ffmpeg') -or -not (Test-Tool 'ffprobe')) { $missing += '  ffmpeg:  winget install Gyan.FFmpeg' }
if (-not (Test-Tool 'ollama')) { $missing += '  Ollama:  winget install Ollama.Ollama' }
if (-not (Test-Tool 'uv')) { $missing += '  uv:      winget install astral-sh.uv' }
if ($missing) { Stop-Install ("Install these first, then open this installer again:`n" + ($missing -join "`n")) }
if (-not (Test-Tool 'nvidia-smi')) { Stop-Install 'No NVIDIA graphics card was found. This program needs one.' }
Write-Host 'Everything needed is here.'

Step 2 'Installing Python inside this folder'
uv python install 3.12 --install-dir python --no-bin
if ($LASTEXITCODE) { Stop-Install 'Python could not be installed. Check your internet connection.' }
$python = Get-ChildItem python -Directory |
    Where-Object { -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -and (Test-Path -LiteralPath "$($_.FullName)\python.exe") } |
    Select-Object -First 1
if (-not $python) { Stop-Install 'Python was installed but could not be found.' }
uv venv --clear --python "$($python.FullName)\python.exe" .venv
if ($LASTEXITCODE) { Stop-Install 'The Python environment could not be created. Is PotPlayer Helper still open?' }

Step 3 'Installing Whisper (about 1.3 GB)'
uv pip install --link-mode copy --python .venv\Scripts\python.exe -r requirements.txt
if ($LASTEXITCODE) { Stop-Install 'Whisper could not be installed. Check your internet connection and free disk space.' }

if ($SkipModels) { Write-Host "`nSkipped the AI models."; exit 0 }

Step 4 'Downloading the speech model (about 3 GB)'
.venv\Scripts\python.exe -c "from faster_whisper import download_model; download_model('large-v3')"
if ($LASTEXITCODE) { Stop-Install 'The speech model could not be downloaded. Run this again to continue.' }

Step 5 'Downloading the topic model (about 8 GB)'
ollama pull gemma4:12b
if ($LASTEXITCODE) { Stop-Install 'The topic model could not be downloaded. Open the Ollama app and run this again.' }

Write-Host "`n[####################] 100% Done. Double-click 'PotPlayer Helper.bat' to start." -ForegroundColor Green
