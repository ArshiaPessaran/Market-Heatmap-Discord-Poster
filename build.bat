@echo off
setlocal enabledelayedexpansion

echo ============================================
echo  TradingView Heatmap Bot - Build Script
echo  (Standalone with bundled Chromium)
echo ============================================
echo.

REM Check Python is installed
python --version >NUL 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Install dependencies
echo [1/4] Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

REM Install Playwright browsers
echo.
echo [2/4] Installing Playwright Chromium browser...
playwright install chromium
if errorlevel 1 (
    echo ERROR: Failed to install Playwright browser
    pause
    exit /b 1
)

REM Find Playwright browsers path
echo.
echo [3/4] Locating Chromium browser files...
set "BROWSERS_PATH=%LOCALAPPDATA%\ms-playwright"

if not exist "%BROWSERS_PATH%" (
    echo ERROR: Could not find Playwright browsers at %BROWSERS_PATH%
    echo Please run: playwright install chromium
    pause
    exit /b 1
)

echo Found browsers at: %BROWSERS_PATH%

REM Build the executable with bundled Chromium
echo.
echo [4/4] Building standalone executable...
echo This may take several minutes...
echo.

if exist icon.ico (
    pyinstaller --onefile --windowed ^
        --icon=icon.ico ^
        --add-data "icon.ico;." ^
        --add-data "%BROWSERS_PATH%;ms-playwright" ^
        --hidden-import=jaraco ^
        --hidden-import=jaraco.functools ^
        --hidden-import=jaraco.context ^
        --hidden-import=jaraco.text ^
        --name "TradingViewHeatmapBot" ^
        main.py
) else (
    pyinstaller --onefile --windowed ^
        --add-data "%BROWSERS_PATH%;ms-playwright" ^
        --hidden-import=jaraco ^
        --hidden-import=jaraco.functools ^
        --hidden-import=jaraco.context ^
        --hidden-import=jaraco.text ^
        --name "TradingViewHeatmapBot" ^
        main.py
)

echo.
if exist dist\TradingViewHeatmapBot.exe (
    echo ============================================
    echo  BUILD SUCCESSFUL!
    echo ============================================
    echo.

    REM Get file size
    for %%A in (dist\TradingViewHeatmapBot.exe) do set "SIZE=%%~zA"
    set /a "SIZE_MB=!SIZE! / 1048576"

    echo Executable: dist\TradingViewHeatmapBot.exe
    echo Size: ~!SIZE_MB! MB
    echo.
    echo This is a STANDALONE executable.
    echo No additional setup required on target PCs!
    echo.
    echo Just copy and run TradingViewHeatmapBot.exe
    echo.
) else (
    echo ============================================
    echo  BUILD FAILED
    echo ============================================
    echo Please check the error messages above.
)

pause
