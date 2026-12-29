// Auto-play: walks the chart by itself, for the backup video. Any click, scroll or key stops it; space pauses it.

/** [card, seconds on it, what to press on it and when (seconds)] */
export type Step = [string, number, [number, string][]?];

export const SCRIPT: Step[] = [
  ['setup', 10], ['hdata', 6], ['hfeat', 12],
  ['grid', 10, [[5, '[data-model="0"]']]],
  // the threshold branch
  ['train', 9], ['hs1', 8, [[0, '[data-model="2"]']]], ['thr', 6],
  // the false alarm branch
  ['outer', 6], ['train2', 8], ['hs2', 6], ['thr2', 6], ['train19', 5], ['hsout', 7], ['fpr', 8],
  // the fault trials
  ['final', 17], ['idata', 10], ['ifeat', 6], ['iscore', 7], ['tpr', 8], ['wilcox', 9, [[4, '[data-fault="reduced_fan_speed"]'], [7, '[data-fault="blower_imbalance"]']]],
  ['auc', 9], ['pass', 10],
  ['pmv', 9, [[4, '[data-pmv="1"]']]], ['h4', 10, [[4, '[data-h4="temperature"]'], [8, '[data-h4="rh"]']]],
  // one trial through the live column
  ['live', 8], ['scale', 9], ['pca', 7, [[2, '[data-pcaview="cloud"]']]], ['score', 10, [[4, '[data-win="1"]'], [8, '[data-win="2"]']]],
  ['median', 6], ['cmp', 8], ['verdict', 8],
];
/** How long the zoomed-out view shows the way to the next card. */
export const BETWEEN = 1.6;

export type Player = { tick(seconds: number): void; done(): boolean };
export function player(script: Step[], on: {
  /** Zoom into a card. */
  go(id: string): void;
  /** Zoom out to show the way to the next card. */
  out(next: string): void;
  press(id: string, selector: string): void;
  end(): void;
}): Player {
  let step = 0, clock = 0, leaving = false, finished = false;
  on.go(script[0][0]);
  return {
    done: () => finished,
    tick(seconds) {
      if (finished) return;
      const [id, stay, presses = []] = script[step], before = clock;
      clock += seconds;
      if (!leaving) {
        for (const [at, selector] of presses) if (before <= at && clock > at) on.press(id, selector);
        if (clock < stay) return;
        if (step === script.length - 1) { finished = true; return on.end(); }
        leaving = true; clock = 0;
        return on.out(script[step + 1][0]);
      }
      if (clock < BETWEEN) return;
      leaving = false; clock = 0;
      on.go(script[++step][0]);
    },
  };
}
