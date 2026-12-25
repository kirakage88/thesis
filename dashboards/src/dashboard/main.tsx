import { ONLINE } from '../shared/online';
import { start } from '../shared/start';
import { startCloud } from './cloud';
import { Dashboard } from './Dashboard';
import { DEMO, startDemo } from './live';

if (ONLINE) void startCloud();
else if (DEMO) startDemo();
start(<Dashboard />);
