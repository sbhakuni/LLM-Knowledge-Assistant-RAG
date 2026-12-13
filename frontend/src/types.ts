export interface Source {
  source: string;
  section: string;
  url: string;
  snippet: string;
}

export interface AskResponse {
  answer: string | null;
  note: string | null;
  sources: Source[];
}

export interface Message {
  id: number;
  role: "user" | "assistant";
  text: string;
  sources?: Source[];
  error?: boolean;
}
