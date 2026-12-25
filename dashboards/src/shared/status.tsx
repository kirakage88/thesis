import { Check, CircleDashed, OctagonAlert, TriangleAlert, WifiOff } from 'lucide-react';

export const STATUS = {
  normal: { label: 'Normal', Icon: Check },
  watch: { label: 'Watch', Icon: TriangleAlert },
  alert: { label: 'Alert', Icon: OctagonAlert },
  /** Readings arrive, but there is no model yet or a sensor is missing. */
  unscored: { label: 'No score', Icon: CircleDashed },
  offline: { label: 'Offline', Icon: WifiOff },
} as const;
export type Status = keyof typeof STATUS;

export function StatusBadge({ status }: { status: Status }) {
  const { label, Icon } = STATUS[status];
  return <p className="status" data-status={status}><span><Icon size={16} strokeWidth={2.4} /></span>{label}</p>;
}
