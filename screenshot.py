"""Browser automation and screenshot capture for TradingView heatmap."""

import os
import sys
import time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from config import show_error_dialog

def _setup_playwright_path():
    """Set up Playwright browser path for bundled executable."""
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        base_path = sys._MEIPASS if hasattr(sys, '_MEIPASS') else os.path.dirname(sys.executable)
        browsers_path = os.path.join(base_path, 'ms-playwright')
        if os.path.exists(browsers_path):
            os.environ['PLAYWRIGHT_BROWSERS_PATH'] = browsers_path

_setup_playwright_path()

TRADINGVIEW_HEATMAP_URL = "https://www.tradingview.com/heatmap/stock/"
MAX_RETRIES = 5
RETRY_DELAY = 5  # seconds

def take_heatmap_screenshot():
    """
    Capture a screenshot of the TradingView S&P 500 heatmap.

    Returns:
        bytes: Screenshot as PNG bytes, or None on failure.
    """
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            screenshot_bytes = _capture_screenshot()
            if screenshot_bytes:
                return screenshot_bytes
        except Exception as e:
            last_error = str(e)
            print(f"Screenshot attempt {attempt}/{MAX_RETRIES} failed: {e}")

            if attempt < MAX_RETRIES:
                # Exponential backoff
                wait_time = RETRY_DELAY * (2 ** (attempt - 1))
                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)

    # All retries failed
    error_message = f"Failed to capture screenshot after {MAX_RETRIES} attempts.\n\nLast error: {last_error}"
    show_error_dialog("Screenshot Error", error_message)
    return None

def _capture_screenshot():
    """Internal function to capture the screenshot using TradingView's download feature."""
    with sync_playwright() as p:
        # Launch browser in headless mode
        browser = p.chromium.launch(headless=True)

        # Create context with specific viewport
        context = browser.new_context(
            viewport={'width': 1280, 'height': 720},
            device_scale_factor=1,
            accept_downloads=True
        )

        # Set dark mode cookie before navigating
        context.add_cookies([{
            'name': 'theme',
            'value': 'dark',
            'domain': '.tradingview.com',
            'path': '/'
        }])

        page = context.new_page()

        try:
            # Navigate to TradingView heatmap
            print("Navigating to TradingView heatmap (dark mode)...")
            page.goto(TRADINGVIEW_HEATMAP_URL, wait_until='networkidle', timeout=60000)

            # Wait for the heatmap to load
            print("Waiting for heatmap to render...")
            page.wait_for_selector('canvas', timeout=30000)
            time.sleep(2)  # Extra wait for full render

            # Configure heatmap settings
            _configure_heatmap_settings(page)

            # Wait for re-render after settings change
            print("Waiting for heatmap to update...")
            time.sleep(2)

            # Download the image using TradingView's built-in feature
            print("Downloading image from TradingView...")
            image_bytes = _download_heatmap_image(page)

            if image_bytes:
                print("Image downloaded successfully!")
                return image_bytes

            # Fallback to screenshot if download fails
            print("Download failed, falling back to screenshot...")
            _enter_fullscreen(page)
            time.sleep(1)
            screenshot_bytes = page.screenshot(type='png', full_page=False)
            print("Screenshot captured successfully!")
            return screenshot_bytes

        finally:
            browser.close()

def _configure_heatmap_settings(page):
    """Configure the heatmap to show Mono size and 1-hour performance."""

    # Click on Size dropdown and select "Mono size"
    try:
        print("Configuring size to Mono...")
        # Find and click the Size dropdown button
        size_button = page.locator('button:has-text("Market cap"), button:has-text("size")').first
        if size_button.is_visible(timeout=5000):
            size_button.click()
            time.sleep(0.5)

            # Click on "Mono size" option
            mono_option = page.locator('text="Mono size"').first
            if mono_option.is_visible(timeout=3000):
                mono_option.click()
                time.sleep(1)  # Wait for dropdown to close and heatmap to update
                print("Selected Mono size")
    except Exception as e:
        print(f"Warning: Could not set size to Mono: {e}")

    # Click on Color dropdown and select "Change 1D, %"
    try:
        print("Configuring color to daily performance...")
        # Find and click the Color/Change dropdown button
        color_button = page.locator('button:has-text("Change")').first
        if color_button.is_visible(timeout=5000):
            color_button.click()
            time.sleep(0.5)

            # Click on "Change 1D, %" option
            day_option = page.locator('text="Change 1D, %"').first
            if day_option.is_visible(timeout=3000):
                day_option.click()
                time.sleep(1)  # Wait for dropdown to close and heatmap to update
                print("Selected Change 1D, %")
    except Exception as e:
        print(f"Warning: Could not set performance to daily: {e}")

    # Click somewhere neutral to close any open dropdowns
    try:
        page.locator('canvas').first.click()
        time.sleep(0.5)
    except:
        pass


def _enter_fullscreen(page):
    """Click the fullscreen button to maximize the heatmap view."""
    try:
        print("Entering fullscreen mode...")
        fullscreen_btn = page.locator('[data-qa-id="heatmap-top-bar_fullscreen"]')
        if fullscreen_btn.is_visible(timeout=3000):
            fullscreen_btn.click()
            time.sleep(1)  # Wait for fullscreen transition
            print("Fullscreen mode activated")
    except Exception as e:
        print(f"Warning: Could not enter fullscreen: {e}")


def _download_heatmap_image(page):
    """Download the heatmap image using TradingView's built-in download feature."""
    try:
        # Click the share button to open dropdown
        share_btn = page.locator('[data-qa-id="heatmap-top-bar_share"]')
        if not share_btn.is_visible(timeout=5000):
            print("Share button not found")
            return None

        share_btn.click()
        time.sleep(0.5)

        # Click "Download image" option and wait for download
        with page.expect_download(timeout=30000) as download_info:
            download_option = page.locator('text="Download image"')
            if download_option.is_visible(timeout=3000):
                download_option.click()
            else:
                print("Download image option not found")
                return None

        download = download_info.value

        # Read the downloaded file
        download_path = download.path()
        with open(download_path, 'rb') as f:
            image_bytes = f.read()

        return image_bytes

    except Exception as e:
        print(f"Warning: Could not download image: {e}")
        return None

if __name__ == "__main__":
    # Test the screenshot function
    print("Testing screenshot capture...")
    screenshot = take_heatmap_screenshot()
    if screenshot:
        with open("test_screenshot.png", "wb") as f:
            f.write(screenshot)
        print("Test screenshot saved to test_screenshot.png")
    else:
        print("Failed to capture test screenshot")
