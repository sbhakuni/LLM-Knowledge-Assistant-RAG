import { useState, type FormEvent } from "react";

interface Props {
  disabled: boolean;
  onSend: (question: string) => void;
}

export default function ChatInput({ disabled, onSend }: Props) {
  const [text, setText] = useState("");

  function submit(e: FormEvent) {
    e.preventDefault();
    const q = text.trim();
    if (!q) return;
    setText("");
    onSend(q);
  }

  return (
    <form className="chat-input" onSubmit={submit}>
      <input
        value={text}
        onChange={(e) => setText(e.target.value)}
        maxLength={1000}
        placeholder="Ask about a calculation, an error, a deployment..."
        autoFocus
      />
      <button type="submit" disabled={disabled}>
        Ask
      </button>
    </form>
  );
}
