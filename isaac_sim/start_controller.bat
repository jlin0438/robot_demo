@echo off
setlocal
set "controllerPython=%~dp0..\.venv\Scripts\python.exe"
if not exist "%controllerPython%" (
    echo Missing virtual environment interpreter at "%controllerPython%".
    pause
    exit /b 1
)

set "PATH=%ProgramFiles%\Tailscale;%PATH%"
if not defined GO2_SIM_IP (
    for /f "delims=" %%I in ('tailscale.exe ip -4 DESKTOP-BFV55RM') do set "GO2_SIM_IP=%%I"
)
if not defined GO2_SIM_IP (
    echo Cannot resolve DESKTOP-BFV55RM. Connect to Tailscale or set GO2_SIM_IP to the desktop's Tailscale IPv4 address.
    pause
    exit /b 1
)

"%controllerPython%" "%~dp0controller\run_sim.py" --host "%GO2_SIM_IP%"
if errorlevel 1 (
    pause
    exit /b 1
)
