import { useEffect, useState } from 'react';
import { Upload, Search, MessageSquare } from 'lucide-react';
import { checkHealth } from './api';
import { button, colors } from './styles';
import UploadTab from './components/UploadTab';
import SearchTab from './components/SearchTab';
import ChatTab from './components/ChatTab';

export default function App() {
  const [tab, setTab] = useState('upload');
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    checkHealth()
      .then((data) => { if (!cancelled) setHealth(data); })
      .catch(() => { if (!cancelled) setHealthError(true); });
    return () => { cancelled = true; };
  }, []);

  return (
    <div style={{ padding: 40, minHeight: '100vh', background: colors.bg }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h1 style={{ fontSize: 38, fontWeight: 800, margin: 0 }}>Resume Search</h1>
          <p style={{ color: colors.textMuted, marginTop: 6 }}>
            Trova i candidati più adatti a una posizione a partire dai CV caricati
          </p>
        </div>

        {health && (
          <span style={{ fontSize: 12, fontWeight: 700, color: colors.success, background: colors.successBg, border: `1px solid ${colors.successBorder}`, padding: '6px 12px', borderRadius: 20 }}>
            ● Online · {health.retrieval_mode} / {health.memory_mode}
          </span>
        )}
        {healthError && (
          <span style={{ fontSize: 12, fontWeight: 700, color: colors.error, background: colors.errorBg, border: `1px solid ${colors.errorBorder}`, padding: '6px 12px', borderRadius: 20 }}>
            ● Backend non raggiungibile
          </span>
        )}
      </div>

      <div style={{ display: 'flex', gap: 16, marginTop: 20, flexWrap: 'wrap' }}>
        <button style={button(tab === 'upload')} onClick={() => setTab('upload')}>
          <Upload size={18} /> Upload
        </button>
        <button style={button(tab === 'search')} onClick={() => setTab('search')}>
          <Search size={18} /> Cerca
        </button>
        <button style={button(tab === 'chat')} onClick={() => setTab('chat')}>
          <MessageSquare size={18} /> Chat
        </button>
      </div>

      {tab === 'upload' && <UploadTab />}
      {tab === 'search' && <SearchTab />}
      {tab === 'chat' && <ChatTab />}
    </div>
  );
}
