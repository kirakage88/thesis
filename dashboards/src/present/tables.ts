// The second tree: what each table looks like on the way from the raw files to a score. Layout only, no values.
import { LABELS, MODEL_NAMES, note, type State } from './views';

const blank = (cells: number) => '<td></td>'.repeat(cells);
/** A table with these column heads and either empty numbered rows or one empty row per name. */
function sheet(caption: string, heads: string[], rows: number | string[]): string {
  const body = typeof rows === 'number'
    ? Array.from({ length: rows }, () => `<tr>${blank(heads.length)}</tr>`).join('') + `<tr><td colspan="${heads.length}">…</td></tr>`
    : rows.map(name => `<tr><th>${name}</th>${blank(heads.length - 1)}</tr>`).join('');
  return `<table class="layout">${caption ? `<caption>${caption}</caption>` : ''}<tr>${heads.map(h => `<th>${h}</th>`).join('')}</tr>${body}</table>`;
}
const sheets = (...tables: string[]) => `<div class="sheets">${tables.join('')}</div>`;
const WINDOWS = ['W1', 'W2', 'W3', 'W4', 'W5', 'W6'];
/** The 20 features in two halves, so that the table fits the card. */
const halves = (s: State, heads: string[]) => sheets(...[0, 10].map(from => sheet('', heads, s.bundle.features.slice(from, from + 10).map(f => LABELS[f] ?? f))));

export const TABLE_CARDS: Record<string, (s: State) => string> = {
  traw: () => sheets(
    sheet('ambient.csv · 600 rows', ['sample', 't_ms', 'temperature', 'rh', 'rssi'], 2),
    sheet('probes.csv · 60 rows', ['t_ms', 'probe_A', 'probe_B', 'probe_C'], 2),
    sheet('current.csv · 600 rows', ['sample', 't_ms', 'current_rms', 'rssi'], 2),
    sheet('airflow.csv · 600 rows', ['sample', 't_ms', 'airflow', 'rssi'], 2),
    sheet('vibration.csv · 6000 rows', ['sample', 't_ms', 'ax', 'ay', 'az', 'rssi'], 2)) + note('One folder per 60-s trial, plus metadata.json (unit, visit, phase, fault).'),
  tcal: () => sheets(
    sheet('Room · 10 Hz', ['t', 'temperature °C', 'RH %'], 3),
    sheet('Probes · 1 Hz', ['t', 'inlet °C', 'outlet °C', 'coil °C', 'delta T °C'], 3),
    sheet('Current · 10 Hz', ['t', 'current A'], 3),
    sheet('Vibration · 100 Hz', ['t', 'x m/s²', 'y m/s²', 'z m/s²'], 3),
    sheet('Airflow · 10 Hz', ['t', 'airflow m/s'], 3)) + note('Calibration constants and offsets applied. delta T = inlet − outlet.'),
  twin: () => sheet('', ['Window', 'from', 'to', 'room rows', 'probe rows', 'current rows', 'vibration rows', 'airflow rows'], WINDOWS) + note('Six windows of 10 s each.'),
  tfeat: s => halves(s, ['Feature', ...WINDOWS]) + note('One row per window in the saved file: unit_id, trial_id, window_index, then these 20 columns.'),
  tz: s => halves(s, ['Feature', 'value', 'healthy mean', 'healthy SD', 'z']) + note('One table per window. Mean and SD come from healthy training windows only.'),
  tpca: s => { const k = s.bundle.pca?.pca.components.length ?? 0;
    return sheet('', ['Window', ...Array.from({ length: k }, (_, i) => `PC${i + 1}`)], WINDOWS) + note('Only when PCA is on: the 20 z values become these columns.'); },
  tscore: () => sheet('', ['Window', ...MODEL_NAMES], WINDOWS) + note('Each model gives every window one score. Higher = more unusual.'),
  ttrial: () => sheet('Saved per trial', ['unit_id', 'trial_id', 'phase', 'fault_type', 'pair_id', 'score (median of W1 to W6)'], 3) +
    sheet('Against the line', ['Model', 'trial score', 'line', 'result'], MODEL_NAMES),
};
