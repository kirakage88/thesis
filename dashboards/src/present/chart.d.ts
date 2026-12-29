export type Nodes = Record<string, [column: string, row: number, title: string, subtitle: string]>;
export type Chart = {
  go(id: string): void; next(): void; back(): void; peek(): void; overview(): void; render(): void; reset(): void;
  at(): string; isOut(): boolean;
  body(id: string): HTMLElement;
  subtitle(id: string, text: string): void;
};
export function makeChart(options: {
  nodes: Nodes;
  edges: [string, string, string?][];
  frames: [string, string[], number][];
  columns: Record<string, number>;
  colNames: [string, number, string][];
  labels: Record<string, string>;
  onEnter(id: string): void;
  onPause(): void;
}): Chart;
