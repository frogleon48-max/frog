"""Derive platform icons from frog.png (build dependency: Pillow)."""

from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]


def main():
    assets = ROOT / 'assets'
    assets.mkdir(exist_ok=True)
    with Image.open(ROOT / 'frog.png') as original:
        image = ImageOps.contain(original.convert('RGBA'), (960, 960))
        canvas = Image.new('RGBA', (1024, 1024))
        canvas.alpha_composite(image, ((1024-image.width)//2, (1024-image.height)//2))
    canvas.save(assets / 'frog.icns')
    canvas.save(assets / 'frog.ico', sizes=[(16,16), (32,32), (48,48), (64,64), (128,128), (256,256)])
    icons = ROOT / 'editor/vscode/icons'
    icons.mkdir(exist_ok=True)
    small = canvas.resize((256, 256), Image.Resampling.LANCZOS)
    small.save(icons / 'frog.png')
    small.save(assets / 'frog.png')


if __name__ == '__main__':
    main()
