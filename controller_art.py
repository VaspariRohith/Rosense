"""Optional Sony product imagery, cached locally and never redistributed in Git.

The selected finish is a visual preference, not a detected hardware property.
"""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.artwork'
PREFERENCE = ROOT / '.appearance.json'
FINISHES = {
    'Chroma Pearl': ('ChromaPearl', 'e4de4249ace844463eeff87d4e43339fd8f7a79fae50a35601a6b47081b89100'),
    'Classic White': ('White', 'fd6e6cac9b1ee75cf6391d15fd32eed2440fb1969baff2120cb5a6f92222f6bc'),
    'Midnight Black': ('MidnightBlack', '2d1d0cfed1b53832b2adcbc85205ef484849342fbc07ad1581cd849bce4f9261'),
}


def selected_finish():
    try:
        finish = json.loads(PREFERENCE.read_text(encoding='utf-8')).get('finish')
        if finish in FINISHES:
            return finish
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    return 'Chroma Pearl'


def save_finish(finish):
    if finish not in FINISHES:
        raise ValueError('Unknown controller finish')
    temporary = PREFERENCE.with_suffix('.tmp')
    temporary.write_text(json.dumps({'finish': finish}, indent=2), encoding='utf-8')
    temporary.replace(PREFERENCE)


def artwork_path(finish):
    return CACHE / (FINISHES[finish][0] + '.png')


def load_photo(finish):
    """No network access during GUI startup, input polling or finish selection."""
    try:
        from PIL import Image
        with Image.open(artwork_path(finish)) as source:
            image = source.convert('RGBA')
            # Remove transparent staging margins, retaining the complete controller.
            return image.crop(image.getbbox())
    except (ImportError, OSError, ValueError):
        return None


def download_artwork():
    CACHE.mkdir(exist_ok=True)
    for finish, (asset, digest) in FINISHES.items():
        destination = artwork_path(finish)
        if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest() == digest:
            continue
        url = ('https://gmedia.playstation.com/is/image/SIEPDC/'
               f'DualsenseController-{asset}01-16x9-01-28feb26$en?fmt=png-alpha&wid=1100')
        with urlopen(url, timeout=20) as response:
            data = response.read(3_000_001)
        if len(data) > 3_000_000 or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'{finish} reference image changed; using the built-in illustration.')
        temporary = destination.with_suffix('.tmp')
        temporary.write_bytes(data)
        temporary.replace(destination)


if __name__ == '__main__':
    try:
        download_artwork()
        print('Sony controller photos cached locally. Copyright Sony Interactive Entertainment.')
    except (OSError, ValueError) as error:
        print(f'Optional artwork unavailable: {error}')
        print('The built-in controller illustration remains available offline.')
