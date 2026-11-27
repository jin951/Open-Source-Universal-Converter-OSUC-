@echo off
cd /d "%~dp0"
echo Installing OSUC CLI...
py -m pip install --user -e .
echo.
echo OSUC CLI installed! Try: osuc --help
pause
