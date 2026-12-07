const test = require('node:test');
const assert = require('node:assert/strict');
const {withBrowserPage, withLocalServer} = require('./browser-support.cjs');

const PAGE = '/tests/skin.html';

async function run(fn) {
  return withLocalServer(origin => withBrowserPage(origin + PAGE, fn));
}

test('cottage skin is the default and gives every hand a forged locket', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      return window.metrics();
    })()`);
    assert.equal(result.skin, 'cottage');
    assert.equal(result.hands.length, 4);
    for (const hand of result.hands) {
      assert.equal(hand.kind, 'gothic', 'every cottage hand uses the gothic silhouette');
      assert.ok(hand.badgeRadius > 0, 'every hand reserves locket clearance');
      assert.ok(hand.evenodd >= 1, `expected a pierced evenodd fill, got ${hand.evenodd}`);
      assert.ok(hand.subpaths >= 4, `expected body + gothic cutouts, got ${hand.subpaths} subpaths`);
      assert.ok(hand.fillRects >= 2, `expected both chiseled bevel facets, got ${hand.fillRects}`);
      assert.ok(hand.maxY <= hand.length + 1, `hand ${hand.maxY} must not exceed ${hand.length}`);
      assert.ok(['steel', 'pewter'].includes(hand.metal));
    }
  });
});

test('a visible portrait fills the locket, so no initials and no name are drawn', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      const m = window.metrics();
      return {texts: m.texts, portraits: m.portraits};
    })()`);
    assert.deepEqual(result.portraits, [true, true, true, true]);
    for (const initials of ['E', 'J', 'K', 'R']) {
      assert.equal(result.texts[initials], undefined, `initials ${initials} must not appear over a picture`);
    }
    for (const name of ['Elle', 'Jeff', 'Kelly', 'Ryan']) {
      assert.equal(result.texts[name], undefined, `the name ${name} must not be repeated on the hand`);
    }
  });
});

test('a missing picture gets the same hand with initials in the locket', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'none');
      return window.metrics();
    })()`);
    assert.deepEqual(result.portraits, [false, false, false, false]);
    assert.equal(result.hands.length, 4);
    for (const hand of result.hands) {
      assert.equal(hand.kind, 'gothic', 'a hand without a picture is not a different shape');
      assert.ok(hand.badgeRadius > 0, 'the locket still reserves clearance');
      assert.ok(hand.evenodd >= 1, 'it keeps the pierced tracery too');
    }
    for (const initials of ['E', 'J', 'K', 'R']) {
      // Drawn three times: the dark bite, the cream face, the lit lip.
      assert.ok(result.texts[initials] >= 1, `expected the monogram ${initials} to be drawn`);
    }
    for (const name of ['Elle', 'Jeff', 'Kelly', 'Ryan']) {
      assert.equal(result.texts[name], undefined, 'the full name must not be drawn on the hand');
    }
  });
});

test('a picture that fails to load degrades to its monogram, per person', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'broken');
      return window.metrics();
    })()`);
    assert.equal(result.portraits[1], false, 'the broken URL must not produce a portrait');
    assert.ok(result.texts.J >= 1, 'the failed picture falls back to its initials');
    assert.equal(result.texts.E, undefined, 'a loaded picture still shows no initials');
    assert.equal(result.hands.filter(hand => hand.kind === 'gothic').length, 4);
  });
});

test('initials come from the configured name, two words at most', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      const card = window.card;
      return {
        single: card.initialsFor('Elle'),
        pair: card.initialsFor('Jeffrey Hornak'),
        three: card.initialsFor('Mary Jane Watson'),
        padded: card.initialsFor('  kelly   hornak '),
        empty: card.initialsFor(''),
        missing: card.initialsFor(null)
      };
    })()`);
    assert.deepEqual(result, {single: 'E', pair: 'JH', three: 'MJ', padded: 'KH', empty: '?', missing: '?'});
  });
});

test('the monogram ink fits inside its locket, at every card size', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'none');
      const card = window.card, ctx = card.ctx;
      const fits = [];
      for (const br of [8, 18, 40]) {
        for (const initials of ['E', 'JH', 'MJ']) {
          ctx.save();
          ctx.font = monogramFontSize(br, initials) + 'px ' + card.selectedFont;
          const width = ctx.measureText(initials).width;
          ctx.restore();
          // The face disc is 2*(br - 0.6) across, less the rim bevel.
          fits.push({br, initials, width: +width.toFixed(1), disc: +(2 * (br - 0.6) - 3).toFixed(1)});
        }
      }
      return fits;
    })()`);
    assert.equal(result.length, 9);
    for (const row of result) {
      assert.ok(row.width <= row.disc,
        `${row.initials} at r=${row.br} is ${row.width}px wide in a ${row.disc}px disc`);
    }
  });
});

test('the stepped locket bezel stays within the hand tip clearance', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'mixed');
      return window.metrics();
    })()`);
    for (const hand of result.hands) {
      const near = result.arcs.filter(r => r >= hand.badgeRadius - 0.01 && r <= hand.badgeRadius + 2.5);
      assert.ok(near.length >= 1, `expected a locket arc around r=${hand.badgeRadius}`);
    }
  });
});

test('skin: classic restores the original flat hands and always names them', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({skin: 'classic'}, 'all');
      return window.metrics();
    })()`);
    assert.equal(result.skin, 'classic');
    assert.equal(result.hands.length, 0, 'classic never calls the gothic painter');
    for (const name of ['Elle', 'Jeff', 'Kelly', 'Ryan']) {
      assert.equal(result.texts[name], 1, `classic still writes the name ${name} on the hand`);
    }
  });
});

test('an unknown skin value falls back to cottage instead of rendering nothing', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({skin: 'grandfather-clock'}, 'all');
      return window.metrics();
    })()`);
    assert.equal(result.skin, 'cottage');
    assert.equal(result.hands.length, 4);
  });
});

test('wrapped label lines are set close together, not a line-height apart', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      await window.setState('person.ryan', 'School of Witchcraft and Wizardry');
      window.freeze();
      const wrapped = window.lineReport().filter(row => row.lines > 1);
      return {wrapped, factor: window.card.lineStepFactor};
    })()`);
    assert.equal(result.factor, 0.85, 'the default gap factor must be the tightened one');
    assert.ok(result.wrapped.length >= 1, 'the long label must actually wrap');
    for (const row of result.wrapped) {
      // Step is a multiple of the measured line box; 1.58 was the old setting
      // the user reported as too airy.
      assert.ok(row.ratio < 1.2, `${row.zone} lines sit ${row.ratio.toFixed(2)}em apart`);
      assert.ok(row.ratio > 1.0, `${row.zone} lines must not collide (${row.ratio.toFixed(2)}em)`);
    }
  });
});

test('line_step is configurable and clamped to a readable range', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      const values = [];
      for (const requested of [0.4, 0.85, 1.2]) {
        await window.boot({line_step: requested}, 'all');
        values.push(window.card.lineStepFactor);
      }
      await window.boot({line_step: 'not a number'}, 'all');
      values.push(window.card.lineStepFactor);
      return values;
    })()`);
    assert.deepEqual(result, [0.7, 0.85, 1.2, 0.85]);
  });
});

test('hands crowding one label separate in depth and paint back to front', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      await window.gather('Home');
      window.freeze();
      const m = window.metrics();
      return {
        ranks: window.card.targetstate.map(target => target.depthRank),
        lengths: m.hands.map(hand => +hand.length.toFixed(1)),
        zones: window.card.targetstate.map(target => window.card.zones[target.zoneIndex])
      };
    })()`);
    assert.deepEqual(new Set(result.zones).size, 1, 'the fixture puts everyone in one place');
    assert.deepEqual(result.ranks.slice().sort((a, b) => a - b), [0, 1, 2, 3], 'each hand gets its own depth');
    const lengths = result.lengths;
    assert.equal(new Set(lengths).size, 4, `all four hands sit at different depths: ${lengths}`);
    for (let i = 1; i < lengths.length; i++) {
      assert.ok(lengths[i] <= lengths[i - 1],
        `paint order must run longest first, got ${lengths}`);
    }
  });
});

test('depth_step: 0 keeps crowded hands at one depth', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({depth_step: 0}, 'all');
      await window.gather('Home');
      window.freeze();
      return {lengths: window.metrics().hands.map(hand => +hand.length.toFixed(1)),
        factor: window.card.depthStepFactor};
    })()`);
    assert.equal(result.factor, 0);
    assert.equal(new Set(result.lengths).size, 1, 'stagger disabled means one depth');
  });
});

test('the baked photographic plate is the dial, and the hands stay drawn', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      const m = window.metrics();
      return {plateDrawn: m.plateDrawn, usePlate: m.usePlate, hands: m.hands.length,
        kinds: m.hands.map(h => h.kind), drawnPortraits: m.portraits};
    })()`);
    assert.equal(result.usePlate, true);
    assert.equal(result.plateDrawn, 1, 'the photographic plate must be the dial face');
    assert.equal(result.hands, 4);
    assert.ok(result.kinds.every(kind => kind === 'gothic'), 'the hands are still drawn, not baked');
  });
});

test('plate: false falls back to the drawn parchment dial', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({plate: false}, 'all');
      const m = window.metrics();
      return {plateDrawn: m.plateDrawn, usePlate: m.usePlate, hands: m.hands.length};
    })()`);
    assert.equal(result.usePlate, false);
    assert.equal(result.plateDrawn, 0, 'no plate image is drawn when it is switched off');
    assert.equal(result.hands, 4, 'the hands do not depend on the dial source');
  });
});

test('label ink stops inside the parchment, clear of the rim or plate moulding', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      const out = {};
      for (const [name, config] of [['plate', {}], ['drawn', {plate: false}]]) {
        await window.boot(config, 'all');
        window.freeze();
        const card = window.card;
        out[name] = {
          radius: card.radius,
          margin: card.labelMargin,
          baselines: (card.zoneLayout || []).map(zone => zone && zone.inkGeometry
            ? +zone.inkGeometry.outerBaseline.toFixed(2) : null).filter(value => value !== null)
        };
      }
      return out;
    })()`);
    // The photographic plate's moulding is the tightest constraint: its face
    // ends near 0.94 of the canvas radius.
    assert.ok(result.plate.margin >= 0.08, `plate margin ${result.plate.margin} is too small`);
    for (const baseline of result.plate.baselines) {
      assert.ok(baseline <= result.plate.radius * 0.94,
        `label baseline ${baseline} reaches past the plate's parchment (${(result.plate.radius * 0.94).toFixed(1)})`);
    }
    assert.ok(result.drawn.margin < result.plate.margin,
      'the drawn dial can afford a smaller margin than the plate');
    for (const baseline of result.drawn.baselines) {
      assert.ok(baseline <= result.drawn.radius * 0.97, 'drawn labels stay inside the rim');
    }
  });
});

test('label layout from zoneLayout survives the skin (long labels still wrap)', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      await window.setState('person.kelly', 'The Ancient Library Beyond the Northern Hills');
      return window.metrics();
    })()`);
    assert.ok(result.hasLayout, 'zoneLayout must exist');
    const zone = 'The Ancient Library Beyond the Northern Hills';
    assert.ok(result.zones.includes(zone), `zones were ${JSON.stringify(result.zones)}`);
    const layout = result.layout[result.zones.indexOf(zone)];
    assert.ok(layout && layout.lines >= 2, 'the long location still wraps');
    assert.ok(layout.fontSize > 0);
  });
});
