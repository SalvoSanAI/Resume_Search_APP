import { useState } from 'react';
import { Loader2, Search, Sparkles } from 'lucide-react';
import { searchResumes } from '../api';
import { button, card, colors, overlayBackdrop, overlayBox, textarea, chip } from '../styles';
import CandidateCard from './CandidateCard';

// Deve restare allineato ai vincoli di SearchRequest nel backend
// (app/models/schemas.py): job_description min_length=10, top_k tra 1 e 50.
const MIN_JOB_DESCRIPTION_LENGTH = 10;
const MIN_TOP_K = 1;
const MAX_TOP_K = 50;

export default function SearchTab() {
  const [jobDescription, setJobDescription] = useState('');
  const [topK, setTopK] = useState(8);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);

  const trimmedDescription = jobDescription.trim();
  const isDescriptionTooShort = trimmedDescription.length > 0 && trimmedDescription.length < MIN_JOB_DESCRIPTION_LENGTH;

  const handleSearch = async () => {
    if (!trimmedDescription) return;

    if (trimmedDescription.length < MIN_JOB_DESCRIPTION_LENGTH) {
      setErrorMessage(`Descrivi la posizione con almeno ${MIN_JOB_DESCRIPTION_LENGTH} caratteri (attualmente ${trimmedDescription.length}).`);
      return;
    }

    // Il numero non è vincolato dagli attributi HTML min/max se l'utente
    // digita direttamente un valore fuori range: lo limitiamo qui prima di
    // inviarlo, così non arriva mai un top_k non valido al backend.
    const safeTopK = Math.min(MAX_TOP_K, Math.max(MIN_TOP_K, Number.isFinite(topK) && topK ? topK : 8));

    setLoading(true);
    setErrorMessage(null);
    try {
      // SearchResponse: { position_searched, keywords_used, total_matches, candidates[] }
      const data = await searchResumes(trimmedDescription, safeTopK);
      setResult(data);
    } catch (e) {
      setErrorMessage(e.message);
      setResult(null);
    }
    setLoading(false);
  };

  return (
    <div style={card}>
      <h2>Cerca candidati</h2>
      <p style={{ color: colors.textMuted, marginTop: 4 }}>
        Descrivi la posizione lavorativa: le parole chiave verranno estratte automaticamente
        e usate per trovare i CV più pertinenti tra quelli caricati.
      </p>

      <textarea
        style={{ ...textarea, marginTop: 16, width: '100%' }}
        value={jobDescription}
        onChange={(e) => setJobDescription(e.target.value)}
        placeholder="Es: Cerchiamo un Senior Backend Developer Python con esperienza in FastAPI, Azure e sistemi distribuiti..."
        rows={4}
      />
      {isDescriptionTooShort && (
        <p style={{ color: colors.error, fontSize: 12, marginTop: 4 }}>
          Minimo {MIN_JOB_DESCRIPTION_LENGTH} caratteri (attualmente {trimmedDescription.length}).
        </p>
      )}

      <div style={{ marginTop: 12, display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
        <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 14, color: colors.textMuted }}>
          Numero risultati
          <input
            type="number"
            min={MIN_TOP_K}
            max={MAX_TOP_K}
            value={topK}
            onChange={(e) => setTopK(Number(e.target.value))}
            style={{ width: 64, padding: 8, borderRadius: 10, border: '1px solid #cbd5e1' }}
          />
        </label>

        <button
          style={button(true)}
          onClick={handleSearch}
          disabled={!trimmedDescription || isDescriptionTooShort || loading}
        >
          <Search size={18} /> Cerca
        </button>
      </div>


      {loading && (
        <div style={overlayBackdrop}>
          <div style={overlayBox}>
            <Loader2 className="animate-spin" size={48} color={colors.primary} />
            <h2 style={{ marginTop: 20, fontSize: 22, fontWeight: 800 }}>Ricerca in corso</h2>
            <p style={{ color: colors.textMuted }}>
              Estrazione parole chiave e retrieval dei CV pertinenti...
            </p>
          </div>
        </div>
      )}

      {errorMessage && (
        <div style={{ marginTop: 20, padding: 16, borderRadius: 14, background: colors.errorBg, color: colors.error }}>
          {errorMessage}
        </div>
      )}

      {result && (
        <div style={{ marginTop: 24 }}>
          <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
            <h3 style={{ margin: 0 }}>{result.position_searched}</h3>
            <span style={{ color: colors.textMuted, fontSize: 14 }}>
              {result.total_matches} candidat{result.total_matches === 1 ? 'o' : 'i'} trovat{result.total_matches === 1 ? 'o' : 'i'}
            </span>
          </div>

          {result.keywords_used?.length > 0 && (
            <div style={{ marginTop: 10, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {result.keywords_used.map((kw) => (
                <span key={kw} style={{ ...chip, color: colors.accent, borderColor: '#ddd6fe', background: '#f5f3ff' }}>
                  <Sparkles size={11} /> {kw}
                </span>
              ))}
            </div>
          )}

          <div style={{ marginTop: 20, display: 'flex', flexDirection: 'column', gap: 12 }}>
            {result.candidates.length === 0 && (
              <p style={{ color: colors.textMuted }}>Nessun candidato pertinente trovato.</p>
            )}

            {result.candidates.map((c, idx) => (
              <CandidateCard key={`${c.filepath}-${idx}`} candidate={c} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
