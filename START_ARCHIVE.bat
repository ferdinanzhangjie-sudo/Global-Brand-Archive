@echo off
setlocal
cd /d "%~dp0"

echo ========================================
echo Global Brand Archive - One Click Builder
echo ========================================
echo.

echo Checking Python availability...
py -3 --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_CMD=py -3"
) else (
    python --version >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        set "PYTHON_CMD=python"
    ) else (
        echo ERROR: Python 3 was not found.
        echo Install Python 3 from https://www.python.org/downloads/ and run this file again.
        pause
        exit /b 1
    )
)

%PYTHON_CMD% --version
echo.
echo No third-party Python dependencies are required. The archive uses the Python standard library.
echo.

echo Running archive generation pipeline...
%PYTHON_CMD% scripts\build_archive.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Archive build failed. Review the messages above.
    pause
    exit /b 1
)

echo.
echo ========================================
echo Archive build complete.
echo Open: %CD%\FINAL_ARCHIVE\website\index.html
echo ========================================
echo.
pause
