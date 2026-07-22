import { Mail, Phone, FileText } from 'lucide-react';
import { colors, chip } from '../styles';
import { toFileHref } from '../utils';

/**
 * Card di un candidato trovato (schema CandidateResult del backend).
 * Usata sia dalla tab "Cerca" (POST /search) sia dalla tab "Chat"
 * (i candidati eventualmente restituiti da POST /chat hanno lo stesso
 * identico schema), così la formattazione è garantita identica nelle due tab.
 */
export default function CandidateCard({ candidate }) {
  const fileHref = toFileHref(candidate.filepath);

  return (
    <div
      style={{
        background: '#fff',
        padding: 18,
        borderRadius: 16,
        border: '1px solid #e2e8f0',
        boxShadow: '0 4px 14px rgba(0,0,0,.04)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <span style={{ fontWeight: 700, fontSize: 16 }}>{candidate.candidate_name || 'Nome non rilevato'}</span>
        {candidate.relevance_score != null && (
          <span style={{ ...chip, color: colors.primary, borderColor: '#bfdbfe', background: '#eff6ff' }}>
            {Math.round(Math.max(0, Math.min(1, candidate.relevance_score)) * 100)}% rilevanza
          </span>
        )}
      </div>

      <div style={{ marginTop: 10, display: 'flex', flexWrap: 'wrap', gap: 8, fontSize: 13, color: colors.textMuted }}>
        <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
          <Mail size={14} /> {candidate.email || 'non trovata'}
        </span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
          <Phone size={14} /> {candidate.phone || 'non trovato'}
        </span>
      </div>

      <div style={{ marginTop: 10 }}>
        <a
          href={fileHref || undefined}
          target="_blank"
          rel="noreferrer"
          title={fileHref ? 'Apri il file' : undefined}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 4,
            fontSize: 13,
            fontWeight: 600,
            color: fileHref ? colors.primary : colors.textMuted,
            textDecoration: fileHref ? 'none' : 'none',
            pointerEvents: fileHref ? 'auto' : 'none',
          }}
        >
          <FileText size={14} /> {candidate.filename}
        </a>
        {fileHref && (
          <a
            href={fileHref}
            target="_blank"
            rel="noreferrer"
            style={{
              display: 'block',
              marginTop: 2,
              fontSize: 11,
              color: colors.textMuted,
              textDecoration: 'underline',
              wordBreak: 'break-all',
            }}
          >
            {candidate.filepath}
          </a>
        )}
      </div>

      {candidate.matched_snippet && (
        <p style={{ marginTop: 10, fontSize: 13, color: colors.textMuted, borderLeft: '3px solid #e2e8f0', paddingLeft: 10 }}>
          {candidate.matched_snippet}
        </p>
      )}
    </div>
  );
}
