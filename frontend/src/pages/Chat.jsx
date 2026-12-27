import { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { Bot, Sparkles } from "lucide-react";

import { useAuth } from "../context/AuthContext";
import api from "../services/api";

import Sidebar from "../components/Sidebar";
import ChatMessage from "../components/ChatMessage";
import ChatInput from "../components/ChatInput";

import "../chat.css";

const suggestions = [
  "Find vegetarian food under ₹300",
  "Find the fastest delivery restaurant",
  "Suggest a healthy dinner under ₹500",
  "Show my cart",
];

export default function Chat() {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const busy = useRef(false);
  const bottomRef = useRef(null);

  const { logout } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  const sendMessage = async (text) => {
    if (!text.trim() || busy.current) return;

    busy.current = true;
    setLoading(true);

    setMessages((prev) => [
      ...prev,
      {
        role: "user",
        content: text,
      },
    ]);

    try {
      const res = await api.post("/api/chat", {
        message: text,
      });

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.data.reply,
          trace: res.data.tool_trace || [],
          latency: res.data.latency_ms,
        },
      ]);
    } catch (err) {
      if (err.response?.status === 401) {
        logout();
        navigate("/login");
        return;
      }

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            "Unable to complete the request. Check your cart or order status before retrying.",
        },
      ]);
    } finally {
      busy.current = false;
      setLoading(false);
    }
  };

  const newChat = async () => {
    if (busy.current) return;

    busy.current = true;
    setLoading(true);

    try {
      await api.post("/api/chat/reset");
      setMessages([]);
    } catch {
      alert("Unable to reset conversation.");
    } finally {
      busy.current = false;
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await api.post("/api/chat/reset");
    } catch {
      // Continue with local logout.
    } finally {
      logout();
      navigate("/login");
    }
  };

  return (
    <div className="chat-layout">
      <Sidebar
        onNewChat={newChat}
        onLogout={handleLogout}
        onPrompt={sendMessage}
        disabled={loading}
      />

      <main className="chat-main">
        <header className="chat-header">
          <div>
            <h2>Twiggy Genie</h2>
            <span>Intelligent Food Ordering Assistant</span>
          </div>

          <div className="mcp-badge">
            <Sparkles size={16} />
            MCP Powered
          </div>
        </header>

        <section className="chat-messages">
          {messages.length === 0 && (
            <div className="welcome-screen">
              <div className="welcome-icon">
                <Bot size={45} />
              </div>

              <h1>What are you craving today?</h1>

              <p>
                Discover food, compare restaurants,
                and place orders using natural language.
              </p>

              <div className="suggestions">
                {suggestions.map((text) => (
                  <button
                    key={text}
                    onClick={() => sendMessage(text)}
                    disabled={loading}
                  >
                    {text}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, i) => (
            <ChatMessage key={i} message={message} />
          ))}

          {loading && (
            <div className="thinking">
              <Bot size={22} />
              Genie is working...
              <span className="typing-dots">•••</span>
            </div>
          )}

          <div ref={bottomRef} />
        </section>

        <footer className="chat-footer">
          <ChatInput
            onSend={sendMessage}
            loading={loading}
          />

          <p>
            AI-powered food ordering · Confirm before ordering
          </p>
        </footer>
      </main>
    </div>
  );
}