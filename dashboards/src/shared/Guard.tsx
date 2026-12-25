import { RotateCw } from 'lucide-react';
import { Component, type ReactNode } from 'react';

/** Without this, an error in one card would leave the whole page blank. React prints the error in the console. */
export class Guard extends Component<{ children: ReactNode }, { broken: boolean }> {
  state = { broken: false };
  static getDerivedStateFromError() { return { broken: true }; }
  render() {
    if (!this.state.broken) return this.props.children;
    return (
      <main role="alert" style={{ minHeight: '100dvh', display: 'grid', placeContent: 'center', justifyItems: 'center', gap: 16, padding: 24, textAlign: 'center' }}>
        <h1>Something went wrong</h1>
        <p>The page could not be shown.</p>
        <button className="button main" onClick={() => location.reload()}><RotateCw size={20} />Reload</button>
      </main>
    );
  }
}
