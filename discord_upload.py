"""Discord webhook integration for uploading screenshots."""

import requests
from datetime import datetime
import pytz
import time

MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds

def upload_to_discord(webhook_url, screenshot_bytes, timestamp=None):
    """
    Upload a screenshot to Discord via webhook.

    Args:
        webhook_url: Discord webhook URL
        screenshot_bytes: Screenshot as PNG bytes
        timestamp: Optional datetime object, defaults to now

    Returns:
        bool: True if upload succeeded, False otherwise
    """
    if not webhook_url:
        print("Error: No webhook URL configured")
        return False

    if not screenshot_bytes:
        print("Error: No screenshot data to upload")
        return False

    # Format timestamp
    if timestamp is None:
        timestamp = datetime.now(pytz.timezone('US/Eastern'))

    # Windows doesn't support %-d and %-I, use alternative
    try:
        timestamp_str = timestamp.strftime("%b %-d, %Y at %-I:%M %p EST")
    except ValueError:
        # Fallback for Windows
        timestamp_str = timestamp.strftime("%b %d, %Y at %I:%M %p EST").replace(" 0", " ")

    # Prepare the message content
    content = f"**Hourly S&P 500 Heatmap**\n:calendar: {timestamp_str}"

    # Prepare the multipart form data
    files = {
        'file': ('heatmap.png', screenshot_bytes, 'image/png')
    }
    data = {
        'content': content
    }

    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            print(f"Uploading to Discord (attempt {attempt}/{MAX_RETRIES})...")
            response = requests.post(
                webhook_url,
                data=data,
                files=files,
                timeout=30
            )

            if response.status_code in [200, 204]:
                print("Successfully uploaded to Discord!")
                return True
            elif response.status_code == 429:
                # Rate limited
                retry_after = response.json().get('retry_after', 5)
                print(f"Rate limited, waiting {retry_after} seconds...")
                time.sleep(retry_after)
            else:
                last_error = f"HTTP {response.status_code}: {response.text}"
                print(f"Upload failed: {last_error}")

        except requests.exceptions.Timeout:
            last_error = "Request timed out"
            print(f"Upload attempt {attempt} timed out")
        except requests.exceptions.RequestException as e:
            last_error = str(e)
            print(f"Upload attempt {attempt} failed: {e}")

        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY)

    print(f"Failed to upload to Discord after {MAX_RETRIES} attempts. Last error: {last_error}")
    return False

if __name__ == "__main__":
    # Test the upload function with a dummy image
    print("Testing Discord upload...")
    print("Note: You need to configure the webhook URL first")

    from config import get_webhook_url
    webhook = get_webhook_url()

    if webhook:
        # Create a simple test image
        from PIL import Image
        import io

        img = Image.new('RGB', (100, 100), color='blue')
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        test_bytes = buffer.getvalue()

        success = upload_to_discord(webhook, test_bytes)
        print(f"Test upload {'succeeded' if success else 'failed'}")
    else:
        print("No webhook URL configured")
