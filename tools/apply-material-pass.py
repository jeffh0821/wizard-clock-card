import re, sys

path = '/home/circe/wizard-clock-card/wizard-clock-card.js'
src = open(path, encoding='utf-8').read()

def replace_function(source, name, new_body):
    start = source.index('function %s(' % name)
    # find the closing brace of this top-level function
    i = source.index('{', start)
    depth = 0
    while True:
        ch = source[i]
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                break
        i += 1
    end = i + 1
    return source[:start] + new_body.rstrip('\n') + source[end:]

HELPERS = r'''
// Cached value noise. One 256px tile is reused for parchment fibre, metal
// tarnish and grain, so the card still ships as a single file with no assets.
let COTTAGE_NOISE_TILE = null;
function cottageNoiseTile() {
  if (COTTAGE_NOISE_TILE) return COTTAGE_NOISE_TILE;
  const size = 256;
  const tile = document.createElement('canvas');
  tile.width = tile.height = size;
  const tileCtx = tile.getContext('2d');
  const fields = [];
  // Three octaves of blurred random noise, summed like a fractal.
  let seed = 1337;
  const rand = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
  for (const cell of [32, 16, 8]) {
    const grid = new Float32Array(cell * cell);
    for (let i = 0; i < grid.length; i++) grid[i] = rand();
    const up = new Float32Array(size * size);
    for (let y = 0; y < size; y++) {
      const gy = y / size * cell;
      const y0 = Math.floor(gy) % cell, y1 = (y0 + 1) % cell, fy = gy - Math.floor(gy);
      const sy = fy * fy * (3 - 2 * fy);
      for (let x = 0; x < size; x++) {
        const gx = x / size * cell;
        const x0 = Math.floor(gx) % cell, x1 = (x0 + 1) % cell, fx = gx - Math.floor(gx);
        const sx = fx * fx * (3 - 2 * fx);
        const a = grid[y0 * cell + x0], b = grid[y0 * cell + x1];
        const c = grid[y1 * cell + x0], d = grid[y1 * cell + x1];
        up[y * size + x] = (a + (b - a) * sx) + ((c + (d - c) * sx) - (a + (b - a) * sx)) * sy;
      }
    }
    fields.push(up);
  }
  const image = tileCtx.createImageData(size, size);
  for (let i = 0; i < size * size; i++) {
    let v = fields[0][i] * 0.5 + fields[1][i] * 0.3 + fields[2][i] * 0.2;
    v = Math.max(0, Math.min(1, (v - 0.5) * 1.9 + 0.5));
    const level = Math.round(v * 255);
    image.data[i * 4] = level;
    image.data[i * 4 + 1] = level;
    image.data[i * 4 + 2] = level;
    image.data[i * 4 + 3] = 255;
  }
  tileCtx.putImageData(image, 0, 0);
  COTTAGE_NOISE_TILE = tile;
  return tile;
}

function cottageTexture(ctx, radius, mode, alpha) {
  const tile = cottageNoiseTile();
  const pattern = ctx.createPattern(tile, 'repeat');
  if (!pattern) return;
  const previous = ctx.globalCompositeOperation;
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.globalCompositeOperation = mode;
  // Scale the tile so the grain reads at the same size whatever the card width.
  const scale = Math.max(0.35, Math.min(2.2, radius / 225));
  if (pattern.setTransform) {
    pattern.setTransform(new DOMMatrix([scale, 0, 0, scale, 0, 0]));
  }
  ctx.fillStyle = pattern;
  ctx.fillRect(-radius, -radius, radius * 2, radius * 2);
  ctx.restore();
  ctx.globalCompositeOperation = previous;
}
'''

src = src.replace('const GOTHIC_METALS = {', HELPERS.strip('\n') + '\n\nconst GOTHIC_METALS = {', 1)

DIAL = r'''function cottageDial(ctx, radius, pal, zoneCount) {
  ctx.save();
  ctx.shadowColor = null;
  ctx.shadowBlur = 0;
  ctx.shadowOffsetX = 0;
  ctx.shadowOffsetY = 0;

  ctx.beginPath();
  ctx.arc(0, 0, radius, 0, 2 * Math.PI);
  const paper = ctx.createRadialGradient(-radius * .28, -radius * .36, radius * .04, 0, 0, radius);
  paper.addColorStop(0, '#f3e6c6');
  paper.addColorStop(.45, pal.parchment);
  paper.addColorStop(.82, '#ddc59b');
  paper.addColorStop(1, '#c9ae83');
  ctx.fillStyle = paper;
  ctx.fill();

  // Everything textural stays inside the rim.
  ctx.save();
  ctx.clip();

  // Age: warm blotches, then fibre grain, then a cool shadow at the edge.
  let seed = 7919;
  const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
  ctx.globalAlpha = .10;
  for (let i = 0; i < 42; i++) {
    const a = rnd() * Math.PI * 2, d = Math.sqrt(rnd()) * radius * .94;
    const r = radius * (.03 + rnd() * .07);
    const stain = ctx.createRadialGradient(Math.cos(a) * d, Math.sin(a) * d, 0,
      Math.cos(a) * d, Math.sin(a) * d, r);
    const warm = rnd() > .5;
    stain.addColorStop(0, warm ? 'rgba(150,112,58,.55)' : 'rgba(96,124,86,.35)');
    stain.addColorStop(1, 'rgba(150,112,58,0)');
    ctx.fillStyle = stain;
    ctx.beginPath();
    ctx.arc(Math.cos(a) * d, Math.sin(a) * d, r, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 1;

  // Fine fibres, faintly directional, like laid paper.
  ctx.globalAlpha = .05;
  ctx.strokeStyle = '#6b4f2c';
  for (let i = 0; i < 90; i++) {
    const a = rnd() * Math.PI * 2, d = Math.sqrt(rnd()) * radius;
    const x = Math.cos(a) * d, y = Math.sin(a) * d;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + (rnd() - .5) * radius * .05, y + (rnd() - .5) * radius * .05);
    ctx.lineWidth = .5 + rnd();
    ctx.stroke();
  }
  ctx.globalAlpha = 1;

  cottageTexture(ctx, radius, 'soft-light', .55);
  cottageTexture(ctx, radius, 'multiply', .12);

  const vignette = ctx.createRadialGradient(0, 0, radius * .42, 0, 0, radius);
  vignette.addColorStop(0, 'rgba(90,62,30,0)');
  vignette.addColorStop(.72, 'rgba(84,56,26,.10)');
  vignette.addColorStop(1, 'rgba(58,38,16,.42)');
  ctx.fillStyle = vignette;
  ctx.fillRect(-radius, -radius, radius * 2, radius * 2);

  const n = zoneCount || 0;
  for (let i = 0; i < n; i += 2) cottageSprig(ctx, radius, (i + .5) * Math.PI * 2 / n);

  cottageRosette(ctx, radius);

  // Rim: a painted band that catches light on its inner edge and sits in
  // shadow where it meets the paper.
  ctx.beginPath();
  ctx.arc(0, 0, radius - radius * .0225, 0, Math.PI * 2);
  ctx.lineWidth = radius * .045;
  const rimPaint = ctx.createLinearGradient(-radius, -radius, radius, radius);
  rimPaint.addColorStop(0, '#4a6440');
  rimPaint.addColorStop(.35, pal.rim);
  rimPaint.addColorStop(.62, '#243020');
  rimPaint.addColorStop(1, '#3c5236');
  ctx.strokeStyle = rimPaint;
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(0, 0, radius - radius * .0455, 0, Math.PI * 2);
  ctx.lineWidth = Math.max(1.2, radius * .010);
  ctx.strokeStyle = 'rgba(255,255,240,.22)';
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(0, 0, radius - radius * .0035, 0, Math.PI * 2);
  ctx.lineWidth = Math.max(1, radius * .008);
  ctx.strokeStyle = 'rgba(20,16,10,.45)';
  ctx.stroke();

  // Worn brass band inside the paint.
  ctx.beginPath();
  ctx.arc(0, 0, radius - radius * .052, 0, Math.PI * 2);
  const brass = ctx.createLinearGradient(-radius, -radius, radius, radius);
  brass.addColorStop(0, '#f0d9a4');
  brass.addColorStop(.3, pal.brass);
  brass.addColorStop(.55, '#4d3a1c');
  brass.addColorStop(.8, '#a5854e');
  brass.addColorStop(1, '#3a2a13');
  ctx.lineWidth = Math.max(1.4, radius * .014);
  ctx.strokeStyle = brass;
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(0, 0, radius - radius * .059, 0, Math.PI * 2);
  ctx.lineWidth = Math.max(1, radius * .006);
  ctx.strokeStyle = 'rgba(40,28,12,.55)';
  ctx.stroke();

  cottageTexture(ctx, radius, 'overlay', .10);
  ctx.restore();
  ctx.restore();
}'''

src = replace_function(src, 'cottageDial', DIAL)

HAND = r'''function gothicHand(ctx, pos, length, width, badgeRadius, metalKey) {
  ctx.save();
  ctx.rotate(pos);
  const br = badgeRadius || width * .8;
  const s = Math.max(length * .42, length - br * .84);
  const h = width * .56;
  const k = Math.max(0.85, Math.min(1.6, width / 16));
  const y = t => -s * t;
  const colours = GOTHIC_METALS[metalKey] || GOTHIC_METALS.steel;

  const silhouette = () => {
    ctx.beginPath();
    gothicContour(ctx, h, s, br, length);
    gothicCutouts(ctx, h, s);
  };

  // 1. Cast shadow: a tight dark core plus a wide soft plume, so the hand reads
  // as floating just above the paper.
  ctx.save();
  ctx.shadowColor = 'rgba(26,16,8,.42)';
  ctx.shadowBlur = 14;
  ctx.shadowOffsetX = 4;
  ctx.shadowOffsetY = 7;
  silhouette();
  ctx.fillStyle = 'rgba(0,0,0,.001)';
  ctx.fill('evenodd');
  ctx.restore();

  // 2. Body.
  ctx.save();
  silhouette();
  ctx.shadowColor = 'rgba(20,13,7,.55)';
  ctx.shadowBlur = 5;
  ctx.shadowOffsetX = 2;
  ctx.shadowOffsetY = 3;
  const base = ctx.createLinearGradient(-h, 0, h, 0);
  [0, .15, .34, .5, .68, 1].forEach((p, i) => base.addColorStop(p, colours[i]));
  ctx.fillStyle = base;
  ctx.fill('evenodd');
  ctx.restore();

  // 3. Surface: everything below is clipped to the metal.
  ctx.save();
  silhouette();
  ctx.clip('evenodd');

  // Brushed forging marks running along the hand.
  ctx.globalAlpha = .10;
  for (let i = -6; i <= 6; i++) {
    const offset = (i / 6) * h;
    ctx.beginPath();
    ctx.moveTo(offset, 0);
    ctx.quadraticCurveTo(offset * 1.35, -s * .55, offset * .55, -s * .99);
    ctx.lineWidth = .6 + Math.abs(i) * .12;
    ctx.strokeStyle = i % 2 ? 'rgba(255,248,232,.9)' : 'rgba(24,18,12,.9)';
    ctx.stroke();
  }
  ctx.globalAlpha = 1;

  // Chiseled facets either side of the spine.
  const lit = ctx.createLinearGradient(-h, 0, 0, 0);
  lit.addColorStop(0, 'rgba(248,244,234,.06)');
  lit.addColorStop(.55, 'rgba(238,230,214,.26)');
  lit.addColorStop(1, 'rgba(255,252,244,.56)');
  ctx.fillStyle = lit;
  ctx.fillRect(-h * 1.1, -length, h * 1.1, length);
  const shade = ctx.createLinearGradient(0, 0, h, 0);
  shade.addColorStop(0, 'rgba(12,10,8,.62)');
  shade.addColorStop(.55, 'rgba(22,18,15,.34)');
  shade.addColorStop(1, 'rgba(14,11,9,.10)');
  ctx.fillStyle = shade;
  ctx.fillRect(0, -length, h * 1.1, length);

  // Tarnish: cool green-grey blooms densest near the hub, thinning outward.
  ctx.globalAlpha = .30;
  ctx.globalCompositeOperation = 'multiply';
  cottageTexture(ctx, width * 12, 'multiply', .30);
  ctx.globalCompositeOperation = 'source-over';
  ctx.globalAlpha = 1;

  // Spine ridge.
  ctx.beginPath();
  ctx.moveTo(-.7, y(.08));
  ctx.lineTo(-.7, -s * .96);
  ctx.strokeStyle = 'rgba(255,250,238,.80)';
  ctx.lineWidth = 1 * k;
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(.7, y(.08));
  ctx.lineTo(.7, -s * .96);
  ctx.strokeStyle = 'rgba(12,10,8,.85)';
  ctx.lineWidth = 1.05 * k;
  ctx.stroke();

  // Filigree: engraved curls, each drawn as a light bite followed by a dark
  // shadow one pixel away, which is what makes them read as cut into the metal.
  const curls = [
    [[-.16, .12], [-.52, .20], [-.86, .28]],
    [[-.16, .41], [-.40, .37], [-.56, .355]],
    [[-.16, .65], [-.42, .68], [-.62, .70]],
    [[-.16, .74], [-.34, .752], [-.43, .768]],
    [[-.12, .88], [-.30, .94], [-.55, .98]],
    [[.16, .12], [.52, .20], [.86, .28]],
    [[.16, .41], [.40, .37], [.56, .355]],
    [[.16, .65], [.42, .68], [.62, .70]],
    [[.16, .74], [.34, .752], [.43, .768]],
    [[.12, .88], [.30, .94], [.55, .98]]
  ];
  for (const [start, mid, end] of curls) {
    for (const [dx, dy, colour, widthScale] of [[0.7, 0.9, 'rgba(255,250,236,.55)', 1], [0, 0, 'rgba(14,11,8,.65)', .8]]) {
      ctx.beginPath();
      ctx.moveTo(start[0] * h + dx, y(start[1]) + dy);
      ctx.quadraticCurveTo(mid[0] * h + dx, y(mid[1]) + dy, end[0] * h + dx, y(end[1]) + dy);
      ctx.strokeStyle = colour;
      ctx.lineWidth = .85 * k * widthScale;
      ctx.stroke();
    }
  }

  // Ambient occlusion where the hand leaves the pivot.
  const hub = ctx.createLinearGradient(0, 0, -s * .22, 0);
  hub.addColorStop(0, 'rgba(10,8,6,.45)');
  hub.addColorStop(1, 'rgba(10,8,6,0)');
  ctx.fillStyle = hub;
  ctx.fillRect(-s * .22, -h * 2, s * .22, h * 4);

  // Contact darkening at the very tip, under the locket.
  const tip = ctx.createLinearGradient(0, -length, 0, -length + br * .5);
  tip.addColorStop(0, 'rgba(8,6,4,.5)');
  tip.addColorStop(1, 'rgba(8,6,4,0)');
  ctx.fillStyle = tip;
  ctx.fillRect(-h * 1.2, -length, h * 2.4, br * .5);

  cottageTexture(ctx, Math.max(width, 24), 'overlay', .16);
  ctx.restore();

  // 4. Edge treatment: bevel highlight on the lit side, dark line all round.
  ctx.save();
  silhouette();
  ctx.lineWidth = 1.2 * k;
  ctx.strokeStyle = '#181410eb';
  ctx.stroke();
  ctx.beginPath();
  gothicContour(ctx, h, s, br, length);
  ctx.lineWidth = .7 * k;
  ctx.strokeStyle = 'rgba(255,252,242,.42)';
  ctx.stroke();
  ctx.restore();
  ctx.restore();
}'''

src = replace_function(src, 'gothicHand', HAND)

LOCKET = r'''function cottageLocket(ctx, pos, length, br, raster, initials, font, onImageError) {
  ctx.save();
  ctx.translate(Math.sin(pos) * length, -Math.cos(pos) * length);

  // Contact shadow with a soft plume, then a hard dark core.
  ctx.shadowColor = 'rgba(26,16,8,.5)';
  ctx.shadowBlur = 9;
  ctx.shadowOffsetX = 2.5;
  ctx.shadowOffsetY = 4;
  ctx.beginPath();
  ctx.arc(0, 0, br + 1.2, 0, Math.PI * 2);
  ctx.lineWidth = 3.2;
  ctx.strokeStyle = '#221d18';
  ctx.stroke();
  ctx.shadowColor = 'transparent';

  if (raster) {
    try {
      ctx.save();
      ctx.beginPath();
      ctx.arc(0, 0, Math.max(0.5, br - .6), 0, Math.PI * 2);
      ctx.clip();
      const size = Math.min(raster.width, raster.height);
      ctx.drawImage(raster, (raster.width - size) / 2, (raster.height - size) / 2, size, size,
        -br, -br, 2 * br, 2 * br);
      // Photograph under glass: a highlight sweeping the upper left.
      const glass = ctx.createLinearGradient(-br, -br, br * .4, br * .6);
      glass.addColorStop(0, 'rgba(255,255,250,.22)');
      glass.addColorStop(.45, 'rgba(255,255,250,0)');
      glass.addColorStop(1, 'rgba(0,0,0,.12)');
      ctx.fillStyle = glass;
      ctx.fillRect(-br, -br, br * 2, br * 2);
      ctx.restore();
    } catch (_) {
      if (onImageError) onImageError();
      raster = null;
    }
  }

  if (!raster) {
    ctx.beginPath();
    ctx.arc(0, 0, Math.max(0.5, br - .6), 0, Math.PI * 2);
    const face = ctx.createRadialGradient(-br * .35, -br * .4, br * .08, 0, 0, br);
    face.addColorStop(0, '#6a5744');
    face.addColorStop(.45, '#3b3026');
    face.addColorStop(1, '#14100c');
    ctx.fillStyle = face;
    ctx.fill();
    ctx.font = monogramFontSize(br, initials) + 'px ' + font;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    // The letter is cut into the enamel: dark bite, then a lit lower edge.
    ctx.fillStyle = 'rgba(12,9,6,.85)';
    ctx.fillText(initials, 0.6, br * .04 + 0.9);
    ctx.fillStyle = '#f2e6cd';
    ctx.fillText(initials, 0, br * .04);
    ctx.fillStyle = 'rgba(255,250,238,.35)';
    ctx.fillText(initials, -0.5, br * .04 - 0.6);
  }

  // Ambient occlusion inside the rim, so the face sits down in its seat.
  ctx.beginPath();
  ctx.arc(0, 0, Math.max(0.5, br - .6), 0, Math.PI * 2);
  const seat = ctx.createRadialGradient(0, 0, br * .55, 0, 0, br);
  seat.addColorStop(0, 'rgba(0,0,0,0)');
  seat.addColorStop(1, 'rgba(0,0,0,.42)');
  ctx.fillStyle = seat;
  ctx.fill();

  // Stepped rim: bright bevel, dark inner lip, and a specular arc.
  const rim = ctx.createLinearGradient(-br, -br, br, br);
  rim.addColorStop(0, '#f4eee0');
  rim.addColorStop(.35, '#a9a193');
  rim.addColorStop(.62, '#4a443c');
  rim.addColorStop(1, '#2a2621');
  ctx.beginPath();
  ctx.arc(0, 0, br + .6, 0, Math.PI * 2);
  ctx.lineWidth = 1.9;
  ctx.strokeStyle = rim;
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, 0, Math.max(0, br - .9), 0, Math.PI * 2);
  ctx.lineWidth = .95;
  ctx.strokeStyle = '#1b1612cf';
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, 0, br + .9, Math.PI * 1.08, Math.PI * 1.52);
  ctx.lineWidth = .9;
  ctx.strokeStyle = 'rgba(255,253,244,.75)';
  ctx.stroke();
  ctx.restore();
}'''

src = replace_function(src, 'cottageLocket', LOCKET)

ROSETTE = r'''function cottageRosette(ctx, r) {
  ctx.save();
  ctx.globalAlpha = .92;
  const outer = r * .21, inner = r * .135;

  ctx.shadowColor = 'rgba(24,15,7,.5)';
  ctx.shadowBlur = 11;
  ctx.shadowOffsetX = 2.5;
  ctx.shadowOffsetY = 4;
  ctx.beginPath();
  for (let i = 0; i < 8; i++) {
    const a = i * Math.PI / 4, a1 = a - Math.PI / 8, a2 = a + Math.PI / 8;
    const x0 = Math.sin(a1) * inner, y0 = -Math.cos(a1) * inner;
    const xt = Math.sin(a) * outer, yt = -Math.cos(a) * outer;
    const x2 = Math.sin(a2) * inner, y2 = -Math.cos(a2) * inner;
    if (i === 0) ctx.moveTo(x0, y0);
    ctx.quadraticCurveTo(Math.sin(a - Math.PI / 15) * outer * .78, -Math.cos(a - Math.PI / 15) * outer * .78, xt, yt);
    ctx.quadraticCurveTo(Math.sin(a + Math.PI / 15) * outer * .78, -Math.cos(a + Math.PI / 15) * outer * .78, x2, y2);
  }
  ctx.closePath();
  for (let i = 0; i < 8; i++) {
    const a = i * Math.PI / 4;
    ctx.moveTo(Math.sin(a) * r * .068, -Math.cos(a) * r * .068);
    ctx.quadraticCurveTo(Math.sin(a - .14) * r * .122, -Math.cos(a - .14) * r * .122,
      Math.sin(a) * r * .168, -Math.cos(a) * r * .168);
    ctx.quadraticCurveTo(Math.sin(a + .14) * r * .122, -Math.cos(a + .14) * r * .122,
      Math.sin(a) * r * .068, -Math.cos(a) * r * .068);
    ctx.closePath();
  }
  const bronze = ctx.createRadialGradient(-outer * .35, -outer * .4, r * .02, 0, 0, outer);
  bronze.addColorStop(0, '#c8a86a');
  bronze.addColorStop(.35, '#8d6f42');
  bronze.addColorStop(.75, '#4d3a22');
  bronze.addColorStop(1, '#2a1f12');
  ctx.fillStyle = bronze;
  ctx.fill('evenodd');
  ctx.shadowColor = 'transparent';

  ctx.save();
  ctx.beginPath();
  for (let i = 0; i < 8; i++) {
    const a = i * Math.PI / 4, a1 = a - Math.PI / 8, a2 = a + Math.PI / 8;
    const x0 = Math.sin(a1) * inner, y0 = -Math.cos(a1) * inner;
    const xt = Math.sin(a) * outer, yt = -Math.cos(a) * outer;
    const x2 = Math.sin(a2) * inner, y2 = -Math.cos(a2) * inner;
    if (i === 0) ctx.moveTo(x0, y0);
    ctx.quadraticCurveTo(Math.sin(a - Math.PI / 15) * outer * .78, -Math.cos(a - Math.PI / 15) * outer * .78, xt, yt);
    ctx.quadraticCurveTo(Math.sin(a + Math.PI / 15) * outer * .78, -Math.cos(a + Math.PI / 15) * outer * .78, x2, y2);
  }
  ctx.closePath();
  ctx.clip();
  cottageTexture(ctx, r * 2, 'multiply', .45);
  cottageTexture(ctx, r * 2, 'overlay', .35);
  const patina = ctx.createRadialGradient(0, 0, outer * .3, 0, 0, outer);
  patina.addColorStop(0, 'rgba(60,90,60,0)');
  patina.addColorStop(1, 'rgba(42,66,44,.35)');
  ctx.fillStyle = patina;
  ctx.fillRect(-outer, -outer, outer * 2, outer * 2);
  ctx.restore();

  ctx.beginPath();
  for (let i = 0; i < 8; i++) {
    const a = i * Math.PI / 4, a1 = a - Math.PI / 8, a2 = a + Math.PI / 8;
    const x0 = Math.sin(a1) * inner, y0 = -Math.cos(a1) * inner;
    const xt = Math.sin(a) * outer, yt = -Math.cos(a) * outer;
    const x2 = Math.sin(a2) * inner, y2 = -Math.cos(a2) * inner;
    if (i === 0) ctx.moveTo(x0, y0);
    ctx.quadraticCurveTo(Math.sin(a - Math.PI / 15) * outer * .78, -Math.cos(a - Math.PI / 15) * outer * .78, xt, yt);
    ctx.quadraticCurveTo(Math.sin(a + Math.PI / 15) * outer * .78, -Math.cos(a + Math.PI / 15) * outer * .78, x2, y2);
  }
  ctx.closePath();
  ctx.lineWidth = .95;
  ctx.strokeStyle = '#2a1f12d0';
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, 0, r * .112, 0, Math.PI * 2);
  ctx.lineWidth = .85;
  ctx.strokeStyle = '#d8b57a70';
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, 0, r * .118, Math.PI * 1.05, Math.PI * 1.45);
  ctx.lineWidth = .8;
  ctx.strokeStyle = 'rgba(255,244,214,.55)';
  ctx.stroke();
  ctx.restore();
}'''

src = replace_function(src, 'cottageRosette', ROSETTE)

open(path, 'w', encoding='utf-8').write(src)
print('rewritten', len(src))
