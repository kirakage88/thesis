// One unit at a time: its whole year, then every trial of the chosen month.
import { useMemo } from 'react';
import { timePlot } from './Alerts';
import { vars } from './cards';
import { Chart } from './Chart';
import shell from './dashboard.module.css';
import css from './pages.module.css';
import type { State } from './state';
import { Key, monthName, trialsIn, UnitPicker, YearOfWeeks } from './Year';

export function History({ unit, calendar, month, setMonth, chooseForHistory }: State) {
  const name = monthName(calendar, month);
  const plot = useMemo(() => timePlot(`Every trial of ${unit.id} in ${name}`, trialsIn(calendar, unit, month)), [unit, calendar, month, name]);
  return (
    <>
      <div className={shell.head}><h1>History</h1><UnitPicker unit={unit} onChoose={chooseForHistory} /></div>
      <div className={`${shell.panel} ${css.month}`}>
        <section className={`card in ${css.days}`} style={vars({ '--i': 1 })}>
          <YearOfWeeks unit={unit} calendar={calendar} month={month} onMonth={setMonth} />
          <Key />
        </section>
        <section className={`card frost in ${shell.hero}`} style={vars({ '--i': 2 })}>
          <h2>{name}, every trial</h2>
          {plot.x.length > 0 ? <div className={`${shell.plots} ${css.full}`}><div><Chart plot={plot} bars={false} /></div></div> : <p className={shell.none}>No trials in {name}</p>}
        </section>
      </div>
    </>
  );
}
