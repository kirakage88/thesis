import { X } from 'lucide-react';
import { type ReactNode, useEffect, useRef } from 'react';
import css from './logger.module.css';

/** A native dialog that is open for as long as it is on the page. Escape and the cross close it;
 *  without onClose it has no cross and cannot be closed. */
export function Modal({ title, onClose, children }: { title: string; onClose?: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current!;
    if (!dialog.open) dialog.showModal();
    return () => dialog.close();
  }, []);
  return (
    <dialog ref={ref} className={css.modal} aria-label={title} onCancel={e => { e.preventDefault(); onClose?.(); }}
      // A browser closes a dialog on a second Escape even if the first was refused, so a locked one opens again.
      onClose={() => { const d = ref.current; if (!onClose && d?.isConnected && !d.open) d.showModal(); }}>
      <header><h2>{title}</h2>{onClose && <button type="button" className="round plain" aria-label="Close" onClick={onClose}><X size={20} /></button>}</header>
      {children}
    </dialog>
  );
}
