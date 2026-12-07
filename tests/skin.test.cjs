const test = require('node:test');
const assert = require('node:assert/strict');
const {withBrowserPage, withLocalServer} = require('./browser-support.cjs');

const PAGE = '/tests/skin.html';

async function run(fn) {
  return withLocalServer(origin => withBrowserPage(origin + PAGE, fn));
}

test('cottage skin is the default and draws forged gothic hands', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      return window.metrics();
    })()`);
    assert.equal(result.skin, 'cottage');
    assert.equal(result.hands.length, 4);
    for (const hand of result.hands) {
      assert.equal(hand.kind, 'gothic', 'a loaded portrait must get a gothic hand');
      assert.ok(hand.evenodd >= 1, `expected a pierced evenodd fill, got ${hand.evenodd}`);
      assert.ok(hand.subpaths >= 4, `expected body + gothic cutouts, got ${hand.subpaths} subpaths`);
      assert.ok(hand.fillRects >= 2, `expected both chiseled bevel facets, got ${hand.fillRects}`);
      assert.ok(hand.maxY <= hand.length + 1, `hand ${hand.maxY} must not exceed ${hand.length}`);
      assert.ok(['steel', 'pewter'].includes(hand.metal));
    }
  });
});

test('a visible portrait replaces the name; no name is drawn for a loaded picture', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      const m = window.metrics();
      return {names: m.names, portraits: m.portraits};
    })()`);
    assert.deepEqual(result.portraits, [true, true, true, true]);
    assert.deepEqual(result.names, {Elle: 0, Jeff: 0, Kelly: 0, Ryan: 0});
  });
});

test('missing pictures keep the name on a gothic blade hand', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'none');
      return window.metrics();
    })()`);
    assert.deepEqual(result.portraits, [false, false, false, false]);
    assert.deepEqual(result.names, {Elle: 1, Jeff: 1, Kelly: 1, Ryan: 1});
    assert.equal(result.hands.length, 4);
    for (const hand of result.hands) {
      assert.equal(hand.kind, 'blade');
      assert.equal(hand.evenodd, 0, 'the name-bearing blade carries no pierced windows');
    }
  });
});

test('a picture that fails to load falls back to the name, per person', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'broken');
      return window.metrics();
    })()`);
    assert.equal(result.portraits[1], false, 'the broken URL must not produce a portrait');
    assert.equal(result.names.Jeff, 1, 'only the failed picture falls back to a name');
    assert.equal(result.names.Elle, 0);
    assert.equal(result.hands.filter(hand => hand.kind === 'blade').length, 1);
  });
});

test('the stepped portrait bezel stays within the hand tip clearance', async () => {
  await run(async page => {
    const result = await page.evaluate(`(async () => {
      await window.boot({}, 'all');
      return window.metrics();
    })()`);
    for (const hand of result.hands) {
      const near = result.arcs.filter(r => r >= hand.badgeRadius - 0.01 && r <= hand.badgeRadius + 2.5);
      assert.ok(near.length >= 1, `expected a bezel arc around r=${hand.badgeRadius}`);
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
    assert.equal(result.hands.length, 0, 'classic never calls the gothic painters');
    assert.deepEqual(result.names, {Elle: 1, Jeff: 1, Kelly: 1, Ryan: 1});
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
