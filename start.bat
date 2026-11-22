@echo off
rem Windows: double-click this file to start KITWISE. Close the window or press Ctrl+C to stop.
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 start.py %*
  goto done
)
where python >nul 2>nul
if %errorlevel%==0 (
  python start.py %*
  goto done
)
echo KITWISE needs 64-bit Python 3.9 or newer.
echo Install it from python.org, tick "Add python.exe to PATH", then double-click this file again.
pause
exit /b 1
:done
if errorlevel 1 pause
