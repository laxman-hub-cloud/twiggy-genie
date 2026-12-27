import { Bot, User } from "lucide-react";
import ToolTrace from "./ToolTrace";

export default function ChatMessage({ message }) {
  const isUser = message.role === "user";

  return (
    <div className={`message-row ${isUser ? "user-row" : ""}`}>
      <div className={`avatar ${isUser ? "user-avatar" : ""}`}>
        {isUser ? <User size={20} /> : <Bot size={20} />}
      </div>

      <div className="message-content">
        <div className="message-name">
          {isUser ? "You" : "Twiggy Genie"}
        </div>

        <div className={`message-bubble ${isUser ? "user-bubble" : ""}`}>
          {message.content}
        </div>

        {!isUser && message.trace?.length > 0 && (
          <ToolTrace
            trace={message.trace}
            latency={message.latency}
          />
        )}
      </div>
    </div>
  );
}