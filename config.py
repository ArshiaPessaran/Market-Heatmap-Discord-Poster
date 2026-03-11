"""Configuration management for TradingView Heatmap Bot."""

import json
import os
import sys
import ctypes

CONFIG_FILENAME = "config.json"

def get_config_path():
    """Get the path to config.json in AppData (hidden from user)."""
    # Store config in AppData to avoid cluttering the executable folder
    appdata_dir = os.path.join(os.getenv('APPDATA'), 'TradingViewHeatmapBot')

    # Create the directory if it doesn't exist
    os.makedirs(appdata_dir, exist_ok=True)

    return os.path.join(appdata_dir, CONFIG_FILENAME)

def load_config():
    """Load configuration from config.json."""
    config_path = get_config_path()
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            return json.load(f)
    return {}

def save_config(config):
    """Save configuration to config.json."""
    config_path = get_config_path()
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)

def get_webhook_url():
    """Get Discord webhook URL, prompting user if not configured."""
    # Try to load from config file
    config = load_config()
    if 'webhook_url' in config and config['webhook_url']:
        return config['webhook_url']

    # Prompt user for webhook URL if not configured
    webhook_url = prompt_for_webhook()
    if webhook_url:
        config['webhook_url'] = webhook_url
        save_config(config)
        return webhook_url

    return None

def prompt_for_webhook():
    """Prompt user for Discord webhook URL using a simple dialog."""
    try:
        # Try tkinter first for a proper input dialog
        import tkinter as tk
        from tkinter import simpledialog

        root = tk.Tk()
        root.withdraw()  # Hide the main window
        root.attributes('-topmost', True)

        webhook_url = simpledialog.askstring(
            "Discord Webhook Setup",
            "Enter your Discord webhook URL:\n\n"
            "To get this URL:\n"
            "1. Open Discord and go to your server\n"
            "2. Right-click the channel → Edit Channel\n"
            "3. Go to Integrations → Webhooks\n"
            "4. Click New Webhook → Copy Webhook URL",
            parent=root
        )

        root.destroy()
        return webhook_url

    except Exception as e:
        print(f"Error showing dialog: {e}")
        # Fallback to console input
        print("\n" + "="*50)
        print("Discord Webhook Setup")
        print("="*50)
        print("\nTo get your webhook URL:")
        print("1. Open Discord and go to your server")
        print("2. Right-click the channel → Edit Channel")
        print("3. Go to Integrations → Webhooks")
        print("4. Click New Webhook → Copy Webhook URL")
        print("\nEnter your Discord webhook URL:")
        return input().strip()

def show_error_dialog(title, message):
    """Show an error dialog using Windows API."""
    try:
        if sys.platform == 'win32':
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)  # MB_ICONERROR
        else:
            # Fallback for non-Windows
            print(f"ERROR - {title}: {message}")
    except Exception as e:
        print(f"ERROR - {title}: {message}")
