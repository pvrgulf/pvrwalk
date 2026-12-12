@echo off
setlocal
title PVR Walk - Create One Walk Booklet
cd /d "%~dp0"

echo.
echo ==========================================
echo   PVR Walk - Create One Walk Booklet
echo ==========================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python was not found.
    echo Install Python and enable "Add python.exe to PATH".
    pause
    exit /b 1
)

python -c "import pymupdf, PIL" >nul 2>nul
if errorlevel 1 (
    echo Installing PyMuPDF and Pillow...
    python -m pip install pymupdf pillow
    if errorlevel 1 (
        echo ERROR: Package installation failed.
        pause
        exit /b 1
    )
)

python tools\build_selected_walk_booklet.py
if errorlevel 1 (
    echo.
    echo BOOKLET CREATION FAILED.
    pause
    exit /b 1
)

echo.
pause
