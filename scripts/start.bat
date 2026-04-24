@echo off
REM Start the drone-stream-relay supervisor (Windows).
setlocal

set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%.."

pushd "%PROJECT_ROOT%"

if exist "%PROJECT_ROOT%\venv\Scripts\python.exe" (
    "%PROJECT_ROOT%\venv\Scripts\python.exe" "%PROJECT_ROOT%\server\relay_server.py" --config "%PROJECT_ROOT%\server\config.yaml"
) else (
    python "%PROJECT_ROOT%\server\relay_server.py" --config "%PROJECT_ROOT%\server\config.yaml"
)

set "EXITCODE=%ERRORLEVEL%"
popd
endlocal & exit /b %EXITCODE%
