import { Activity, LayoutDashboard, PencilLine, Play } from 'lucide-react';
import { useState, useSyncExternalStore } from 'react';
import { Logo } from '../shared/Logo';
import { Tabs } from '../shared/Tabs';
import { ThemeButton } from '../shared/ThemeButton';
import type { LoggerApi } from './api';
import { ConnectionDialog } from './ConnectionDialog';
import type { EditApi } from './editApi';
import { EditTrials } from './EditTrials';
import { Live } from './Live';
import css from './logger.module.css';
import { Record } from './Record';

const TABS = [
  { id: 'record', label: 'Record', icon: <Play size={20} /> },
  { id: 'edit', label: 'Edit trials', icon: <PencilLine size={20} /> },
  { id: 'live', label: 'Live', icon: <Activity size={20} /> },
] as const;

const NOTE = { real: '', preview: 'Preview, nothing is recorded', simulation: 'Simulation, nothing is kept' };

export function Logger({ api, edit }: { api: LoggerApi; edit: EditApi }) {
  const { mode } = useSyncExternalStore(api.subscribe, api.getState);
  const [tab, setTab] = useState<(typeof TABS)[number]['id']>('record');
  return (
    <div className={css.page}>
      <header className={css.top}>
        <a className={css.logo} href="/" aria-label="Style sheet"><Logo size="100%" /></a>
        <div className={css.title}><h1>Trial logger</h1>{mode && <p className="small">{NOTE[mode]}</p>}</div>
        <Tabs label="Logger" tabs={TABS} current={tab} onChange={setTab} className={css.tabs} />
        <ThemeButton />
        <a className="round" href="/dashboard/" aria-label="Dashboard" title="Dashboard"><LayoutDashboard size={20} /></a>
      </header>
      <main className={css.view} role="tabpanel" id="tabpanel" aria-labelledby={`tab-${tab}`}>
        {tab === 'record' && <Record api={api} />}
        {tab === 'edit' && <EditTrials api={api} edit={edit} />}
        {tab === 'live' && <Live api={api} />}
      </main>
      <ConnectionDialog api={api} editing={tab === 'edit'} onEdit={() => setTab('edit')} />
    </div>
  );
}
