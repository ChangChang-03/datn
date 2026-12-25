# start-dev.ps1 - Khoi dong MySQL (local) + Backend (FastAPI) + Frontend (Vite)
# Chay: powershell -ExecutionPolicy Bypass -File .\start-dev.ps1
#
# MySQL o day la instance rieng chay duoi quyen user hien tai (KHONG phai
# service Windows MySQL84), du lieu luu trong backend\data\mysql-data.
# Neu chua co du lieu, xem huong dan khoi tao o phan cuoi file README hoac
# hoi lai Claude Code.

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

$mysqlBaseDir = "C:\Program Files\MySQL\MySQL Server 8.4"
$mysqld       = Join-Path $mysqlBaseDir "bin\mysqld.exe"
$mysqlDataDir = Join-Path $root "backend\data\mysql-data"
$backendDir   = Join-Path $root "backend"
$frontendDir  = Join-Path $root "frontend"
$userPrograms = Join-Path $env:LOCALAPPDATA "Programs"

function Test-PortOpen($port) {
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $client.Connect("127.0.0.1", $port)
        $client.Close()
        return $true
    } catch {
        return $false
    }
}

# Tim Node.js ban ZIP neu thu muc cai dat chua nam trong PATH.
if (-not (Get-Command npm.cmd -CommandType Application -ErrorAction SilentlyContinue)) {
    $nodeInstall = Get-ChildItem -LiteralPath $userPrograms -Directory -Filter 'node-v*-win-x64' -ErrorAction SilentlyContinue |
        Where-Object {
            $_.Name -match '^node-v\d+\.\d+\.\d+-win-x64$' -and
            (Test-Path -LiteralPath (Join-Path $_.FullName 'node.exe') -PathType Leaf) -and
            (Test-Path -LiteralPath (Join-Path $_.FullName 'npm.cmd') -PathType Leaf)
        } |
        Sort-Object { [version](($_.Name -split '-')[1].Substring(1)) } -Descending |
        Select-Object -First 1

    if (-not $nodeInstall) {
        throw "[Frontend] Khong tim thay npm.cmd trong PATH hoac Node.js tai $userPrograms."
    }

    $env:Path = "$($nodeInstall.FullName);$env:Path"
}

# --- 1. MySQL ---------------------------------------------------------
if (Test-PortOpen 3306) {
    Write-Host "[MySQL] Da co gi do dang chay tren port 3306, bo qua buoc khoi dong." -ForegroundColor Yellow
} else {
    if (-not (Test-Path -LiteralPath $mysqlDataDir -PathType Container)) {
        throw "[MySQL] Khong tim thay thu muc du lieu $mysqlDataDir. Xem README.md de cau hinh MySQL."
    }

    if (-not (Test-Path -LiteralPath $mysqld -PathType Leaf)) {
        $install = Get-ChildItem -LiteralPath $userPrograms -Directory -Filter 'mysql-8.4.*-winx64' -ErrorAction SilentlyContinue |
            Where-Object {
                $_.Name -match '^mysql-8\.4\.\d+-winx64$' -and
                (Test-Path -LiteralPath (Join-Path $_.FullName 'bin\mysqld.exe') -PathType Leaf)
            } |
            Sort-Object { [version](($_.Name -split '-')[1]) } -Descending |
            Select-Object -First 1

        if (-not $install) {
            throw "[MySQL] Khong tim thay mysqld.exe cua MySQL 8.4 tai $mysqlBaseDir hoac $userPrograms. Xem README.md de cau hinh MySQL."
        }

        $mysqlBaseDir = $install.FullName
        $mysqld = Join-Path $mysqlBaseDir "bin\mysqld.exe"
    }

    Write-Host "[MySQL] Dang khoi dong (port 3306) tu $mysqld" -ForegroundColor Cyan
    Start-Process powershell -WindowStyle Normal -ArgumentList @(
        "-NoExit", "-Command",
        "& '$mysqld' --datadir='$mysqlDataDir' --basedir='$mysqlBaseDir' --port=3306 --console"
    )

    $tries = 0
    while (-not (Test-PortOpen 3306) -and $tries -lt 30) {
        Start-Sleep -Seconds 1
        $tries++
    }
    if (Test-PortOpen 3306) {
        Write-Host "[MySQL] San sang." -ForegroundColor Green
    } else {
        throw "[MySQL] Van chua san sang sau 30s. Kiem tra cua so MySQL vua mo."
    }
}

# --- 2. Backend (FastAPI) ---------------------------------------------
Write-Host "[Backend] Dang khoi dong (http://127.0.0.1:8080)..." -ForegroundColor Cyan
Start-Process powershell -WindowStyle Normal -WorkingDirectory $backendDir -ArgumentList @(
    "-NoExit", "-Command",
    ".\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8080 --reload"
)

# --- 3. Frontend (Vite) -------------------------------------------------
Write-Host "[Frontend] Dang khoi dong (http://localhost:5173)..." -ForegroundColor Cyan
Start-Process powershell -WindowStyle Normal -WorkingDirectory $frontendDir -ArgumentList @(
    "-NoExit", "-Command",
    "npm.cmd run dev"
)

Write-Host ""
Write-Host "Da mo 3 cua so PowerShell:" -ForegroundColor Green
Write-Host "  - MySQL    : 127.0.0.1:3306"
Write-Host "  - Backend  : http://127.0.0.1:8080  (Swagger: /docs)"
Write-Host "  - Frontend : http://localhost:5173"
Write-Host ""
Write-Host "Dong cua so tuong ung (hoac Ctrl+C ben trong) de tat tung dich vu." -ForegroundColor DarkGray
