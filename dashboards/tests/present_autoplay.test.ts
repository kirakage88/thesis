// Auto-play: the path is complete, what it presses exists, and it ends.
import { describe, expect, it } from 'vitest';
import { BETWEEN, player, SCRIPT } from '../src/present/autoplay';
import built from '../src/present/present_bundle.json';
import { presets } from '../src/present/input';
import { card, type Bundle, type State } from '../src/present/views';

const bundle = built as unknown as Bundle;
const values = presets(bundle.features, bundle.recorded)[0].windows;
const state: State = { bundle, model: 2, kind: 'fixed', window: 0, values, filled: values, source: '', pcaOn: false, dims: 2, angle: .6,
  fold: 0, step: 0, tick: 0, scaled: false, sorted: false, line: null, fault: 'blocked_return_air', warning: '', still: false, cut: 0, pmvOn: false, h4view: 'a' };
const total = SCRIPT.reduce((t, [, stay]) => t + stay + BETWEEN, 0);

describe('auto-play', () => {
  it('shows every card once and takes about 5 minutes', () => {
    expect(new Set(SCRIPT.map(s => s[0])).size).toBe(SCRIPT.length);
    expect(SCRIPT).toHaveLength(31);
    expect(total).toBeGreaterThan(270);
    expect(total).toBeLessThan(330);
  });
  it('only presses controls that are on the card', () => {
    for (const [id, stay, presses = []] of SCRIPT) for (const [at, selector] of presses) {
      expect(at, id).toBeLessThan(stay);
      const attribute = selector.slice(1, -1);
      expect(card(id, state), `${id} ${selector}`).toContain(attribute);
    }
  });
  it('walks the whole path, presses everything, and ends once', () => {
    const seen: string[] = [], pressed: string[] = [];
    let ends = 0;
    const p = player(SCRIPT, { go: id => seen.push(id), out: () => {}, press: (_, s) => pressed.push(s), end: () => ends++ });
    for (let i = 0; i < total * 10 + 200; i++) p.tick(.1);
    expect(seen).toEqual(SCRIPT.map(s => s[0]));
    expect(pressed).toHaveLength(SCRIPT.flatMap(s => s[2] ?? []).length);
    expect(ends).toBe(1);
    expect(p.done()).toBe(true);
  });
});
