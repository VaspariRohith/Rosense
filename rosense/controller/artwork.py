"""Optional controller product artwork, cached locally and never redistributed in Git.

The selected finish is a visual preference, not a detected hardware property.
"""
from rosense.paths import PROJECT_ROOT

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

ROOT = PROJECT_ROOT
CACHE = ROOT / '.artwork'
PREFERENCE = ROOT / '.appearance.json'
FINISHES = {entry['name']: entry for entry in
            json.loads((Path(__file__).with_name('catalog.json')).read_text(encoding='utf-8'))}
MODELS = {'dualsense': 'DualSense', 'edge': 'DualSense Edge'}


def finishes_for(model):
    return [name for name, entry in FINISHES.items() if entry['model'] == model]


def preferences():
    try:
        saved = json.loads(PREFERENCE.read_text(encoding='utf-8'))
        return saved if isinstance(saved, dict) else {}
    except (OSError, ValueError):
        return {}


def selected_finish(model='dualsense'):
    saved = preferences()
    by_model = saved.get('finishes', {})
    finish = by_model.get(model) if isinstance(by_model, dict) else None
    # Migrate the original three-finish preference without losing the user's choice.
    if finish is None and model == 'dualsense':
        finish = saved.get('finish')
    if isinstance(finish, str) and finish in finishes_for(model):
        return finish
    return 'Edge · Classic White' if model == 'edge' else 'Chroma Pearl'


def save_finish(finish):
    if finish not in FINISHES:
        raise ValueError('Unknown controller finish')
    saved = preferences()
    previous = saved.get('finishes', {})
    by_model = dict(previous) if isinstance(previous, dict) else {}
    legacy = saved.get('finish')
    if isinstance(legacy, str) and legacy in finishes_for('dualsense'):
        by_model.setdefault('dualsense', legacy)
    by_model[FINISHES[finish]['model']] = finish
    temporary = PREFERENCE.with_suffix('.tmp')
    temporary.write_text(json.dumps({'finishes': by_model}, indent=2), encoding='utf-8')
    temporary.replace(PREFERENCE)


def artwork_path(finish):
    return CACHE / (FINISHES[finish]['asset'] + '.png')


def prepared_path(finish):
    entry = FINISHES[finish]
    revision = hashlib.sha256(json.dumps({'sha256':entry['sha256'],
        'crop':entry.get('crop'), 'clip':entry.get('clip'),
        'version':3}, sort_keys=True).encode()).hexdigest()[:12]
    return CACHE / (entry['asset'] + '-controller-' + revision + '.png')


def prepare_controller(source, entry):
    """Normalize verified front product art; never show a scene or separate diagram.

    Reviewed silhouette paths remove studio backdrops and other objects while
    preserving all pixels inside the controller, including white shell details.
    """
    from PIL import Image, ImageChops, ImageDraw
    image = source.convert('RGBA')
    crop = entry.get('crop')
    if crop:
        image = image.crop(tuple(round(value*(image.width if i%2==0 else image.height))
                                 for i,value in enumerate(crop)))
    if entry.get('clip'):
        clip = entry['clip']
        if isinstance(clip,str):
            clip = [tuple(map(float,pair.split(','))) for pair in clip.split()]
        keep = Image.new('L',image.size)
        ImageDraw.Draw(keep).polygon([(round(x*image.width),round(y*image.height))
                                     for x,y in clip],fill=255)
        image.putalpha(ImageChops.multiply(image.getchannel('A'),keep))
    bounds = image.getbbox()
    if bounds is None:
        raise ValueError('Controller artwork is empty')
    image = image.crop(bounds)
    if image.getchannel('A').getextrema()[0] == 255:
        raise ValueError('Controller artwork must be an isolated cutout, not a scene')
    return image


@lru_cache(maxsize=50)
def load_photo(finish):
    """Offline, prepared product cutouts. Cached for instant finish changes."""
    try:
        from PIL import Image
        entry = FINISHES[finish]
        if entry.get('layout','front') != 'front':
            return None
        cached = prepared_path(finish)
        if cached.exists():
            with Image.open(cached) as image:
                return image.convert('RGBA')
        with Image.open(artwork_path(finish)) as source:
            image = prepare_controller(source,entry)
        try:
            temporary = cached.with_suffix('.tmp')
            image.save(temporary,format='PNG')
            temporary.replace(cached)
        except OSError:
            pass  # Read-only installations can still render an in-memory cutout.
        return image
    except (ImportError, OSError, ValueError):
        return None


def download_artwork(workers=4):
    """Fetch independently so a retired asset cannot block the rest of the gallery."""
    CACHE.mkdir(exist_ok=True)

    def download(finish):
        entry = FINISHES[finish]
        digest = entry['sha256']
        destination = artwork_path(finish)
        if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest() == digest:
            return
        request = Request(entry['url'], headers={
            'User-Agent':'Mozilla/5.0 (compatible; RoSense/0.1; +https://github.com/VaspariRohith/Rosense)'})
        with urlopen(request, timeout=20) as response:
            data = response.read(3_000_001)
        if len(data) > 3_000_000 or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'{finish} reference image changed; using the built-in illustration.')
        temporary = destination.with_suffix('.tmp')
        temporary.write_bytes(data)
        temporary.replace(destination)

    def attempt(finish):
        try:
            download(finish)
        except (OSError, ValueError) as error:
            return f'{finish}: {error}'
        return None

    with ThreadPoolExecutor(max_workers=workers) as pool:
        failures = dict(zip(FINISHES,pool.map(attempt,FINISHES)))
    errors = [error for error in failures.values() if error]
    load_photo.cache_clear()
    for finish in FINISHES:
        if (not failures[finish] and load_photo(finish) is None
                and artwork_path(finish).exists()):
            errors.append(f'{finish}: no usable front controller cutout; using illustration')
    return errors


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(errors='replace')
    try:
        errors = download_artwork()
        for error in errors:
            print(f'Optional artwork unavailable: {error}')
        print(f'Controller reference images available: {len(FINISHES)-len(errors)}/{len(FINISHES)}.')
        print('Product images belong to their respective owners. Source credits are in ARTWORK.md.')
    except (OSError, ValueError) as error:
        print(f'Optional artwork unavailable: {error}')
        print('The built-in controller illustration remains available offline.')
