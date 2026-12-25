import { useEffect, useRef, useState } from 'react';
import { Logo } from './Logo';
import type { Crystal } from './crystal';
import type { Status } from './status';

/** The 3D logo. The flat logo shows until it is ready, and stays if WebGL is missing. */
export function StatusCrystal({ status }: { status: Status }) {
  const host = useRef<HTMLDivElement>(null);
  const crystal = useRef<Crystal>(null);
  const latest = useRef(status);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let gone = false;
    import('./crystal').then(({ createCrystal }) => {
      if (gone || !host.current) return;
      crystal.current = createCrystal(host.current, latest.current);
      setReady(true);
    }).catch(e => console.warn('3D logo not available:', e));
    return () => { gone = true; crystal.current?.dispose(); crystal.current = null; };
  }, []);
  useEffect(() => { latest.current = status; crystal.current?.setStatus(status); }, [status]);

  return (
    <div ref={host} aria-hidden="true" style={{ position: 'relative', display: 'grid', placeItems: 'center', overflow: 'hidden', color: '#a9cfdb' }}>
      {!ready && <Logo size="min(70%, 220px)" />}
    </div>
  );
}
