import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import uPlot from 'uplot';
import 'uplot/dist/uPlot.min.css';
import { useTheme } from '../shared/theme';
import css from './chart.module.css';

export interface Plot {
  title: string;
  unit: string;
  digits: number;
  x: number[];
  /** Short text on the axis, and the full name in the tooltip and the table. */
  tick: (x: number) => string;
  /** Where the axis may have a label; some are left out when space is short. */
  ticks?: number[];
  name: (x: number) => string;
  lines: { label: string; values: number[] }[];
  limit?: number;
}

/** One line uses the text colour; several use the checked chart colours, always in this order. */
export const colorOf = (i: number, count: number) => (count === 1 ? '--ink' : `--line-${i + 1}`);
const show = (v: number, { digits, unit }: Plot) => `${v.toFixed(digits)}${unit && ` ${unit}`}`;

export function Chart({ plot, bars }: { plot: Plot; bars: boolean }) {
  const host = useRef<HTMLDivElement>(null);
  const [tip, setTip] = useState<{ i: number; left: number; flip: boolean } | null>(null);
  const colors = useTheme();

  useEffect(() => {
    const el = host.current!;
    const style = getComputedStyle(el);
    const color = (name: string) => style.getPropertyValue(name).trim();
    const { x, lines, limit } = plot;
    const ink = color('--ink'), font = '13px "Atkinson Hyperlegible Next Variable", sans-serif';
    const dots = !bars && x.length <= 20;

    const drawBars = (u: uPlot) => {
      const { ctx } = u, px = devicePixelRatio, slot = u.bbox.width / x.length, gap = 2 * px;
      const w = Math.min(24 * px, (slot * 0.7) / lines.length - gap), whole = (w + gap) * lines.length - gap;
      const bottom = u.valToPos(0, 'y', true);
      ctx.save();
      lines.forEach(({ values }, s) => {
        ctx.fillStyle = color(colorOf(s, lines.length));
        values.forEach((v, i) => {
          const top = u.valToPos(v, 'y', true);
          ctx.beginPath();
          ctx.roundRect(u.valToPos(x[i], 'x', true) - whole / 2 + s * (w + gap), top, w, bottom - top, [4 * px, 4 * px, 0, 0]);
          ctx.fill();
        });
      });
      ctx.restore();
    };
    const drawLimit = (u: uPlot) => {
      if (limit === undefined) return;
      const { ctx } = u, { left, width } = u.bbox, px = devicePixelRatio, y = u.valToPos(limit, 'y', true);
      ctx.save();
      ctx.strokeStyle = ctx.fillStyle = ink;
      ctx.lineWidth = 1.5 * px;
      ctx.setLineDash([6 * px, 4 * px]);
      ctx.beginPath();
      ctx.moveTo(left, y);
      ctx.lineTo(left + width, y);
      ctx.stroke();
      ctx.font = font.replace('13', String(13 * px));
      ctx.textAlign = 'left';
      ctx.textBaseline = 'bottom';
      ctx.fillText(`Limit ${limit.toFixed(plot.digits)}`, left + 4 * px, y - 5 * px);
      ctx.restore();
    };
    const range = (_: uPlot, min: number, max: number): uPlot.Range.MinMax => {
      if (bars || limit !== undefined) return [0, Math.max(max, limit ?? 0) * 1.15];
      const pad = Math.max((max - min) * 0.15, Math.abs(max) * 0.02);
      return [min - pad, max + pad];
    };
    const thin = (u: uPlot, all: number[]) => { const step = Math.ceil((all.length * 58) / u.over.clientWidth) || 1; return all.filter((_, i) => i % step === 0); };
    const axis = { stroke: ink, font, ticks: { show: false } };

    const chart = new uPlot({
      width: el.clientWidth, height: el.clientHeight, legend: { show: false }, padding: [10, plot.ticks ? 24 : 12, 0, 0],
      cursor: { y: false, drag: { x: false, y: false }, points: { show: !bars } },
      scales: { x: { time: false, range: (_, min, max) => (bars ? [min - 0.5, max + 0.5] : dots ? [min - 0.4, max + 0.4] : [min, max]) }, y: { range } },
      axes: [
        { ...axis, size: 28, gap: 6, grid: { show: false }, incrs: bars && x.length < 10 ? [1] : [1, 2, 5, 10, 20], ...(plot.ticks && { splits: (u: uPlot) => thin(u, plot.ticks!) }), values: (_, at) => at.map(v => (x.includes(v) ? plot.tick(v) : '')) },
        { ...axis, size: 44, gap: 8, space: 34, grid: { stroke: color('--blank'), width: 1 } },
      ],
      series: [{}, ...lines.map(({ label }, i): uPlot.Series => {
        const stroke = color(colorOf(i, lines.length));
        return { label, stroke, width: 2, paths: bars ? () => null : undefined, points: { show: dots, size: 9, fill: stroke, stroke: color('--frost'), width: 2 } };
      })],
      hooks: {
        drawAxes: bars ? [] : [drawLimit],
        draw: bars ? [drawBars, drawLimit] : [],
        setCursor: [u => {
          const i = u.cursor.idx, left = u.cursor.left ?? -1;
          if (i == null || left < 0) return setTip(null);
          const at = u.valToPos(x[i], 'x');
          setTip({ i, left: u.over.offsetLeft + at, flip: at > u.over.clientWidth / 2 });
        }],
      },
    }, [x, ...lines.map(l => l.values)], el);

    let gone = false;
    document.fonts.ready.then(() => { if (!gone) chart.redraw(); });
    const resize = new ResizeObserver(() => { if (el.clientWidth && el.clientHeight) chart.setSize({ width: el.clientWidth, height: el.clientHeight }); });
    resize.observe(el);
    return () => { gone = true; resize.disconnect(); chart.destroy(); setTip(null); };
  }, [plot, bars, colors]);

  return (
    <div className={css.chart} role="img" aria-label={`${plot.title}. The table view lists the values.`}>
      <div ref={host} className={css.canvas} />
      {tip && tip.i < plot.x.length && (
        <div className={css.tip} data-flip={tip.flip} style={{ left: tip.left }}>
          <p>{plot.name(plot.x[tip.i])}</p>
          {plot.lines.map((l, i) => <p key={l.label}><Key i={i} count={plot.lines.length} />{l.label}<b>{show(l.values[tip.i], plot)}</b></p>)}
          {plot.limit !== undefined && <p>Limit<b>{show(plot.limit, plot)}</b></p>}
        </div>
      )}
    </div>
  );
}

function Key({ i, count }: { i: number; count: number }) {
  return count > 1 ? <i className={css.key} style={{ background: `var(${colorOf(i, count)})` }} /> : null;
}

export function Legend({ lines }: Pick<Plot, 'lines'>) {
  return <ul className={css.legend}>{lines.map((l, i) => <li key={l.label}><Key i={i} count={lines.length} />{l.label}</li>)}</ul>;
}

const ROW = 34; // the height of a table row in chart.module.css

/** The same numbers as text, as many rows a page as fit. All plots must share the same x. */
export function PlotTable({ plots, head, newestFirst = false }: { plots: Plot[]; head: string; newestFirst?: boolean }) {
  const box = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState(5);
  const [page, setPage] = useState(0);
  const [first] = plots, count = first.x.length;
  useEffect(() => {
    // One row for the head; the pager below needs 44 px more unless every row fits.
    const watch = new ResizeObserver(([e]) => {
      const rows = Math.floor(e.contentRect.height / ROW) - 1;
      setFit(rows >= count ? count : Math.max(2, Math.floor((e.contentRect.height - 44) / ROW) - 1));
    });
    watch.observe(box.current!);
    return () => watch.disconnect();
  }, [count]);
  const pages = Math.ceil(count / fit), now = Math.min(page, pages - 1);
  const order = first.x.map((_, i) => (newestFirst ? count - 1 - i : i)).slice(now * fit, (now + 1) * fit);
  const columns = plots.flatMap(plot => plot.lines.map(line => ({ plot, line })));
  return (
    <div ref={box} className={css.table}>
      <table>
        <thead><tr><th scope="col">{head}</th>{columns.map(({ plot, line }) => <th key={line.label} scope="col">{line.label}{plot.unit && `, ${plot.unit}`}</th>)}</tr></thead>
        <tbody>
          {order.map(i => (
            <tr key={i}><th scope="row">{first.name(first.x[i])}</th>{columns.map(({ plot, line }) => (
              <td key={line.label} data-above={plot.limit !== undefined && line.values[i] > plot.limit}>{line.values[i].toFixed(plot.digits)}</td>
            ))}</tr>
          ))}
        </tbody>
      </table>
      {pages > 1 && (
        <nav aria-label="Pages of the table">
          <p aria-live="polite">{now * fit + 1} to {Math.min(count, (now + 1) * fit)} of {count}{first.limit !== undefined && <>, limit {first.limit.toFixed(first.digits)}</>}</p>
          <button className="round" aria-label="Previous page" title="Previous page" disabled={now === 0} onClick={() => setPage(now - 1)}><ChevronLeft size={20} /></button>
          <button className="round" aria-label="Next page" title="Next page" disabled={now === pages - 1} onClick={() => setPage(now + 1)}><ChevronRight size={20} /></button>
        </nav>
      )}
    </div>
  );
}
