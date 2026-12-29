// The page's scores against the Python models'. Both files come from codes/experiment/demo/export_present.py.
import { describe, expect, it } from 'vitest';
import bundle from '../src/present/present_bundle.json';
import { median, pmv, score, trial, type Candidate } from '../src/present/scoring';
import fixture from './present_fixture.json';

const candidates = { ...bundle.candidates, pca: bundle.pca, h3: bundle.pmv } as unknown as Record<string, Candidate>;
const at = (f: string) => bundle.features.indexOf(f);
/** The 17 features of the PMV version: PMV, then everything that is not ambient. */
const toPmv = (w: number[]) => [pmv(w[at('ambient_temp_mean')], w[at('ambient_rh_mean')]), ...w.filter((_, i) => !bundle.features[i].startsWith('ambient_'))];

describe('scoring parity', () => {
  for (const [id, python] of Object.entries(fixture.scores as Record<string, number[]>)) {
    it(id, () => {
      const c = candidates[id];
      const tolerance = c.model === 'autoencoder' ? 1e-4 : 1e-6;
      fixture.windows.forEach((w, i) => {
        const ours = score(c, id === 'h3' ? toPmv(w) : w).score;
        expect(Math.abs(ours - python[i]), `window ${i}`).toBeLessThanOrEqual(tolerance * Math.max(1, Math.abs(python[i])));
        expect(ours > c.tau95).toBe(python[i] > c.tau95);
      });
    });
  }

  it('computes PMV as pythermalcomfort does', () => {
    fixture.windows.forEach((w, i) => expect(toPmv(w)[0]).toBeCloseTo(fixture.pmv[i], 6));
  });

  it('takes the median of six windows as the trial score', () => {
    expect(median([5, 1, 9, 3, 7, 100])).toBe(6);
    const windows = fixture.windows.slice(0, 6), c = candidates.gmm_fixed;
    expect(trial(c, windows).score).toBeCloseTo(median(fixture.scores.gmm_fixed.slice(0, 6)), 6);
  });
});
