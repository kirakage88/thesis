import { useRef } from 'react';
import css from './spectrum.module.css';

/** The next round number at or above `v`, for the top of the amplitude axis. */
const round = (v: number) => {
  const ten = 10 ** Math.floor(Math.log10(v));
  return ten * [1, 1.5, 2, 3, 5, 7.5, 10].find(n => n * ten >= v * 0.999)!;
};

/** Vibration spectrum. amp[i] is the amplitude (m/s²) at (i + 1) * step Hz; the graph ends at 50 Hz.
 *  The amplitude axis grows to fit and does not shrink while the graph is shown, so that a peak is seen to rise and fall.
 *  Give it a `key` to start a new scale, for example for another unit. */
export function Spectrum({ amp, step = 0.1 }: { amp: readonly number[]; step?: number }) {
  const at = amp.indexOf(Math.max(...amp));
  const held = useRef(0.05); // never below this, so that noise alone does not fill the graph
  held.current = Math.max(held.current, round(Math.max(amp[at], 0.001)));
  const top = held.current;
  const points = amp.map((a, i) => `${((i + 1) * step * 2).toFixed(1)},${(40 - a / top * 38).toFixed(2)}`).join(' ');
  return (
    <figure className={css.spectrum}>
      <figcaption className="small">Highest peak: {((at + 1) * step).toFixed(1)} Hz, {amp[at].toFixed(3)} m/s²</figcaption>
      <div className={`small ${css.scale}`} aria-label="Amplitude in metres per second squared">
        {[top, top / 2, 0].map(v => <span key={v}>{Number(v.toPrecision(3))}</span>)}
      </div>
      <svg viewBox="0 0 100 40" preserveAspectRatio="none" role="img" aria-label={`Vibration spectrum, highest at ${((at + 1) * step).toFixed(1)} hertz`}>
        {[0, 20, 40, 60, 80, 100].map(x => <line key={x} x1={x} x2={x} y1="0" y2="40" />)}
        {[2, 21, 40].map(y => <line key={y} x1="0" x2="100" y1={y} y2={y} />)}
        <polyline points={points} />
      </svg>
      <div className={`small ${css.axis}`}>{[0, 10, 20, 30, 40, 50].map(f => <span key={f}>{f}{f === 50 && ' Hz'}</span>)}</div>
    </figure>
  );
}
