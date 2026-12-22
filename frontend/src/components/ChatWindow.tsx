import { useEffect, useRef } from "react";
import type { Message } from "../types";
import Feedback from "./Feedback";
import SourceList from "./SourceList";

const EXAMPLES = [
  "Why does the risk calculation service fail with a timeout error?",
  "How do I deploy the service to QA?",
  "Which table contains counterparty exposure data?",
  "Which filters exclude a trade from the exposure calculation?",
];

interface Props {
  messages: Message[];
  loading: boolean;
  onExample: (question: string) => void;
}

export default function ChatWindow({ messages, loading, onExample }: Props) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  return (
    <div className="chat-window">
      {messages.length === 0 && (
        <div className="examples">
          <p>Try a question:</p>
          {EXAMPLES.map((q) => (
            <button key={q} className="example" onClick={() => onExample(q)} disabled={loading}>
              {q}
            </button>
          ))}
        </div>
      )}
      {messages.map((m) => (
        <div key={m.id} className={`msg ${m.role}${m.error ? " error" : ""}`}>
          <div className="msg-text">{m.text}</div>
          {m.sources && <SourceList sources={m.sources} />}
          {m.queryId && <Feedback queryId={m.queryId} />}
        </div>
      ))}
      {loading && <div className="msg assistant">Searching...</div>}
      <div ref={endRef} />
    </div>
  );
}
