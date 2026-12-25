// One unit at a time: its whole year, then every trial of the chosen month.
import { useMemo } from 'react';
import { timePlot } from './Alerts';
import { vars } from './cards';
import { Chart } from './Chart';
import shell from './dashboard.module.css';
import css from './pages.module.css';
import type { State } from './state';
import { Key, monthName, trialsIn, UnitPicker, YearOfWeeks } from './Year';

export function History({ unit, month, setMonth, chooseForHistory }: State) {
  const plot = useMemo(() => timePlot(`Every trial of ${unit.id} in ${monthName(month)}`, trialsIn(unit, month)), [unit, month]);
  return (
    <>
      <div className={shell.head}><h1>History</h1><UnitPicker unit={unit} onChoose={chooseForHistory} /></div>
      <div className={`${shell.panel} ${css.month}`}>
        <section className={`card in ${css.days}`} style={vars({ '--i': 1 })}>
          <YearOfWeeks unit={unit} month={month} onMonth={setMonth} />
          <Key />
        </section>
        <section className={`card frost in ${shell.hero}`} style={vars({ '--i': 2 })}>
          <h2>{monthName(month)}, every trial</h2>
          <div className={`${shell.plots} ${css.full}`}><div><Chart plot={plot} bars={false} /></div></div>
        </section>
      </div>
    </>
  );
}
