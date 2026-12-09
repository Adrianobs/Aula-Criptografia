"""Gera a imagem procedimental local usada no laboratório."""
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    width, height = 440, 264
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        draw.line((0, y, width, y), fill=(20 + y // 2, 78 + y // 2, 103 + y // 3))
    draw.ellipse((301, 42, 369, 110), fill=(251, 207, 135))
    draw.polygon([(0, 167), (105, 74), (246, 184), (343, 103), (440, 157), (440, 264), (0, 264)],
                 fill=(49, 105, 118))
    draw.polygon([(0, 199), (144, 125), (270, 210), (440, 137), (440, 264), (0, 264)],
                 fill=(31, 95, 85))
    draw.polygon([(0, 229), (100, 192), (200, 215), (325, 173), (440, 207), (440, 264), (0, 264)],
                 fill=(27, 69, 67))
    image.save(Path(__file__).with_name("paisagem.png"))


if __name__ == "__main__":
    main()
