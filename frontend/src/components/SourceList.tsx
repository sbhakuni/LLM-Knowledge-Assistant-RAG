import type { Source } from "../types";

export default function SourceList({ sources }: { sources: Source[] }) {
  if (sources.length === 0) return null;
  return (
    <div className="sources">
      <div className="sources-title">Sources</div>
      {sources.map((s, i) => (
        <details key={`${s.source}-${i}`}>
          <summary>
            {s.source} &gt; {s.section}
          </summary>
          <pre>{s.snippet}</pre>
        </details>
      ))}
    </div>
  );
}
