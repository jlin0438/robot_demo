@echo off
setlocal
set "PATH=%ProgramFiles%\Tailscale;%PATH%"
set "GO2_SIM_BIND="
for /f "delims=" %%I in ('tailscale.exe ip -4') do set "GO2_SIM_BIND=%%I"
if not defined GO2_SIM_BIND (
    echo Connect this PC to Tailscale and try again.
    pause
    exit /b 1
)
if not defined GO2_CONTROLLER_IP (
    for /f "delims=" %%I in ('tailscale.exe ip -4 CoyZenbook') do set "GO2_CONTROLLER_IP=%%I"
)
if not defined GO2_CONTROLLER_IP (
    echo Cannot resolve CoyZenbook. Set GO2_CONTROLLER_IP to the laptop's Tailscale IPv4 address.
    pause
    exit /b 1
)

echo [Go2] Press Play to listen on %GO2_SIM_BIND%:5005 for commands from %GO2_CONTROLLER_IP%.
call "%~dp0start_go2.bat" --sim-only
exit /b %errorlevel%
