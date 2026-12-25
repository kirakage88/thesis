import '@fontsource-variable/familjen-grotesk/wght.css';
import '@fontsource-variable/atkinson-hyperlegible-next/wght.css';
import './theme.css';
import { type ReactNode, StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { Guard } from './Guard';

export function start(app: ReactNode) {
  createRoot(document.getElementById('root')!).render(<StrictMode><Guard>{app}</Guard></StrictMode>);
}
