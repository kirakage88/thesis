import { Undo2 } from 'lucide-react';
import { useState } from 'react';
import type { LoggerApi, TrialRef } from './api';
import { Modal } from './Modal';
import css from './logger.module.css';

export function UndoDialog({ api, trial, onClose }: { api: LoggerApi; trial: TrialRef; onClose: () => void }) {
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  return (
    <Modal title="Undo last trial" onClose={onClose}>
      <form className={css.setup} onSubmit={e => { e.preventDefault(); api.undo(trial.name, reason).then(onClose).catch((x: Error) => setError(x.message)); }}>
        <p>Move the trial recorded at {trial.time} to INVALID? Nothing is deleted.</p>
        <label className={css.field}><span>Reason (optional)</span><input className={css.input} value={reason} onChange={e => setReason(e.target.value)} maxLength={200} autoFocus /></label>
        {error && <p role="alert">{error}</p>}
        <button className="button main"><Undo2 size={20} />Move to INVALID</button>
      </form>
    </Modal>
  );
}
