import { useState } from 'react';
import { Loader2, Upload, CheckCircle, XCircle, FileText, User } from 'lucide-react';
import { uploadResumes } from '../api';
import { button, card, colors, overlayBackdrop, overlayBox, statusCard, chip } from '../styles';

const STATUS_META = {
  indexed: { label: 'Nuovo', color: colors.success },
  reindexed: { label: 'Aggiornato', color: colors.primary },
  unchanged: { label: 'Invariato', color: colors.textMuted },
  error: { label: 'Errore', color: colors.error },
};

export default function UploadTab() {
  const [files, setFiles] = useState(null);
  const [loading, setLoading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);

  const handleUpload = async () => {
    if (!files || files.length === 0) return;

    setLoading(true);
    setErrorMessage(null);
    try {
      // UploadResponse: { total_files, indexed, reindexed, unchanged, failed, results[] }
      const data = await uploadResumes(files);
      setUploadResult(data);
    } catch (e) {
      setErrorMessage(e.message);
      setUploadResult(null);
    }
    setLoading(false);
  };

  const failedResults = uploadResult?.results?.filter((r) => r.status === 'error') || [];
  const isFullySuccessful = uploadResult && uploadResult.failed === 0;

  return (
    <div style={card}>
      <h2>Upload CV</h2>
      <p style={{ color: colors.textMuted, marginTop: 4 }}>
        Sono ammessi solo file PDF e DOCX. È possibile selezionarne più di uno.
      </p>

      <div style={{ marginTop: 16, display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
        <input
          type="file"
          multiple
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          onChange={(e) => setFiles(e.target.files)}
        />
        <button style={button(true)} onClick={handleUpload} disabled={!files || loading}>
          <Upload size={18} /> Carica File
        </button>
      </div>

      {loading && (
        <div style={overlayBackdrop}>
          <div style={overlayBox}>
            <Loader2 className="animate-spin" size={48} color={colors.primary} />
            <h2 style={{ marginTop: 20, fontSize: 22, fontWeight: 800 }}>Elaborazione file</h2>
            <p style={{ color: colors.textMuted }}>
              Upload, estrazione testo e indicizzazione in corso...
            </p>
          </div>
        </div>
      )}

      {errorMessage && (
        <div style={statusCard(false)}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, fontWeight: 700, fontSize: 20 }}>
            <XCircle color={colors.error} /> Upload non riuscito
          </div>
          <p style={{ marginTop: 12 }}>{errorMessage}</p>
        </div>
      )}

      {uploadResult && (
        <div style={statusCard(isFullySuccessful)}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, fontWeight: 700, fontSize: 22 }}>
            {isFullySuccessful ? <CheckCircle color={colors.success} /> : <XCircle color={colors.error} />}
            {isFullySuccessful ? 'Upload completato' : 'Upload completato con errori'}
          </div>

          <div style={{ marginTop: 16, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <span style={chip}>File totali: {uploadResult.total_files}</span>
            <span style={{ ...chip, color: colors.success }}>Nuovi: {uploadResult.indexed}</span>
            <span style={{ ...chip, color: colors.primary }}>Aggiornati: {uploadResult.reindexed}</span>
            <span style={chip}>Invariati: {uploadResult.unchanged}</span>
            {uploadResult.failed > 0 && (
              <span style={{ ...chip, color: colors.error }}>Falliti: {uploadResult.failed}</span>
            )}
          </div>

          <div style={{ marginTop: 20, display: 'flex', flexDirection: 'column', gap: 10 }}>
            {uploadResult.results.map((r, idx) => {
              const meta = STATUS_META[r.status] || STATUS_META.error;
              return (
                <div
                  key={`${r.filename}-${idx}`}
                  style={{
                    background: '#fff',
                    padding: 14,
                    borderRadius: 12,
                    border: '1px solid #e2e8f0',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 4,
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 }}>
                      <FileText size={16} color={colors.textMuted} />
                      <span style={{ fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {r.filename}
                      </span>
                    </div>
                    <span style={{ fontSize: 12, fontWeight: 700, color: meta.color, flexShrink: 0 }}>
                      {meta.label}
                    </span>
                  </div>

                  {r.candidate_name && (
                    <div style={{ fontSize: 13, color: colors.textMuted, display: 'flex', alignItems: 'center', gap: 6 }}>
                      <User size={13} /> {r.candidate_name}
                    </div>
                  )}

                  {r.status === 'error' && r.detail && (
                    <div style={{ fontSize: 13, color: colors.error }}>{r.detail}</div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
