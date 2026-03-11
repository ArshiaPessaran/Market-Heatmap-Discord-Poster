# TradingView Heatmap Discord Bot

A Windows background application that captures TradingView S&P 500 heatmap screenshots hourly and uploads them to Discord via webhook.

## Features

- Captures TradingView S&P 500 heatmap screenshots hourly
- Configures heatmap to "Mono" size and "1 hour" performance color
- Uploads screenshots to Discord via webhook
- System tray icon for easy control
- Manual screenshot trigger option
- Pause/Resume scheduling

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure Discord Webhook

1. Open Discord and go to your server
2. Right-click the channel → "Edit Channel"
3. Go to "Integrations" → "Webhooks"
4. Click "New Webhook"
5. Name it (e.g., "TradingView Bot")
6. Click "Copy Webhook URL"

On first run, the app will prompt you for this URL.

### 3. Run the Bot

```bash
python main.py
```

The bot will:
- Show a system tray icon
- Prompt for webhook URL if not configured
- Start capturing screenshots every hour on the hour

### System Tray Menu

Right-click the tray icon for options:
- **Take Screenshot Now** - Capture and upload immediately
- **Pause/Resume** - Toggle the hourly scheduler
- **Exit** - Close the application

## Building Windows Executable

Run the build script:

```bash
build.bat
```

The executable will be created at `dist/TradingViewHeatmapBot.exe`.

**Note:** The executable requires Playwright's Chromium browser. Run `playwright install chromium` on the target machine before first use.

## Files

- `main.py` - Entry point and system tray setup
- `screenshot.py` - Browser automation and screenshot capture
- `discord_upload.py` - Discord webhook integration
- `scheduler.py` - Hourly scheduling logic
- `config.py` - Configuration management
- `icon.ico` - System tray icon
- `build.bat` - PyInstaller build script

## Configuration

Settings are stored in `config.json` in the same directory as the executable/script:

```json
{
  "webhook_url": "https://discord.com/api/webhooks/..."
}
```
