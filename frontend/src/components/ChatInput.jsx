import { useState } from "react";
import { Send } from "lucide-react";

export default function ChatInput({ onSend, loading }) {
  const [text, setText] = useState("");

  const submit = (e) => {
    e.preventDefault();

    if (!text.trim() || loading) return;

    onSend(text.trim());
    setText("");
  };

  return (
    <form className="chat-input" onSubmit={submit}>
      <textarea
        placeholder="What would you like to eat?"
        value={text}
        onChange={(e) => setText(e.target.value)}
        maxLength={4000}
        rows={1}
        disabled={loading}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            submit(e);
          }
        }}
      />

      <button
        type="submit"
        disabled={loading || !text.trim()}
        className="send-btn"
      >
        <Send size={21} />
      </button>
    </form>
  );
}