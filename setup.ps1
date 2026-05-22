[CmdletBinding()]
param(
    [string]$EnvName = "cleartext-py312",
    [string]$PythonVersion = "3.12",
    [switch]$Recreate,
    [switch]$SkipVenv,
    [switch]$NoVerify
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "==> $Message"
}

function Get-RequiredCommand {
    param([string]$Name)

    $command = Get-Command $Name -ErrorAction SilentlyContinue
    if (-not $command) {
        throw "$Name was not found on PATH."
    }

    return $command
}

function Set-GitLineEndingDefaults {
    param([string]$RepoPath)

    $gitCommand = Get-Command git -ErrorAction SilentlyContinue
    if (-not $gitCommand) {
        Write-Step "Skipping Git line-ending setup (git not found on PATH)"
        return
    }

    Write-Step "Configuring repository Git line-ending defaults (CRLF)"
    & $gitCommand.Source -C $RepoPath config core.autocrlf true | Out-Null
    & $gitCommand.Source -C $RepoPath config core.eol crlf | Out-Null
    & $gitCommand.Source -C $RepoPath config core.safecrlf warn | Out-Null
}

function Test-CondaEnvExists {
    param([string]$Name)

    $envList = conda env list
    return [bool]($envList | Select-String -Pattern "^\s*$([regex]::Escape($Name))\s+")
}

function Get-CondaPythonPath {
    param([string]$Name)

    $pythonPath = conda run --no-capture-output -n $Name python -c "import sys; print(sys.executable)"
    $resolved = ($pythonPath | Select-Object -Last 1).Trim()
    if (-not $resolved) {
        throw "Unable to resolve python.exe for conda environment '$Name'."
    }

    return $resolved
}

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $repoRoot
Set-GitLineEndingDefaults -RepoPath $repoRoot

Write-Step "Checking required tools"
$uvCommand = Get-RequiredCommand -Name "uv"
Get-RequiredCommand -Name "conda" | Out-Null

$uvCacheDir = Join-Path $repoRoot ".uv\cache"
if (-not (Test-Path -LiteralPath $uvCacheDir)) {
    New-Item -ItemType Directory -Path $uvCacheDir -Force | Out-Null
}
$env:UV_CACHE_DIR = $uvCacheDir

$venvPath = Join-Path $repoRoot ".venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"

if ($Recreate -and (Test-CondaEnvExists -Name $EnvName)) {
    Write-Step "Removing existing conda environment $EnvName"
    conda env remove --name $EnvName --yes | Out-Host
}

if (-not (Test-CondaEnvExists -Name $EnvName)) {
    Write-Step "Creating conda environment $EnvName with Python $PythonVersion"
    conda create --name $EnvName "python=$PythonVersion" --yes | Out-Host
}
else {
    Write-Step "Using existing conda environment $EnvName"
}

$condaPython = Get-CondaPythonPath -Name $EnvName

if ($Recreate -and (Test-Path -LiteralPath $venvPath)) {
    Write-Step "Removing existing project virtual environment"
    Remove-Item -LiteralPath $venvPath -Recurse -Force
}

if (-not $SkipVenv) {
    if (-not (Test-Path -LiteralPath $venvPython)) {
        Write-Step "Creating project virtual environment with uv"
        & $uvCommand.Source venv $venvPath --python $condaPython | Out-Host
    }
    else {
        Write-Step "Using existing project virtual environment"
    }

    Write-Step "Installing project and dev dependencies into .venv"
    & $uvCommand.Source pip install --python $venvPython -e ".[dev]" | Out-Host
    $activePython = $venvPython
}
else {
    Write-Step "Installing project and dev dependencies into conda environment"
    & $uvCommand.Source pip install --python $condaPython -e ".[dev]" | Out-Host
    $activePython = $condaPython
}

if (-not $NoVerify) {
    Write-Step "Running verification"
    $env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
    & $activePython -m pytest -q | Out-Host
    & $activePython -m ruff check . | Out-Host
}

Write-Step "Environment ready"
if ($SkipVenv) {
    Write-Host "Run: .\run.ps1 -EnvName $EnvName"
}
else {
    Write-Host "Run: .\run.ps1 -EnvName $EnvName -UseVenv"
}
