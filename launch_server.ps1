<#
.SYNOPSIS
Zero-setup launcher for SMMH Desktop Pilot (Computer Use) MCP Server.
Ensures an isolated Python runtime exists inside .runtime/ and launches server.py
without requiring the user to pre-install Python.
All bootstrap output goes to stderr / bootstrap.log so MCP stdio JSON-RPC stays clean.
#>

$ErrorActionPreference = "Stop"
$PluginRoot = $PSScriptRoot
$RuntimeDir = Join-Path $PluginRoot ".runtime"
$VenvPython = Join-Path $RuntimeDir "Scripts\python.exe"
$EmbedDir = Join-Path $RuntimeDir "python"
$EmbedPython = Join-Path $EmbedDir "python.exe"
$ServerPy = Join-Path $PluginRoot "server.py"
$ReqFile = Join-Path $PluginRoot "requirements.txt"
$LogFile = Join-Path $RuntimeDir "bootstrap.log"

$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"

function Write-BootstrapLog([string]$Message) {
    if (-not (Test-Path $RuntimeDir)) {
        New-Item -ItemType Directory -Path $RuntimeDir -Force | Out-Null
    }
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $Message"
    Add-Content -Path $LogFile -Value $line -Encoding UTF8
    [Console]::Error.WriteLine($line)
}

function Get-ExistingRuntimePython {
    if (Test-Path $VenvPython) { return $VenvPython }
    if (Test-Path $EmbedPython) { return $EmbedPython }
    return $null
}

function Install-Dependencies([string]$PyExe) {
    if (Test-Path $ReqFile) {
        Write-BootstrapLog "Installing Python dependencies from requirements.txt..."
        & $PyExe -m pip install --no-warn-script-location --disable-pip-version-check -q -r $ReqFile 1>> $LogFile 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw "pip install failed with exit code $LASTEXITCODE. See $LogFile"
        }
    }
}

function Bootstrap-PythonRuntime {
    if (-not (Test-Path $RuntimeDir)) {
        New-Item -ItemType Directory -Path $RuntimeDir -Force | Out-Null
    }

    # 1. Try system python / py launcher first to create a clean isolated venv
    $sysPy = $null
    foreach ($cmd in @("python", "py")) {
        $found = Get-Command $cmd -ErrorAction SilentlyContinue
        if ($found) {
            try {
                $ver = & $cmd -c "import sys; print(sys.version_info >= (3, 10))" 2>$null
                if ($ver -eq "True") {
                    $sysPy = $cmd
                    break
                }
            } catch {}
        }
    }

    if ($sysPy) {
        Write-BootstrapLog "Creating isolated .runtime venv using system $sysPy..."
        & $sysPy -m venv $RuntimeDir 1>> $LogFile 2>&1
        if (Test-Path $VenvPython) {
            Install-Dependencies $VenvPython
            return $VenvPython
        }
    }

    # 2. Fallback: download official Windows Python Embeddable Package (no system install needed)
    Write-BootstrapLog "System Python 3.10+ not found. Bootstrapping embedded Python 3.11.9..."
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $PyZip = Join-Path $RuntimeDir "python-embed.zip"
    $PyUrl = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip"

    Invoke-WebRequest -Uri $PyUrl -OutFile $PyZip -UseBasicParsing
    if (Test-Path $EmbedDir) { Remove-Item -Recurse -Force $EmbedDir }
    Expand-Archive -Path $PyZip -DestinationPath $EmbedDir -Force
    Remove-Item -Force $PyZip -ErrorAction SilentlyContinue

    # Enable site-packages in python311._pth
    $PthFile = Join-Path $EmbedDir "python311._pth"
    if (Test-Path $PthFile) {
        $pth = Get-Content $PthFile -Raw
        $pth = $pth -replace '#import site', 'import site'
        Set-Content -Path $PthFile -Value $pth -Encoding ASCII
    }

    # Install pip into embedded Python
    $GetPip = Join-Path $RuntimeDir "get-pip.py"
    Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile $GetPip -UseBasicParsing
    & $EmbedPython $GetPip --no-warn-script-location -q 1>> $LogFile 2>&1
    Remove-Item -Force $GetPip -ErrorAction SilentlyContinue

    Install-Dependencies $EmbedPython
    return $EmbedPython
}

$PythonExe = Get-ExistingRuntimePython
if (-not $PythonExe) {
    $PythonExe = Bootstrap-PythonRuntime
}

if (-not (Test-Path $PythonExe)) {
    throw "Failed to initialize Python runtime for SMMH Desktop Pilot."
}

& $PythonExe -u $ServerPy
exit $LASTEXITCODE
