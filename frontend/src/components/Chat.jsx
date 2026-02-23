import { useState, useRef, useEffect } from "react";
import { Send, Trash2, Download, Bot, User, Loader } from "lucide-react";
import axios from "axios";
import toast from "react-hot-toast";

const API = "http://localhost:8000/api";
const SESSION_ID = "user_session_001";

export default function Chat() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "👋 Hello! I'm your AI Sales Assistant. Upload your business files and ask me anything — sales data, reports, analytics, and more!",
      timestamp: new Date().toISOString(),
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    const question = input.trim();
    if (!question || loading) return;

    // Add user message
    const userMsg = {
      role: "user",
      content: question,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    // Add empty assistant message for streaming
    const assistantMsg = {
      role: "assistant",
      content: "",
      timestamp: new Date().toISOString(),
      loading: true,
    };
    setMessages((prev) => [...prev, assistantMsg]);

    try {
      // Use streaming endpoint
      const response = await fetch(`${API}/query/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          session_id: SESSION_ID,
          stream: true,
        }),
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let fullAnswer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        fullAnswer += chunk;

        // Update last message with streaming content
        setMessages((prev) => {
          const updated = [...prev];
          updated[updated.length - 1] = {
            role: "assistant",
            content: fullAnswer,
            timestamp: new Date().toISOString(),
            loading: false,
          };
          return updated;
        });
      }
    } catch (error) {
      toast.error("Failed to get response. Is the backend running?");
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: "assistant",
          content: "❌ Error connecting to AI. Make sure the backend is running on port 8000.",
          timestamp: new Date().toISOString(),
          loading: false,
        };
        return updated;
      });
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const clearChat = async () => {
    try {
      await axios.post(`${API}/history/clear`, { session_id: SESSION_ID });
      setMessages([{
        role: "assistant",
        content: "Chat cleared! Ask me anything about your sales data. 😊",
        timestamp: new Date().toISOString(),
      }]);
      toast.success("Chat cleared!");
    } catch {
      toast.error("Failed to clear chat");
    }
  };

  const exportPDF = async () => {
    try {
      toast.loading("Generating PDF...");
      const response = await axios.get(`${API}/export/pdf/${SESSION_ID}`, {
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", "chat_export.pdf");
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast.dismiss();
      toast.success("PDF downloaded!");
    } catch {
      toast.dismiss();
      toast.error("Export failed. Have a conversation first!");
    }
  };

  const exportDOCX = async () => {
    try {
      toast.loading("Generating DOCX...");
      const response = await axios.get(`${API}/export/docx/${SESSION_ID}`, {
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", "chat_export.docx");
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast.dismiss();
      toast.success("DOCX downloaded!");
    } catch {
      toast.dismiss();
      toast.error("Export failed. Have a conversation first!");
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Header */}
      <div className="page-header">
        <Bot size={22} color="#1a56db" />
        <h1>AI Sales Assistant</h1>
        <div style={{ marginLeft: "auto", display: "flex", gap: "8px" }}>
          <button className="btn btn-secondary" onClick={exportDOCX}>
            <Download size={15} /> DOCX
          </button>
          <button className="btn btn-secondary" onClick={exportPDF}>
            <Download size={15} /> PDF
          </button>
          <button className="btn btn-danger" onClick={clearChat}>
            <Trash2 size={15} /> Clear
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="chat-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`message ${msg.role}`}>
            <div className="message-avatar">
              {msg.role === "user" ? <User size={18} /> : "🤖"}
            </div>
            <div>
              <div className="message-bubble">
                {msg.loading ? (
                  <div className="typing-indicator">
                    <span /><span /><span />
                  </div>
                ) : (
                  <span style={{ whiteSpace: "pre-wrap" }}>{msg.content}</span>
                )}
              </div>
              <div style={{ fontSize: "11px", color: "var(--gray-400)", marginTop: "4px", paddingLeft: "4px" }}>
                {new Date(msg.timestamp).toLocaleTimeString()}
              </div>
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="chat-input-area">
        <textarea
          className="chat-input"
          placeholder="Ask anything about your sales data... (Press Enter to send)"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
          rows={1}
        />
        <button
          className="btn btn-primary"
          onClick={sendMessage}
          disabled={loading || !input.trim()}
          style={{ height: "48px", padding: "0 20px" }}
        >
          {loading ? <Loader size={18} className="spin" /> : <Send size={18} />}
        </button>
      </div>
    </div>
  );
}