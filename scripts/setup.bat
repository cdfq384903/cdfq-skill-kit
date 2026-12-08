@echo off
setlocal
set "SCRIPT_DIR=%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 -c "" >nul 2>nul
    if not errorlevel 1 (
        py -3 "%SCRIPT_DIR%setup.py" %*
        exit /b %errorlevel%
    )
)

where python >nul 2>nul
if %errorlevel%==0 (
    python "%SCRIPT_DIR%setup.py" %*
    exit /b %errorlevel%
)

echo Error: Python 3 is required to run setup.bat. 1>&2
exit /b 1
