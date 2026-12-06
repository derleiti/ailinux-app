#!/usr/bin/env python3
"""Generate platform icons from the approved AILinux neon master (Pillow)."""
from pathlib import Path
import base64
import io
import json
from PIL import Image, ImageCms

ROOT = Path(__file__).resolve().parents[1] / 'apps/helper'
ASSETS = ROOT / 'assets'
RES = ROOT / 'apps/android/app/src/main/res'
SOURCE = ASSETS / 'brand/ailinux-neon-original.webp'
with Image.open(SOURCE) as src:
    if src.info.get('icc_profile'):
        master = ImageCms.profileToProfile(src, ImageCms.ImageCmsProfile(io.BytesIO(src.info['icc_profile'])), ImageCms.createProfile('sRGB'), outputMode='RGB')
    else:
        master = src.convert('RGB')
assert master.width == master.height

def export(path, size):
    master.resize((size, size), Image.Resampling.LANCZOS).save(path, optimize=True)

export(ASSETS / 'brand/ailinux-helper-master.png', 1024)
for path in sorted((ASSETS / 'icons/png').glob('icon-*.png')):
    export(path, int(path.stem.split('-')[-1]))
for name, size in [('ailinux-app.png',512),('icon.png',512),('ailinux-app-macos-1024.png',1024),('icon-macos-1024.png',1024)]:
    export(ASSETS / 'desktop' / name, size)
for name in ['ailinux-app.ico','icon.ico']:
    master.resize((256,256), Image.Resampling.LANCZOS).save(ASSETS / 'desktop' / name, sizes=[(n,n) for n in (16,24,32,48,64,128,256)])
# Self-contained SVG wrapper preserves the approved raster artwork, not a tracing.
buf = io.BytesIO()
master.resize((512,512), Image.Resampling.LANCZOS).save(buf, format='PNG', optimize=True)
encoded = base64.b64encode(buf.getvalue()).decode('ascii')
svg = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 512 512"><image width="512" height="512" xlink:href="data:image/png;base64,' + encoded + '"/></svg>\n'
for path in [ASSETS/'brand/ailinux-helper-base.svg', ASSETS/'desktop/ailinux-app.svg']:
    path.write_text(svg, encoding='utf-8')
for folder, size in [('mdpi',48),('hdpi',72),('xhdpi',96),('xxhdpi',144),('xxxhdpi',192)]:
    for name in ['ic_launcher.png','ic_launcher_round.png']:
        export(RES / f'mipmap-{folder}' / name, size)
# Adaptive layer: 66/108 safe-zone diameter, leaving room for launcher masks.
canvas = Image.new('RGB',(432,432),master.getpixel((0,0)))
art = master.resize((264,264),Image.Resampling.LANCZOS)
canvas.paste(art,(84,84))
(RES/'drawable-nodpi').mkdir(exist_ok=True)
canvas.save(RES/'drawable-nodpi/ailinux_launcher_art.png',optimize=True)
(RES/'drawable/ic_launcher_foreground.xml').write_text('<bitmap xmlns:android="http://schemas.android.com/apk/res/android" android:src="@drawable/ailinux_launcher_art" android:gravity="fill"/>\n',encoding='utf-8')
(RES/'values/colors.xml').write_text('<resources><color name="helper_icon_background">#%02X%02X%02X</color></resources>\n' % master.getpixel((0,0)),encoding='utf-8')
ios = ASSETS/'ios/AppIcon.appiconset'
for item in json.loads((ios/'Contents.json').read_text())['images']:
    size = int(float(item['size'].split('x')[0])*int(item['scale'][0]))
    export(ios/item['filename'],size)
