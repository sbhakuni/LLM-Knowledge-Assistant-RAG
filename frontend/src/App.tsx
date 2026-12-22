import { useState } from "react";
import { ask } from "./api";
import ChatInput from "./components/ChatInput";
import ChatWindow from "./components/ChatWindow";
import DocTypeFilter from "./components/DocTypeFilter";
import type { Message } from "./types";
import "./App.css";

let nextId = 1;

export default function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [docType, setDocType] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSend(question: string) {
    setMessages((m) => [...m, { id: nextId++, role: "user", text: question }]);
    setLoading(true);
    try {
      const data = await ask(question, docType);
      setMessages((m) => [
        ...m,
        { id: nextId++, role: "assistant", text: data.answer ?? data.note ?? "", sources: data.sources, queryId: data.id },
      ]);
    } catch (e) {
      const text = e instanceof Error ? e.message : "Request failed";
      setMessages((m) => [...m, { id: nextId++, role: "assistant", text, error: true }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="app">
      <header className="app-header">
        <h1>Knowledge Assistant</h1>
        <DocTypeFilter value={docType} onChange={setDocType} />
      </header>
      <ChatWindow messages={messages} loading={loading} onExample={handleSend} />
      <ChatInput disabled={loading} onSend={handleSend} />
    </main>
  );
}
