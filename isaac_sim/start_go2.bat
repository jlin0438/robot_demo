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
set "controllerPython=%~dp0..\.venv\Scripts\python.exe"
set "controllerScript=%~dp0controller\run_sim.py"
if not exist "%controllerPython%" (
    echo Missing virtual environment interpreter at "%controllerPython%".
    echo See the controller setup in README.md or use start_go2.bat --sim-only for keyboard control.
    pause
    exit /b 1
)
if not exist "%controllerScript%" (
    echo Missing Go2 controller at "%controllerScript%".
    pause
    exit /b 1
)

start "Go2 Controller" /D "%~dp0.." "%controllerPython%" "%controllerScript%"
if errorlevel 1 (
    echo Failed to start the Go2 controller.
    pause
    exit /b 1
)

:launch
pushd "%~dp0" || exit /b 1
call "%launcher%" --ext-folder "%CD%\extensions" --enable robot_demo.go2_control --exec open_scene.py
set "result=%errorlevel%"
popd
exit /b %result%
