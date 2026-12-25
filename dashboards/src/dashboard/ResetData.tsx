// Deletes the data of the online dashboard. The page is public, so the database asks for the researchers' code.
import { Trash2 } from 'lucide-react';
import { type FormEvent, useRef, useState } from 'react';
import { type Answer, resetData } from './cloud';
import css from './pages.module.css';
import { useData } from './source';

const SAYS: Record<Exclude<Answer, 'ok'>, string> = {
  wrong: 'That is not the code.',
  wait: 'Too many wrong codes. Try again in 15 minutes.',
  'not set': 'No code is set yet. Set one in the SQL Editor of Supabase.',
  failed: 'The data could not be deleted. Check the internet and try again.',
};

export function ResetData({ className = 'button well' }: { className?: string }) {
  const { live } = useData();
  const dialog = useRef<HTMLDialogElement>(null);
  const [everything, setEverything] = useState(false);
  const [code, setCode] = useState('');
  const [state, setState] = useState<'ask' | 'busy' | Answer>('ask');
  const open = () => { setEverything(!live?.simulated); setCode(''); setState('ask'); dialog.current!.showModal(); };
  const close = () => dialog.current!.close();
  const reset = async (e: FormEvent) => {
    e.preventDefault();
    setState('busy');
    const answer = await resetData(code, everything);
    setCode('');
    setState(answer);
  };
  if (!live?.real) return null; // only the online dashboard has a database
  return (
    <>
      <button className={className} onClick={open}><Trash2 size={20} />Reset data</button>
      <dialog ref={dialog} className={css.dialog} aria-labelledby="reset-title">
        {state === 'ok' ? (
          <form onSubmit={e => { e.preventDefault(); close(); }}>
            <h2 id="reset-title">The data is deleted</h2>
            <p>The page is empty again in a few seconds. A program that is still running sends new data.</p>
            <div className={css.ends}><button className="button main" autoFocus>Close</button></div>
          </form>
        ) : (
          <form onSubmit={reset}>
            <h2 id="reset-title">Reset data</h2>
            <div className={css.choices} role="radiogroup" aria-label="What to delete">
              <label><input type="radio" name="reset" checked={!everything} onChange={() => setEverything(false)} />Simulated data</label>
              <label><input type="radio" name="reset" checked={everything} onChange={() => setEverything(true)} />Everything</label>
            </div>
            <p>{everything ? 'Deletes the readings, scores and alerts of every unit, also the measured ones.' : 'Deletes only what was simulated. Measured data stays.'} This cannot be undone. Recordings on the laptop are not touched.</p>
            <label className={css.code}>Reset code<input type="password" autoComplete="off" required value={code} onChange={e => setCode(e.target.value)} /></label>
            <p role="alert" hidden={state === 'ask' || state === 'busy'}>{state !== 'ask' && state !== 'busy' && SAYS[state]}</p>
            <div className={css.ends}>
              <button type="button" className="button well" onClick={close}>Cancel</button>
              <button className="button main" disabled={state === 'busy' || !code}>{state === 'busy' ? 'Deleting…' : 'Delete'}</button>
            </div>
          </form>
        )}
      </dialog>
    </>
  );
}
