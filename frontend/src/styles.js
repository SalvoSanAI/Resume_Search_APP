// src/styles.js
//
// Oggetti di stile inline condivisi tra le tab, seguendo lo stesso
// approccio del template di riferimento (nessun CSS-in-file/CSS modules,
// solo oggetti style passati direttamente a React).

export const colors = {
  bg: '#f8fafc',
  text: '#374151',
  textMuted: '#64748b',
  primary: '#2563eb',
  primaryDark: '#1d4ed8',
  accent: '#7c3aed',
  accentDark: '#5b21b6',
  success: '#10b981',
  successBg: '#ecfdf5',
  successBorder: '#10b981',
  error: '#ef4444',
  errorBg: '#fef2f2',
  errorBorder: '#ef4444',
  neutralBg: '#e5e7eb',
};

export function button(active) {
  return {
    padding: '14px 28px',
    borderRadius: '14px',
    border: 'none',
    cursor: 'pointer',
    fontWeight: 700,
    fontSize: '16px',
    display: 'inline-flex',
    alignItems: 'center',
    gap: '8px',
    transition: 'all .25s ease',
    background: active ? `linear-gradient(135deg,${colors.primary},${colors.primaryDark})` : colors.neutralBg,
    color: active ? 'white' : colors.text,
    boxShadow: active ? '0 8px 24px rgba(37,99,235,.35)' : 'none',
  };
}

export function buttonSecondary(disabled) {
  return {
    background: `linear-gradient(135deg,${colors.accent},${colors.accentDark})`,
    color: 'white',
    border: 'none',
    borderRadius: 16,
    padding: '16px 18px',
    cursor: disabled ? 'not-allowed' : 'pointer',
    opacity: disabled ? 0.6 : 1,
    boxShadow: '0 8px 20px rgba(124,58,237,.35)',
    display: 'flex',
    alignItems: 'center',
    gap: 8,
    fontWeight: 700,
  };
}

export const card = {
  background: 'white',
  padding: '24px',
  borderRadius: '22px',
  boxShadow: '0 10px 35px rgba(0,0,0,.08)',
  marginTop: '24px',
};

export const input = {
  flex: 1,
  padding: 16,
  borderRadius: 16,
  border: '1px solid #cbd5e1',
  fontSize: 15,
  fontFamily: 'inherit',
};

export const textarea = {
  ...input,
  resize: 'vertical',
  minHeight: 90,
};

export function loadingOverlay(title, subtitle) {
  return { title, subtitle };
}

export const overlayBackdrop = {
  position: 'fixed',
  top: 0,
  left: 0,
  right: 0,
  bottom: 0,
  background: 'rgba(15,23,42,.55)',
  backdropFilter: 'blur(8px)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 9999,
};

export const overlayBox = {
  background: 'white',
  padding: '40px 60px',
  borderRadius: 24,
  textAlign: 'center',
  boxShadow: '0 20px 50px rgba(0,0,0,.25)',
};

export function statusCard(isPositive) {
  return {
    padding: 24,
    borderRadius: 18,
    background: isPositive ? colors.successBg : colors.errorBg,
    border: `2px solid ${isPositive ? colors.successBorder : colors.errorBorder}`,
    marginTop: 16,
  };
}

export const chip = {
  fontSize: 12,
  fontWeight: 700,
  padding: '4px 12px',
  borderRadius: 20,
  border: '1px solid #e2e8f0',
  background: '#f1f5f9',
  color: colors.textMuted,
  display: 'inline-flex',
  alignItems: 'center',
  gap: 4,
};
