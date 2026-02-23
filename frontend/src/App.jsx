import { useState } from "react";
import { Toaster } from "react-hot-toast";
import { BarChart2, MessageSquare, FolderOpen, Activity } from "lucide-react";
import Chat from "./components/Chat";
import Dashboard from "./components/Dashboard";
import FileManager from "./components/FileManager";
import "./index.css";

const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: BarChart2 },
  { id: "chat", label: "AI Chat", icon: MessageSquare },
  { id: "files", label: "File Manager", icon: FolderOpen },
];

export default function App() {
  const [activePage, setActivePage] = useState("dashboard");

  const renderPage = () => {
    switch (activePage) {
      case "dashboard": return <Dashboard />;
      case "chat": return <Chat />;
      case "files": return <FileManager />;
      default: return <Dashboard />;
    }
  };

  return (
    <div className="app-layout">
      <Toaster position="top-right" />

      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <h2>
            🤖 Sales RAG
            <span>AI</span>
          </h2>
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
            <div
              key={id}
              className={`nav-item ${activePage === id ? "active" : ""}`}
              onClick={() => setActivePage(id)}
            >
              <Icon size={18} />
              {label}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="status-badge">
            <div className="status-dot" />
            AI Engine Online
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content">
        {renderPage()}
      </main>
    </div>
  );
}