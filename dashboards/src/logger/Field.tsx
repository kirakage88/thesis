import css from './logger.module.css';

interface Props { label: string; width: number; value?: string; onClick?: () => void; disabled?: boolean }

/** A labelled box. Without a value it shows a grey bar. With onClick it is a button. */
export function Field({ label, width, value, onClick, disabled }: Props) {
  const inside = value ? <span className={css.value} title={value}>{value}</span> : <i className="blank" style={{ width: `${width}%` }} />;
  return (
    <div className={css.field}><span>{label}</span>
      {onClick ? <button type="button" className={css.box} onClick={onClick} disabled={disabled} aria-label={`${label}: ${value || 'blank'}. Change`}>{inside}</button> : <div>{inside}</div>}
    </div>
  );
}
