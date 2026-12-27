import { useNavigate } from "react-router-dom";

import {
  Plus,
  Utensils,
  User,
  ShoppingCart,
  Package,
  LogOut,
} from "lucide-react";

export default function Sidebar({
  onNewChat,
  onLogout,
  onPrompt,
  disabled,
}) {
  const navigate = useNavigate();

  return (
    <aside className="sidebar">

      <div className="sidebar-brand">
        <Utensils size={27} />
        <span>Twiggy Genie</span>
      </div>

      <button
        className="new-chat-btn"
        onClick={onNewChat}
        disabled={disabled}
      >
        <Plus size={20} />
        New Chat
      </button>

      <p className="sidebar-label">QUICK ACTIONS</p>

      <button
        className="sidebar-btn"
        disabled={disabled}
        onClick={() => onPrompt("Show my cart")}
      >
        <ShoppingCart size={19} />
        My Cart
      </button>

      <button
        className="sidebar-btn"
        disabled={disabled}
        onClick={() => onPrompt("Track my order")}
      >
        <Package size={19} />
        Track Order
      </button>

      <p className="sidebar-label">ACCOUNT</p>

      <button
        className="sidebar-btn"
        disabled={disabled}
        onClick={() => navigate("/profile")}
      >
        <User size={19} />
        My Profile
      </button>

      <div className="sidebar-bottom">
        <p>Powered by AI + MCP</p>

        <button
          className="sidebar-btn"
          onClick={onLogout}
          disabled={disabled}
        >
          <LogOut size={19} />
          Logout
        </button>
      </div>

    </aside>
  );
}