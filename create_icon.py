"""Script to create a simple icon for the system tray."""

from PIL import Image, ImageDraw

def create_icon():
    """Create a simple chart/heatmap icon."""
    size = 256
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Draw a rounded rectangle background
    margin = 20
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=30,
        fill=(30, 30, 40, 255)
    )

    # Draw colorful bars representing a heatmap
    colors = [
        (220, 60, 60, 255),   # Red
        (255, 140, 0, 255),   # Orange
        (50, 180, 80, 255),   # Green
        (30, 200, 100, 255),  # Bright green
    ]

    bar_width = 35
    gap = 10
    start_x = 45
    base_y = size - 50

    bar_heights = [100, 70, 130, 90]

    for i, (height, color) in enumerate(zip(bar_heights, colors)):
        x = start_x + i * (bar_width + gap)
        draw.rectangle(
            [x, base_y - height, x + bar_width, base_y],
            fill=color
        )

    # Save as ICO with multiple sizes
    img.save('icon.ico', format='ICO', sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("Icon created: icon.ico")

    # Also save as PNG for reference
    img.save('icon.png', format='PNG')
    print("PNG version created: icon.png")

if __name__ == "__main__":
    create_icon()
