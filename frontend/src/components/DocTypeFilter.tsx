const TYPES: [string, string][] = [
  ["", "All documents"],
  ["architecture", "Architecture"],
  ["api", "API"],
  ["runbooks", "Runbooks"],
  ["errors", "Errors"],
  ["troubleshooting", "Troubleshooting"],
  ["database", "Database"],
  ["postmortems", "Postmortems"],
  ["jenkins", "Jenkins"],
  ["code", "Source code"],
];

interface Props {
  value: string;
  onChange: (value: string) => void;
}

export default function DocTypeFilter({ value, onChange }: Props) {
  return (
    <label className="filter">
      Search in
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {TYPES.map(([id, label]) => (
          <option key={id} value={id}>
            {label}
          </option>
        ))}
      </select>
    </label>
  );
}
