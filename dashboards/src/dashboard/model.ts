// Which of the models is shown. Kept in this browser.
const saved = () => { try { return Number(localStorage.getItem('model')) || 0; } catch { return 0; } };
let model = saved(), changed = () => {};

/** The place in the list of models; the first when there are fewer now. */
export const chosenModel = (count: number) => (model < count ? model : 0);
/** Who shows the data again after another model was chosen. */
export const onModel = (tell: () => void) => { changed = tell; };
export function chooseModel(next: number) {
  model = next;
  try { localStorage.setItem('model', String(next)); } catch { /* the choice just isn't remembered */ }
  changed();
}
