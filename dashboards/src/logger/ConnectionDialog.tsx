import { Check, PencilLine } from 'lucide-react';
import { useState, useSyncExternalStore } from 'react';
import type { LoggerApi, Stage } from './api';
import { Modal } from './Modal';
import css from './logger.module.css';

const RUNNING: Stage[] = ['starting', 'recording', 'finishing'];

/** A lost receiver or logger program cannot be missed. `onEdit`: editing saved trials needs no receiver. */
export function ConnectionDialog({ api, editing, onEdit }: { api: LoggerApi; editing: boolean; onEdit: () => void }) {
  const { link, receiver, cutShort, stage, mode } = useSyncExternalStore(api.subscribe, api.getState);
  const [error, setError] = useState('');
  const stopped = link === 'server-lost';
  const gone = link === 'ok' && receiver !== 'ok' && receiver !== 'silent';
  const running = RUNNING.includes(stage);
  if (!stopped && !(link === 'ok' && cutShort) && !(gone && !editing)) return null;

  const title = stopped ? 'Logger program stopped' : !gone ? 'A trial was cut short' : receiver === 'busy' ? 'Receiver port in use' : 'Receiver disconnected';
  return (
    <Modal title={title}>
      <div className={css.setup} role="alert">
        {stopped && (
          <>
            <p>Start it again. This page connects by itself.</p>
            <code className={css.command}>python codes/experiment/logger/logger_server.py{mode === 'simulation' && ' --simulate'}</code>
            {running && <p>A trial was running. It may not have been saved, so check it under Edit trials.</p>}
          </>
        )}
        {gone && (
          <p>
            {receiver === 'busy'
              ? 'Another program is using the receiver, for example the terminal logger. Close that program.'
              : 'Plug the receiver back into the laptop. The logger looks for it every second.'}
            {mode === 'simulation' && ' In the logger program’s window, type plug and press Enter.'}
          </p>
        )}
        {!stopped && cutShort && (
          <>
            <p>
              {running ? 'The trial was cut short. Saving what arrived.'
                : stage === 'saved' || stage === 'complete' ? 'The connection dropped at the end of the trial. It was already complete and is saved.'
                : 'The last trial was cut short. What arrived is saved in INVALID. Record it again.'}
            </p>
            <button type="button" className="button main" disabled={gone || running}
              onClick={() => { setError(''); api.acknowledge().catch((e: Error) => setError(e.message)); }}><Check size={20} />Continue</button>
          </>
        )}
        {gone && !cutShort && <button type="button" className="button well" onClick={onEdit}><PencilLine size={20} />Edit trials without it</button>}
        {error && <p>{error}</p>}
      </div>
    </Modal>
  );
}
