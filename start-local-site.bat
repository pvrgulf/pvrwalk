@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if not errorlevel 1 (
    start "Cambo Walks local website" /D "%~dp0" py -m http.server 8000 --bind 127.0.0.1
    goto :open_site
)

where python >nul 2>&1
if not errorlevel 1 (
    start "Cambo Walks local website" /D "%~dp0" python -m http.server 8000 --bind 127.0.0.1
    goto :open_site
)

echo Python could not be found. Install Python, then try again.
pause
exit /b 1

:open_site
timeout /t 2 /nobreak >nul
start "" "http://127.0.0.1:8000/home.html"
echo.
echo The local website is running at http://127.0.0.1:8000/
echo Close the separate server window or press Ctrl+C there to stop it.
endlocal
