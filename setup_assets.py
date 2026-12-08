"""Download the Afghanistan presentation's source assets. JPEG/WebP photos
returned by Figma are converted to PNG so existing website paths stay intact.
Requires Pillow for format conversion: python -m pip install pillow
"""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
import json
import sys
import time

ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'assets'

# Original Figma photo fills, confirmed to be JPEG. Fresh temporary URLs are
# fallbacks for the existing manifest; do not publish this setup script.
RAW_PHOTOS = {
    'plains.png': 'https://www.figma.com/api/mcp/asset/5c5307bf-6172-4200-9326-a1ec1749bbbb',
    'desert.png': 'https://www.figma.com/api/mcp/asset/450250a0-e07e-470d-8c91-4ff2e2a2635f',
    'winter.png': 'https://www.figma.com/api/mcp/asset/c135c47e-6482-4513-b732-3b7a7976c8a6',
    'summer.png': 'https://www.figma.com/api/mcp/asset/5abd6a12-82aa-495d-a111-30400474876f',
    'helmand.png': 'https://www.figma.com/api/mcp/asset/ab27e858-0f61-48a3-b9b5-fef9d1e8021f',
    'amu-darya.png': 'https://www.figma.com/api/mcp/asset/8e266255-42d9-47da-823a-f72149a8cd8b',
    'kabul-river.png': 'https://www.figma.com/api/mcp/asset/b303267e-b3db-471a-a6be-85843a686d50',
    'harirud.png': 'https://www.figma.com/api/mcp/asset/c9b07661-6372-4a3b-ba4b-5ffb5ef24bb2',
    'helmand-panorama.png': 'https://www.figma.com/api/mcp/asset/3328258e-565d-4ca6-916e-3cf8f90e4cd6',
    'salang-pass.png': 'https://www.figma.com/api/mcp/asset/4229b20b-ce53-4adb-92b7-ade30bb133e3',
}


def raster_format(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'PNG'
    if data.startswith(b'\xff\xd8\xff'):
        return 'JPEG'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'WEBP'
    if data.startswith((b'GIF87a', b'GIF89a')):
        return 'GIF'
    if data.startswith(b'BM'):
        return 'BMP'
    return None


def valid(name, data):
    suffix = Path(name).suffix.lower()
    head = data[:8192].lower()
    if suffix == '.png':
        return raster_format(data) == 'PNG'
    if suffix == '.svg':
        return b'<svg' in head and b'<html' not in head
    if suffix == '.ttf':
        return data.startswith((b'\x00\x01\x00\x00', b'OTTO', b'true'))
    return len(data) > 20 and b'<html' not in head and not data.lstrip().startswith((b'{', b'['))


def normalize(name, data, content_type='unknown'):
    if valid(name, data):
        return data, None
    fmt = raster_format(data)
    if Path(name).suffix.lower() == '.png' and fmt:
        try:
            from PIL import Image, ImageOps
        except ImportError as exc:
            raise RuntimeError('Pillow is required: run python -m pip install pillow') from exc
        with Image.open(BytesIO(data)) as img:
            img.load()
            # Preserve EXIF orientation and color profile where available.
            img = ImageOps.exif_transpose(img)
            profile = img.info.get('icc_profile')
            mode = 'RGBA' if 'A' in img.getbands() or 'transparency' in img.info else 'RGB'
            img = img.convert(mode)
            output = BytesIO()
            opts = {'icc_profile': profile} if profile else {}
            img.save(output, format='PNG', compress_level=3, **opts)
            return output.getvalue(), f'{fmt} -> PNG'
    if b'<html' in data[:8192].lower() or b'<!doctype html' in data[:8192].lower():
        description = 'HTML page (possible login or expired link)'
    elif data.lstrip().startswith((b'{', b'[')):
        description = 'JSON response (possible API error)'
    else:
        description = fmt or 'unrecognized data'
    raise ValueError(f'Expected {Path(name).suffix} but received {description}; Content-Type: {content_type}; {len(data):,} bytes')


def save_asset(out, data):
    temp = out.with_suffix(out.suffix + '.part')
    temp.write_bytes(data)
    temp.replace(out)


def download(item):
    name, info = item
    out = DEST / name
    if out.exists():
        local = out.read_bytes()
        if valid(name, local):
            return name, True, 'already present'
        if Path(name).suffix.lower() == '.png' and raster_format(local):
            try:
                data, converted = normalize(name, local, 'local file')
                save_asset(out, data)
                return name, True, f'{converted}; {len(data):,} bytes (local conversion)'
            except Exception as exc:
                return name, False, str(exc)
    urls = [info['url']]
    if name in RAW_PHOTOS and RAW_PHOTOS[name] not in urls:
        urls.append(RAW_PHOTOS[name])
    errors = []
    for url in urls:
        for attempt in range(2):
            try:
                req = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': '*/*'})
                with urlopen(req, timeout=40) as response:
                    ctype = response.headers.get('Content-Type', 'unknown')
                    data = response.read()
                data, converted = normalize(name, data, ctype)
                save_asset(out, data)
                detail = f'{len(data):,} bytes'
                if converted:
                    detail = f'{converted}; {detail}'
                return name, True, detail
            except Exception as exc:
                reason = str(exc)
                if 'Pillow is required' in reason:
                    return name, False, reason
                if attempt == 0:
                    time.sleep(0.5)
        errors.append(reason)
    return name, False, ' | '.join(dict.fromkeys(errors))


def main():
    manifest_path = ROOT / 'asset-manifest.json'
    if not manifest_path.is_file():
        print('Place setup_assets.py in the original Afghanistan-Website folder, alongside asset-manifest.json.')
        return 1
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    DEST.mkdir(exist_ok=True)
    print('Afghanistan presentation - downloading source assets (format-aware)...')
    failed = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, ok, detail in pool.map(download, manifest.items()):
            print(('OK   ' if ok else 'FAIL ') + name + ' - ' + detail, flush=True)
            if not ok and not manifest[name].get('optional'):
                failed.append(name)
    if failed:
        print('\nRequired assets still missing:')
        for name in failed:
            print(f' - {name} (Figma node {manifest[name].get("node", "unknown")})')
        print('If a link returns HTML or JSON, the temporary Figma link may need to be refreshed.')
        return 1
    print('\nAll required source images are ready. Open index.html in Chrome or Edge.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
