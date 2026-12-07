"""Embed the photographic dial plate into the card as a base64 WebP.

Run once; re-run after regenerating preview/plate.webp. Keeps the card a
single file (no /local asset, no HACS install step).
"""
import base64
import pathlib
import re

root = pathlib.Path('/home/circe/wizard-clock-card')
card_path = root / 'wizard-clock-card.js'
plate_path = root / 'preview' / 'plate.webp'

src = card_path.read_text(encoding='utf-8')
data = base64.b64encode(plate_path.read_bytes()).decode('ascii')
print('plate base64:', len(data) // 1024, 'KB')

declaration = 'const COTTAGE_PLATE = "data:image/webp;base64,%s";' % data
pattern = re.compile(r'const COTTAGE_PLATE = "[^"]*";')
if pattern.search(src):
    src = pattern.sub(declaration, src, count=1)
    print('replaced existing plate')
else:
    anchor = 'const GOTHIC_METALS = {'
    assert src.count(anchor) == 1
    block = (
        '// Photographic dial face, baked into the file so the card stays a\n'
        '// single installable module. 768px WebP, downscaled to the card width.\n'
        + declaration + '\n'
        'let COTTAGE_PLATE_IMAGE = null;\n'
        'let COTTAGE_PLATE_FAILED = false;\n\n'
        'function cottagePlate(card) {\n'
        '  if (COTTAGE_PLATE_FAILED) return null;\n'
        '  if (!COTTAGE_PLATE_IMAGE) {\n'
        '    const image = new Image();\n'
        '    COTTAGE_PLATE_IMAGE = image;\n'
        '    const redraw = () => {\n'
        '      if (card && !card._disconnected && !card.lastframe) {\n'
        '        card.lastframe = requestAnimationFrame(() => card.drawClock());\n'
        '      }\n'
        '    };\n'
        '    image.onload = redraw;\n'
        '    image.onerror = () => { COTTAGE_PLATE_FAILED = true; redraw(); };\n'
        '    image.src = COTTAGE_PLATE;\n'
        '  }\n'
        '  const image = COTTAGE_PLATE_IMAGE;\n'
        '  return image.complete && image.naturalWidth ? image : null;\n'
        '}\n\n'
    )
    src = src.replace(anchor, block + anchor, 1)
    print('inserted plate block')

open(card_path, 'w', encoding='utf-8').write(src)
print('card bytes:', card_path.stat().st_size)
