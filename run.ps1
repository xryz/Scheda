[CmdletBinding()]
param(
    [string]$EnvName = "cleartext-py312",
    [switch]$UseVenv,
    [string]$Exec,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Command
)

$ErrorActionPreference = "Stop"

function Get-CondaHookPath {
    $condaCommand = Get-Command conda -ErrorAction SilentlyContinue
    if (-not $condaCommand) {
        throw "conda was not found on PATH."
    }

    $condaRoot = (conda info --base | Select-Object -Last 1).Trim()
    if (-not $condaRoot) {
        throw "Unable to resolve the conda base directory."
    }

    $hookPath = Join-Path $condaRoot "shell\condabin\conda-hook.ps1"
    if (-not (Test-Path -LiteralPath $hookPath)) {
        throw "Unable to locate conda PowerShell hook at $hookPath."
    }

    return $hookPath
}

function Quote-PowerShellArgument {
    param([string]$Value)
    return "'" + ($Value -replace "'", "''") + "'"
}

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$hookPath = Get-CondaHookPath
$activateVenvPath = Join-Path $repoRoot ".venv\Scripts\Activate.ps1"

if ($UseVenv -and -not (Test-Path -LiteralPath $activateVenvPath)) {
    throw "Project virtual environment not found at $activateVenvPath. Run .\setup.ps1 first."
}

$activationParts = @(
    ". $(Quote-PowerShellArgument $hookPath)",
    "conda activate $(Quote-PowerShellArgument $EnvName)",
    "Set-Location $(Quote-PowerShellArgument $repoRoot)"
)

if ($UseVenv) {
    $activationParts += ". $(Quote-PowerShellArgument $activateVenvPath)"
}

if ($Exec) {
    $fullCommand = ($activationParts + $Exec) -join "; "
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -Command $fullCommand
    exit $LASTEXITCODE
}

if ($Command.Count -gt 0) {
    $quotedCommand = $Command | ForEach-Object { Quote-PowerShellArgument $_ }
    $commandText = "& " + ([string]::Join(" ", $quotedCommand))
    $fullCommand = ($activationParts + $commandText) -join "; "
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -Command $fullCommand
    exit $LASTEXITCODE
}

$fullCommand = ($activationParts + @("Write-Host 'Environment activated.'")) -join "; "
& powershell.exe -NoExit -ExecutionPolicy Bypass -Command $fullCommand
