# Windows Setup Guide

## Building the Standalone Executable

### On the Windows build machine:

1. **Install Python 3.9+** from https://python.org
   - Check "Add Python to PATH" during installation

2. **Copy this project folder** to the Windows machine

3. **Open Command Prompt** in the project folder

4. **Run the build script:**
   ```
   build.bat
   ```

5. **Wait for build to complete** (may take several minutes)

6. **Find the executable** at `dist\TradingViewHeatmapBot.exe` (~200-300MB)

---

## Running on Target Windows PCs

**No setup required!** The executable is fully standalone with Chromium bundled.

1. **Copy** `TradingViewHeatmapBot.exe` to the target PC
2. **Double-click** to run
3. **Enter your Discord webhook URL** when prompted (first run only)

That's it!

---

## Usage

- **System tray icon** appears in the taskbar (bottom-right)
- **Right-click** the icon for menu options:
  - Open Window - Show the main window
  - Take Screenshot Now - Capture immediately
  - Pause/Resume - Toggle scheduled captures
  - Change Webhook - Update Discord webhook URL
  - Quit - Exit the application

- **Clicking X** on the window minimizes to tray (doesn't quit)
- **Quit** from tray menu to fully exit

- **Schedule:** Captures at :30 of each hour during market hours
  - Monday-Friday only
  - 9:30 AM, 10:30 AM, 11:30 AM, 12:30 PM, 1:30 PM, 2:30 PM, 3:30 PM, 4:30 PM Eastern

---

## Discord Webhook Setup

1. Open Discord and go to your server
2. Right-click the channel → "Edit Channel"
3. Go to "Integrations" → "Webhooks"
4. Click "New Webhook"
5. Name it (e.g., "TradingView Bot")
6. Click "Copy Webhook URL"
7. Paste when the app prompts you

---

## Troubleshooting

**App won't start:**
- Try running as Administrator
- Check Windows Defender/antivirus isn't blocking it

**Screenshot fails:**
- Check internet connection
- TradingView website may be temporarily unavailable
- App will retry automatically (up to 5 times)

**Wrong webhook:**
- Click "Change Webhook" button in the window
- Or delete `config.json` next to the .exe and restart
