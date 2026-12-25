import { start } from '../shared/start';
import { Dashboard } from './Dashboard';
import { DEMO, startDemo } from './live';

if (DEMO) startDemo();
start(<Dashboard />);
