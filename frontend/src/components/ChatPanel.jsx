import { useEffect, useRef, useState, useCallback } from 'react';
import { FiSend, FiPlus, FiMessageSquare } from 'react-icons/fi';
import ReactMarkdown from 'react-markdown';
import {
  getConversations,
  getConversationMessages,
  createConversation,
  sendMessage,
} from '../api/client';

const SUGGESTIONS = [
  "Find me 3-bedroom homes under $500K in Austin",
  "What's the market trend in Denver?",
  "Draft a follow-up email for my buyer client",
  "Generate a listing description for 123 Oak St",
];

export default function ChatPanel({ chatContext }) {
  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  // Load conversations list
  useEffect(() => {
    getConversations()
      .then((data) => setConversations(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, []);

  // Load messages when active conversation changes
  useEffect(() => {
    if (!activeConvId) { setMessages([]); return; }
    getConversationMessages(activeConvId)
      .then((data) => setMessages(Array.isArray(data) ? data : []))
      .catch(() => setMessages([]));
  }, [activeConvId]);

  useEffect(scrollToBottom, [messages, sending, scrollToBottom]);

  // Apply chat context from navigation
  useEffect(() => {
    if (chatContext) setInput(chatContext);
  }, [chatContext]);

  async function handleNewConversation() {
    try {
      const conv = await createConversation('New conversation');
      setConversations((prev) => [conv, ...prev]);
      setActiveConvId(conv.id);
      setMessages([]);
    } catch {
      // If backend is down, create a temporary local conversation
      const id = `local-${Date.now()}`;
      const conv = { id, title: 'New conversation', created_at: new Date().toISOString() };
      setConversations((prev) => [conv, ...prev]);
      setActiveConvId(id);
      setMessages([]);
    }
  }

  async function handleSend(text) {
    const msg = (text || input).trim();
    if (!msg || sending) return;

    let convId = activeConvId;
    if (!convId) {
      try {
        const conv = await createConversation(msg.slice(0, 60));
        setConversations((prev) => [conv, ...prev]);
        convId = conv.id;
        setActiveConvId(conv.id);
      } catch {
        convId = `local-${Date.now()}`;
        const conv = { id: convId, title: msg.slice(0, 60), created_at: new Date().toISOString() };
        setConversations((prev) => [conv, ...prev]);
        setActiveConvId(convId);
      }
    }

    const userMsg = { role: 'user', content: msg, created_at: new Date().toISOString() };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setSending(true);

    try {
      const res = await sendMessage(convId, msg);
      const assistantMsg = {
        role: 'assistant',
        content: res.response,
        agent_used: res.agent_used,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);
      if (res.conversation_id && res.conversation_id !== convId) {
        setActiveConvId(res.conversation_id);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: 'Sorry, I could not reach the AI service. Please try again.', created_at: new Date().toISOString() },
      ]);
    } finally {
      setSending(false);
    }
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  const showSuggestions = messages.length === 0 && !sending;

  return (
    <div className="chat-layout">
      {/* Conversation sidebar */}
      <div className="chat-sidebar">
        <div className="chat-sidebar__header">
          <button className="btn btn--primary btn--sm" style={{ width: '100%' }} onClick={handleNewConversation}>
            <FiPlus /> New Chat
          </button>
        </div>
        <div className="chat-sidebar__list">
          {conversations.map((c) => (
            <button
              key={c.id}
              className={`chat-sidebar__item${c.id === activeConvId ? ' chat-sidebar__item--active' : ''}`}
              onClick={() => setActiveConvId(c.id)}
            >
              <div className="chat-sidebar__item-title">{c.title || 'Untitled'}</div>
              <div className="chat-sidebar__item-date">
                {c.created_at ? new Date(c.created_at).toLocaleDateString() : ''}
              </div>
            </button>
          ))}
          {conversations.length === 0 && (
            <div style={{ padding: 20, textAlign: 'center', color: '#9aa3b1', fontSize: 13 }}>
              No conversations yet
            </div>
          )}
        </div>
      </div>

      {/* Main chat area */}
      <div className="chat-main">
        {showSuggestions ? (
          <div className="suggested-prompts">
            <FiMessageSquare style={{ fontSize: 40, color: '#c9a84c' }} />
            <h3>How can I help you today?</h3>
            <p>Ask me about properties, market trends, clients, or anything real estate.</p>
            <div className="suggested-prompts__grid">
              {SUGGESTIONS.map((s) => (
                <button key={s} className="suggested-prompt-btn" onClick={() => handleSend(s)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="chat-messages">
            {messages.map((m, i) => (
              <div key={i} className={`chat-message chat-message--${m.role}`}>
                <div>
                  <div className={`chat-bubble chat-bubble--${m.role}`}>
                    {m.role === 'assistant' ? (
                      <ReactMarkdown>{m.content}</ReactMarkdown>
                    ) : (
                      m.content
                    )}
                  </div>
                  {m.agent_used && (
                    <div className="chat-agent">
                      <span className="badge badge--agent">{m.agent_used}</span>
                    </div>
                  )}
                </div>
              </div>
            ))}
            {sending && (
              <div className="typing-dots">
                <span /><span /><span />
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}

        <div className="chat-input-area">
          <input
            type="text"
            placeholder="Ask your AI broker assistant..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={sending}
          />
          <button className="chat-send-btn" onClick={() => handleSend()} disabled={sending || !input.trim()}>
            <FiSend />
          </button>
        </div>
      </div>
    </div>
  );
}
