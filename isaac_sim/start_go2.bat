@echo off
setlocal
set "launcher=%~d0\isaac-sim-standalone-6.0.1-windows-x86_64\isaac-sim.bat"
if not exist "%launcher%" for %%I in (isaac-sim.bat) do set "launcher=%%~$PATH:I"
if defined ISAAC_SIM_PATH set "launcher=%ISAAC_SIM_PATH%\isaac-sim.bat"
if not exist "%launcher%" (
    echo Set ISAAC_SIM_PATH to the folder containing isaac-sim.bat.
    pause
    exit /b 1
)

if /i "%~1"=="--sim-only" goto launch
set "GO2_SIM_BIND="
set "GO2_CONTROLLER_IP="
set "voicePython=%~dp0..\.venv\Scripts\python.exe"
set "voiceScript=%~dp0..\go2_eday\run_sim.py"
if not exist "%voicePython%" (
    echo Missing virtual environment interpreter at "%voicePython%".
    pause
    exit /b 1
)
if not exist "%voiceScript%" (
    echo Missing voice launcher at "%voiceScript%".
    pause
    exit /b 1
)

start "Go2 Voice" /D "%~dp0.." "%voicePython%" "%voiceScript%"
if errorlevel 1 (
    echo Failed to start the Go2 voice application.
    pause
    exit /b 1
)

:launch
pushd "%~dp0" || exit /b 1
call "%launcher%" --ext-folder "%CD%\extensions" --enable robot_demo.go2_control --exec open_scene.py
set "result=%errorlevel%"
popd
exit /b %result%
