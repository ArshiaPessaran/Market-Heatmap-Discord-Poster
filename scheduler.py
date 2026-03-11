"""Scheduling logic for the heatmap bot (9:30 AM, 12:45 PM, 4:00 PM ET)."""

import schedule
import time
import threading
from datetime import datetime
import pytz

# Market hours configuration (Eastern Time)
MARKET_TZ = pytz.timezone('US/Eastern')
MARKET_OPEN_HOUR = 9
MARKET_OPEN_MINUTE = 30
MARKET_CLOSE_HOUR = 16
MARKET_CLOSE_MINUTE = 30
MARKET_DAYS = [0, 1, 2, 3, 4]  # Monday=0 through Friday=4

class HeatmapScheduler:
    """Manages hourly scheduling of heatmap captures during market hours."""

    def __init__(self, capture_callback):
        """
        Initialize the scheduler.

        Args:
            capture_callback: Function to call when it's time to capture
        """
        self.capture_callback = capture_callback
        self.is_paused = False
        self.is_running = False
        self._thread = None
        self._stop_event = threading.Event()

    def _is_market_hours(self):
        """Check if current time is within market hours (Mon-Fri, 9:30 AM - 4:30 PM ET)."""
        now_et = datetime.now(MARKET_TZ)

        # Check if it's a weekday
        if now_et.weekday() not in MARKET_DAYS:
            return False

        # Check time (9:30 AM to 4:30 PM)
        current_minutes = now_et.hour * 60 + now_et.minute
        market_open_minutes = MARKET_OPEN_HOUR * 60 + MARKET_OPEN_MINUTE
        market_close_minutes = MARKET_CLOSE_HOUR * 60 + MARKET_CLOSE_MINUTE

        return market_open_minutes <= current_minutes <= market_close_minutes

    def start(self):
        """Start the scheduler in a background thread."""
        if self.is_running:
            return

        self.is_running = True
        self._stop_event.clear()

        # Schedule to run at specific times: 9:30 AM, 12:45 PM, 4:00 PM
        schedule.every().day.at("09:30").do(self._scheduled_task)
        schedule.every().day.at("12:45").do(self._scheduled_task)
        schedule.every().day.at("16:00").do(self._scheduled_task)

        # Start the scheduler thread
        self._thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self._thread.start()

        print("Scheduler started - will capture heatmap at 9:30 AM, 12:45 PM, and 4:00 PM ET (Mon-Fri)")

    def stop(self):
        """Stop the scheduler."""
        self.is_running = False
        self._stop_event.set()
        schedule.clear()

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

        print("Scheduler stopped")

    def pause(self):
        """Pause the scheduler."""
        self.is_paused = True
        print("Scheduler paused")

    def resume(self):
        """Resume the scheduler."""
        self.is_paused = False
        print("Scheduler resumed")

    def toggle_pause(self):
        """Toggle pause state."""
        if self.is_paused:
            self.resume()
        else:
            self.pause()
        return self.is_paused

    def _scheduled_task(self):
        """Called by schedule when it's time to capture."""
        now_et = datetime.now(MARKET_TZ)

        if self.is_paused:
            print(f"[{now_et.strftime('%Y-%m-%d %H:%M:%S %Z')}] Scheduled capture skipped (paused)")
            return

        if not self._is_market_hours():
            print(f"[{now_et.strftime('%Y-%m-%d %H:%M:%S %Z')}] Outside market hours, skipping")
            return

        print(f"[{now_et.strftime('%Y-%m-%d %H:%M:%S %Z')}] Running scheduled capture...")
        try:
            self.capture_callback()
        except Exception as e:
            print(f"Error during scheduled capture: {e}")

    def _run_scheduler(self):
        """Run the schedule loop in a thread."""
        while not self._stop_event.is_set():
            schedule.run_pending()
            # Check every 10 seconds
            self._stop_event.wait(timeout=10)

    def trigger_now(self):
        """Trigger an immediate capture (bypasses pause)."""
        print(f"[{datetime.now()}] Manual capture triggered...")
        try:
            self.capture_callback()
        except Exception as e:
            print(f"Error during manual capture: {e}")

if __name__ == "__main__":
    # Test the scheduler
    def test_callback():
        print(f"Capture triggered at {datetime.now(MARKET_TZ).strftime('%Y-%m-%d %H:%M:%S %Z')}")

    scheduler = HeatmapScheduler(test_callback)

    # Show current market hours status
    now_et = datetime.now(MARKET_TZ)
    print(f"Current time (ET): {now_et.strftime('%A, %Y-%m-%d %H:%M:%S %Z')}")
    print(f"Is market hours: {scheduler._is_market_hours()}")
    print(f"Schedule: Mon-Fri 9:30 AM, 12:45 PM, 4:00 PM ET")
    print()

    scheduler.start()

    print("Scheduler is running. Press Ctrl+C to stop.")
    print("Testing manual trigger...")
    scheduler.trigger_now()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        scheduler.stop()
        print("Test complete")
