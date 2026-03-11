"""
TradingView Heatmap Discord Bot
Main entry point with system tray integration and GUI window.
"""

import sys
import os
import threading
import io
from datetime import datetime
from PIL import Image, ImageTk
import pystray
from pystray import MenuItem as item
import tkinter as tk
from tkinter import ttk
import pytz

from config import get_webhook_url, show_error_dialog
from screenshot import take_heatmap_screenshot
from discord_upload import upload_to_discord
from scheduler import HeatmapScheduler, MARKET_TZ, MARKET_OPEN_HOUR, MARKET_OPEN_MINUTE, MARKET_CLOSE_HOUR, MARKET_CLOSE_MINUTE, MARKET_DAYS

class HeatmapBotWindow:
    """GUI window showing last screenshot and countdown."""

    def __init__(self, bot):
        self.bot = bot
        self.root = None
        self.image_label = None
        self.countdown_label = None
        self.status_label = None
        self.last_screenshot_image = None
        self.countdown_job = None
        self._window_visible = False

    def create_window(self):
        """Create the main window (hidden initially)."""
        self.root = tk.Tk()
        self.root.title("TradingView Heatmap Bot")
        self.root.geometry("800x600")
        self.root.configure(bg='#1e1e1e')

        # Override close button to minimize to tray instead of quitting
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)

        # Create main frame
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Style configuration
        style = ttk.Style()
        style.configure('Dark.TFrame', background='#1e1e1e')
        style.configure('Dark.TLabel', background='#1e1e1e', foreground='white', font=('Helvetica', 12))
        style.configure('Title.TLabel', background='#1e1e1e', foreground='white', font=('Helvetica', 16, 'bold'))
        style.configure('Countdown.TLabel', background='#1e1e1e', foreground='#00ff88', font=('Helvetica', 14))

        main_frame.configure(style='Dark.TFrame')

        # Title
        title_label = ttk.Label(main_frame, text="TradingView Heatmap Bot", style='Title.TLabel')
        title_label.pack(pady=(0, 10))

        # Status label
        self.status_label = ttk.Label(main_frame, text="Status: Running", style='Dark.TLabel')
        self.status_label.pack(pady=(0, 5))

        # Countdown label
        self.countdown_label = ttk.Label(main_frame, text="Next screenshot: --:--:--", style='Countdown.TLabel')
        self.countdown_label.pack(pady=(0, 10))

        # Image frame with border
        image_frame = ttk.Frame(main_frame, style='Dark.TFrame')
        image_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Image label for screenshot
        self.image_label = tk.Label(image_frame, bg='#2d2d2d', text="No screenshot yet", fg='gray', font=('Helvetica', 14))
        self.image_label.pack(fill=tk.BOTH, expand=True)

        # Button frame
        button_frame = ttk.Frame(main_frame, style='Dark.TFrame')
        button_frame.pack(pady=10)

        # Take screenshot button
        screenshot_btn = tk.Button(
            button_frame,
            text="Take Screenshot Now",
            command=self._on_take_screenshot,
            bg='#0d6efd',
            fg='white',
            font=('Helvetica', 11),
            padx=20,
            pady=5
        )
        screenshot_btn.pack(side=tk.LEFT, padx=5)

        # Minimize to tray button
        minimize_btn = tk.Button(
            button_frame,
            text="Minimize to Tray",
            command=self.hide_window,
            bg='#6c757d',
            fg='white',
            font=('Helvetica', 11),
            padx=20,
            pady=5
        )
        minimize_btn.pack(side=tk.LEFT, padx=5)

        # Start hidden
        self.root.withdraw()
        self._window_visible = False

        # Start countdown update loop
        self._update_countdown()

    def _on_take_screenshot(self):
        """Handle take screenshot button click."""
        self.status_label.config(text="Status: Capturing screenshot...")
        self.root.update()
        thread = threading.Thread(target=self._capture_async, daemon=True)
        thread.start()

    def _capture_async(self):
        """Capture screenshot in background thread."""
        self.bot.capture_and_upload()
        if self.root:
            self.root.after(0, lambda: self.status_label.config(text="Status: Running"))

    def show_window(self):
        """Show the window."""
        if self.root:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
            self._window_visible = True

    def hide_window(self):
        """Hide the window to system tray."""
        if self.root:
            self.root.withdraw()
            self._window_visible = False

    def toggle_window(self):
        """Toggle window visibility."""
        if self._window_visible:
            self.hide_window()
        else:
            self.show_window()

    def update_screenshot(self, screenshot_bytes):
        """Update the displayed screenshot."""
        if not self.root or not self.image_label:
            return

        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(screenshot_bytes))

            # Resize to fit window while maintaining aspect ratio
            display_width = 760
            aspect_ratio = image.height / image.width
            display_height = int(display_width * aspect_ratio)

            image = image.resize((display_width, display_height), Image.Resampling.LANCZOS)

            # Convert to PhotoImage
            self.last_screenshot_image = ImageTk.PhotoImage(image)

            # Update label
            self.root.after(0, self._set_image)

        except Exception as e:
            print(f"Error updating screenshot display: {e}")

    def _set_image(self):
        """Set the image on the label (must be called from main thread)."""
        if self.image_label and self.last_screenshot_image:
            self.image_label.config(image=self.last_screenshot_image, text='')

    def _update_countdown(self):
        """Update the countdown timer."""
        if not self.root:
            return

        try:
            now = datetime.now(MARKET_TZ)
            next_time = self._get_next_capture_time(now)

            if next_time:
                delta = next_time - now
                total_seconds = int(delta.total_seconds())

                if total_seconds > 0:
                    hours = total_seconds // 3600
                    minutes = (total_seconds % 3600) // 60
                    seconds = total_seconds % 60

                    if hours > 0:
                        countdown_text = f"Next screenshot: {hours}h {minutes}m {seconds}s"
                    else:
                        countdown_text = f"Next screenshot: {minutes}m {seconds}s"

                    self.countdown_label.config(text=countdown_text)
                else:
                    self.countdown_label.config(text="Next screenshot: Soon...")
            else:
                self.countdown_label.config(text="Next screenshot: Market closed")

            # Update pause status
            if self.bot.scheduler and self.bot.scheduler.is_paused:
                self.status_label.config(text="Status: Paused")
            else:
                self.status_label.config(text="Status: Running")

        except Exception as e:
            print(f"Error updating countdown: {e}")

        # Schedule next update
        self.countdown_job = self.root.after(1000, self._update_countdown)

    def _get_next_capture_time(self, now):
        """Calculate the next capture time."""
        from datetime import timedelta

        # If it's a weekend, find next Monday
        days_ahead = 0
        check_date = now

        while check_date.weekday() not in MARKET_DAYS:
            days_ahead += 1
            check_date = now + timedelta(days=days_ahead)

        # Find the next :30 mark during market hours
        for day_offset in range(7):  # Check up to a week ahead
            check_date = now + timedelta(days=day_offset)

            if check_date.weekday() not in MARKET_DAYS:
                continue

            # Check each :30 time slot
            for hour in range(MARKET_OPEN_HOUR, MARKET_CLOSE_HOUR + 1):
                capture_time = check_date.replace(hour=hour, minute=30, second=0, microsecond=0)

                # Skip times before market open
                if hour == MARKET_OPEN_HOUR and 30 < MARKET_OPEN_MINUTE:
                    continue

                # Skip times after market close
                if hour == MARKET_CLOSE_HOUR and 30 > MARKET_CLOSE_MINUTE:
                    continue

                if capture_time > now:
                    return capture_time

        return None

    def run_mainloop(self):
        """Run the tkinter main loop."""
        if self.root:
            self.root.mainloop()

    def destroy(self):
        """Destroy the window."""
        if self.countdown_job:
            self.root.after_cancel(self.countdown_job)
        if self.root:
            self.root.quit()
            self.root.destroy()


class HeatmapBot:
    """Main application class for the heatmap bot."""

    def __init__(self):
        self.webhook_url = None
        self.scheduler = None
        self.tray_icon = None
        self.window = None
        self.is_capturing = False
        self.last_screenshot = None

    def capture_and_upload(self):
        """Take a screenshot and upload it to Discord."""
        if self.is_capturing:
            print("Capture already in progress, skipping...")
            return

        self.is_capturing = True
        try:
            print("Starting capture and upload...")

            # Take screenshot
            screenshot = take_heatmap_screenshot()
            if not screenshot:
                print("Failed to capture screenshot")
                return

            # Store last screenshot and update window
            self.last_screenshot = screenshot
            if self.window:
                self.window.update_screenshot(screenshot)

            # Upload to Discord
            success = upload_to_discord(self.webhook_url, screenshot)
            if success:
                print("Capture and upload completed successfully!")
            else:
                print("Upload failed")

        except Exception as e:
            print(f"Error during capture and upload: {e}")
        finally:
            self.is_capturing = False

    def on_show_window(self, icon=None, item=None):
        """Menu handler: Show the window."""
        if self.window:
            self.window.show_window()

    def on_take_screenshot(self, icon=None, item=None):
        """Menu handler: Take screenshot now."""
        thread = threading.Thread(target=self.capture_and_upload, daemon=True)
        thread.start()

    def on_toggle_pause(self, icon, item):
        """Menu handler: Toggle pause/resume."""
        if self.scheduler:
            is_paused = self.scheduler.toggle_pause()
            self._update_icon(is_paused)

    def on_exit(self, icon, item):
        """Menu handler: Exit the application."""
        print("Exiting...")
        if self.scheduler:
            self.scheduler.stop()
        if self.window:
            self.window.destroy()
        icon.stop()

    def _is_paused(self, item):
        """Check if scheduler is paused (for menu checkmark)."""
        return self.scheduler and self.scheduler.is_paused

    def _update_icon(self, is_paused):
        """Update the tray icon based on state."""
        if self.tray_icon:
            icon_image = self._create_icon_image(greyed_out=is_paused)
            self.tray_icon.icon = icon_image

    def _create_icon_image(self, greyed_out=False):
        """Create the system tray icon image."""
        icon_path = self._get_icon_path()
        if icon_path and os.path.exists(icon_path):
            try:
                img = Image.open(icon_path)
                if greyed_out:
                    img = img.convert('LA').convert('RGBA')
                return img
            except Exception as e:
                print(f"Could not load icon: {e}")

        # Create a simple icon programmatically
        size = 64
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))

        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)

        if greyed_out:
            color = (128, 128, 128, 255)
        else:
            color = (0, 200, 100, 255)

        bar_width = 10
        bars = [(8, 45), (22, 30), (36, 50), (50, 20)]
        for x, height in bars:
            draw.rectangle([x, size - height, x + bar_width, size - 5], fill=color)

        return img

    def _get_icon_path(self):
        """Get the path to the icon file."""
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS if hasattr(sys, '_MEIPASS') else os.path.dirname(sys.executable)
        else:
            base_path = os.path.dirname(os.path.abspath(__file__))

        return os.path.join(base_path, 'icon.ico')

    def on_change_webhook(self, icon=None, item=None):
        """Menu handler: Change webhook URL."""
        from config import prompt_for_webhook, save_config, load_config
        new_webhook = prompt_for_webhook()
        if new_webhook:
            config = load_config()
            config['webhook_url'] = new_webhook
            save_config(config)
            self.webhook_url = new_webhook
            print(f"Webhook URL updated: {new_webhook[:50]}...")

    def _create_menu(self):
        """Create the system tray menu."""
        return pystray.Menu(
            item('Open Window', self.on_show_window, default=True),
            item('Take Screenshot Now', self.on_take_screenshot),
            item('Pause', self.on_toggle_pause, checked=self._is_paused),
            pystray.Menu.SEPARATOR,
            item('Change Webhook', self.on_change_webhook),
            item('Quit', self.on_exit)
        )

    def _run_tray_icon(self):
        """Run the system tray icon in a separate thread."""
        icon_image = self._create_icon_image()
        self.tray_icon = pystray.Icon(
            "TradingView Heatmap Bot",
            icon_image,
            "TradingView Heatmap Bot",
            self._create_menu()
        )
        self.tray_icon.run()

    def run(self):
        """Run the bot."""
        print("TradingView Heatmap Bot starting...")

        # Get webhook URL (will prompt if not configured)
        self.webhook_url = get_webhook_url()
        if not self.webhook_url:
            show_error_dialog(
                "Configuration Error",
                "Discord webhook URL is required. Please restart and enter a valid webhook URL."
            )
            return

        print(f"Webhook URL configured: {self.webhook_url[:50]}...")

        # Initialize scheduler
        self.scheduler = HeatmapScheduler(self.capture_and_upload)
        self.scheduler.start()

        # Check platform
        is_windows = sys.platform == 'win32'

        if is_windows:
            # Windows: Use system tray with GUI window
            self.window = HeatmapBotWindow(self)
            self.window.create_window()

            # Run system tray in separate thread
            tray_thread = threading.Thread(target=self._run_tray_icon, daemon=True)
            tray_thread.start()

            print("Bot is now running.")
            print("Right-click the tray icon to access menu options.")

            # Run tkinter main loop (this blocks)
            self.window.run_mainloop()
        else:
            # macOS/Linux: Just use GUI window (no system tray due to threading issues)
            print("Running in window-only mode (macOS/Linux)")
            self._run_window_only_mode()

        print("Bot stopped.")

    def _run_window_only_mode(self):
        """Run with just a window (no system tray) for macOS compatibility."""
        import tkinter as tk
        from tkinter import ttk

        root = tk.Tk()
        root.title("TradingView Heatmap Bot")
        root.geometry("800x650")
        root.configure(bg='#2d2d2d')

        # Use regular tk widgets instead of ttk for better color control on macOS
        main_frame = tk.Frame(root, bg='#2d2d2d')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Title
        tk.Label(main_frame, text="TradingView Heatmap Bot",
                 bg='#2d2d2d', fg='#ffffff', font=('Helvetica', 16, 'bold')).pack(pady=(0, 10))

        # Status
        status_label = tk.Label(main_frame, text="Status: Running",
                                bg='#2d2d2d', fg='#cccccc', font=('Helvetica', 12))
        status_label.pack(pady=(0, 5))

        # Countdown
        countdown_label = tk.Label(main_frame, text="Next screenshot: --:--:--",
                                   bg='#2d2d2d', fg='#00ff88', font=('Helvetica', 14))
        countdown_label.pack(pady=(0, 10))

        # Image area
        image_label = tk.Label(main_frame, bg='#1e1e1e', text="No screenshot yet",
                               fg='#888888', font=('Helvetica', 14))
        image_label.pack(fill=tk.BOTH, expand=True, pady=10)

        # Store reference to prevent garbage collection
        self._tk_image = None

        def update_image(screenshot_bytes):
            try:
                image = Image.open(io.BytesIO(screenshot_bytes))
                display_width = 760
                aspect_ratio = image.height / image.width
                display_height = int(display_width * aspect_ratio)
                image = image.resize((display_width, display_height), Image.Resampling.LANCZOS)
                self._tk_image = ImageTk.PhotoImage(image)
                image_label.config(image=self._tk_image, text='')
            except Exception as e:
                print(f"Error updating image: {e}")

        def take_screenshot():
            status_label.config(text="Status: Capturing...")
            root.update()

            def capture():
                screenshot = take_heatmap_screenshot()
                if screenshot:
                    self.last_screenshot = screenshot
                    root.after(0, lambda: update_image(screenshot))
                    upload_to_discord(self.webhook_url, screenshot)
                root.after(0, lambda: status_label.config(text="Status: Running"))

            threading.Thread(target=capture, daemon=True).start()

        def update_countdown():
            try:
                now = datetime.now(MARKET_TZ)
                next_time = self._get_next_capture_time(now)

                if next_time:
                    delta = next_time - now
                    total_seconds = int(delta.total_seconds())
                    if total_seconds > 0:
                        hours = total_seconds // 3600
                        minutes = (total_seconds % 3600) // 60
                        seconds = total_seconds % 60
                        if hours > 0:
                            text = f"Next screenshot: {hours}h {minutes}m {seconds}s"
                        else:
                            text = f"Next screenshot: {minutes}m {seconds}s"
                        countdown_label.config(text=text)
                    else:
                        countdown_label.config(text="Next screenshot: Soon...")
                else:
                    countdown_label.config(text="Next screenshot: Market closed")

                if self.scheduler and self.scheduler.is_paused:
                    status_label.config(text="Status: Paused")
            except Exception as e:
                print(f"Countdown error: {e}")

            root.after(1000, update_countdown)

        def toggle_pause():
            if self.scheduler:
                is_paused = self.scheduler.toggle_pause()
                pause_btn.config(text="Resume" if is_paused else "Pause")

        def change_webhook():
            """Open dialog to change webhook URL."""
            from config import prompt_for_webhook, save_config, load_config
            new_webhook = prompt_for_webhook()
            if new_webhook:
                config = load_config()
                config['webhook_url'] = new_webhook
                save_config(config)
                self.webhook_url = new_webhook
                status_label.config(text="Status: Webhook updated!")
                root.after(2000, lambda: status_label.config(text="Status: Running"))

        # Buttons row 1
        btn_frame = tk.Frame(main_frame, bg='#2d2d2d')
        btn_frame.pack(pady=5)

        tk.Button(btn_frame, text="Take Screenshot Now", command=take_screenshot,
                  bg='#0d6efd', fg='black', activebackground='#0b5ed7', activeforeground='black',
                  font=('Helvetica', 11), padx=20, pady=5, relief=tk.FLAT,
                  highlightbackground='#0d6efd').pack(side=tk.LEFT, padx=5)

        pause_btn = tk.Button(btn_frame, text="Pause", command=toggle_pause,
                              bg='#ffc107', fg='black', activebackground='#e0a800', activeforeground='black',
                              font=('Helvetica', 11), padx=20, pady=5, relief=tk.FLAT,
                              highlightbackground='#ffc107')
        pause_btn.pack(side=tk.LEFT, padx=5)

        # Buttons row 2
        btn_frame2 = tk.Frame(main_frame, bg='#2d2d2d')
        btn_frame2.pack(pady=5)

        tk.Button(btn_frame2, text="Change Webhook", command=change_webhook,
                  bg='#6c757d', fg='black', activebackground='#5a6268', activeforeground='black',
                  font=('Helvetica', 11), padx=20, pady=5, relief=tk.FLAT,
                  highlightbackground='#6c757d').pack(side=tk.LEFT, padx=5)

        tk.Button(btn_frame2, text="Quit", command=root.quit,
                  bg='#dc3545', fg='black', activebackground='#bb2d3b', activeforeground='black',
                  font=('Helvetica', 11), padx=20, pady=5, relief=tk.FLAT,
                  highlightbackground='#dc3545').pack(side=tk.LEFT, padx=5)

        update_countdown()
        root.mainloop()

    def _get_next_capture_time(self, now):
        """Calculate the next capture time."""
        from datetime import timedelta

        for day_offset in range(7):
            check_date = now + timedelta(days=day_offset)

            if check_date.weekday() not in MARKET_DAYS:
                continue

            for hour in range(MARKET_OPEN_HOUR, MARKET_CLOSE_HOUR + 1):
                capture_time = check_date.replace(hour=hour, minute=30, second=0, microsecond=0)

                if hour == MARKET_OPEN_HOUR and 30 < MARKET_OPEN_MINUTE:
                    continue
                if hour == MARKET_CLOSE_HOUR and 30 > MARKET_CLOSE_MINUTE:
                    continue

                if capture_time > now:
                    return capture_time

        return None


def main():
    """Main entry point."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            pass
    except Exception as e:
        print(f"Note: You may need to run 'playwright install chromium' first")
        print(f"Error: {e}")

    bot = HeatmapBot()
    bot.run()


if __name__ == "__main__":
    main()
