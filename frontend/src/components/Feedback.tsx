import { useState } from "react";
import { sendFeedback } from "../api";

type Rating = "up" | "down";

export default function Feedback({ queryId }: { queryId: string }) {
  const [rated, setRated] = useState<Rating | null>(null);
  const [failed, setFailed] = useState(false);

  async function rate(rating: Rating) {
    setFailed(false);
    try {
      await sendFeedback(queryId, rating);
      setRated(rating);
    } catch {
      setFailed(true);
    }
  }

  if (rated) return <div className="feedback">Thanks for the feedback.</div>;
  return (
    <div className="feedback">
      <span>Was this helpful?</span>
      <button className="thumb" aria-label="Helpful" onClick={() => rate("up")}>
        👍
      </button>
      <button className="thumb" aria-label="Not helpful" onClick={() => rate("down")}>
        👎
      </button>
      {failed && <span className="feedback-error">Could not save, try again.</span>}
    </div>
  );
}
