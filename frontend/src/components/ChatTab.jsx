import { useRef, useState } from 'react';
import { Loader2, User, Bot, Send, PlusCircle } from 'lucide-react';
import { sendChatMessage } from '../api';
import { button, card, colors, buttonSecondary, input as inputStyle } from '../styles';
import CandidateCard from './CandidateCard';

export default function ChatTab() {
  const [messages, setMessages] = useState([]);
  const [prompt, setPrompt] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  // Il backend non espone (ancora) un endpoint per cancellare la history di
  // una sessione: "Nuova Chat" genera semplicemente un nuovo session_id
  // lato client. La vecchia sessione resta comunque in memoria sul backend
  // (RAM o Cosmos DB) finché non scade/viene sovrascritta.
  const sessionId = useRef(crypto.randomUUID());

  const newChat = () => {
    sessionId.current = crypto.randomUUID();
    setMessages([]);
    setPrompt('');
  };

  const sendMessage = async () => {
    if (!prompt.trim()) return;

    const currentPrompt = prompt;
    setPrompt('');

    setMessages((prev) => [...prev, { prompt: currentPrompt, response: null, candidates: null, loading: true }]);
    setChatLoading(true);

    try {
      // ChatResponse: { session_id, reply, candidates, timestamp }
      const data = await sendChatMessage(sessionId.current, currentPrompt);
      setMessages((prev) => prev.map((m, i) =>
        i === prev.length - 1
          ? { ...m, response: data.reply || 'Nessuna risposta', candidates: data.candidates, loading: false }
          : m
      ));
    } catch (e) {
      setMessages((prev) => prev.map((m, i) =>
        i === prev.length - 1 ? { ...m, response: e.message, loading: false } : m
      ));
    }

    setChatLoading(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div style={card}>
      {messages.length === 0 && (
        <p style={{ color: colors.textMuted }}>
          Chiedi all'assistente di trovare un profilo, es: <em>"Cerco un Data Engineer con esperienza in Spark e Azure Databricks"</em>
        </p>
      )}

      {messages.map((m, i) => (
        <div key={i} style={{ marginBottom: 24 }}>
          <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 12 }}>
            <div style={{ background: colors.primary, color: 'white', padding: 16, borderRadius: 18, maxWidth: '70%', display: 'flex', gap: 12, alignItems: 'center' }}>
              <User size={18} />
              {m.prompt}
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-start' }}>
            <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start', maxWidth: '85%' }}>
              <div
                style={{
                  flexShrink: 0,
                  width: 32,
                  height: 32,
                  borderRadius: '50%',
                  background: colors.neutralBg,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <Bot size={16} />
              </div>

              <div style={{ background: '#e2e8f0', padding: 16, borderRadius: 18, display: 'flex', flexDirection: 'column', gap: 12, minWidth: 0 }}>
                {m.loading ? (
                  <Loader2 className="animate-spin" size={18} />
                ) : (
                  <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.55, fontSize: 14 }}>
                    {m.response}
                  </div>
                )}

                {m.candidates && m.candidates.length > 0 && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: colors.textMuted, textTransform: 'uppercase', letterSpacing: 0.4, borderTop: '1px solid #cbd5e1', paddingTop: 10 }}>
                      Candidati trovati ({m.candidates.length})
                    </div>
                    {m.candidates.map((c, cIdx) => (
                      <CandidateCard key={cIdx} candidate={c} />
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      ))}

      <div style={{ display: 'flex', gap: 12, marginTop: 20 }}>
        <button style={buttonSecondary(false)} onClick={newChat}>
          <PlusCircle size={18} />
          Nuova Chat
        </button>
        <input
          style={inputStyle}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Scrivi un messaggio..."
        />

        <button style={button(true)} onClick={sendMessage} disabled={chatLoading || !prompt.trim()}>
          {chatLoading ? <Loader2 className="animate-spin" size={18} /> : <Send size={18} />}
        </button>
      </div>
    </div>
  );
}
