import React, { useState } from 'react';
import './ScopePanel.css';

export default function ScopePanel({ scope, onScopeChange }) {
  const [caseId, setCaseId] = useState(scope?.case_id || '');
  const [vendorId, setVendorId] = useState(scope?.vendor_id || '');

  const handleApply = () => {
    onScopeChange({
      case_id: caseId.trim() || null,
      vendor_id: vendorId.trim() || null,
    });
  };

  const handleClear = () => {
    setCaseId('');
    setVendorId('');
    onScopeChange({ case_id: null, vendor_id: null });
  };

  const hasScope = caseId.trim() || vendorId.trim();

  return (
    <aside className="scope-panel" id="scope-panel">
      <h3 className="scope-title">Scope</h3>

      <div className="scope-field">
        <label className="scope-label" htmlFor="scope-case-id">Case ID (optional)</label>
        <input
          id="scope-case-id"
          className="scope-input"
          type="text"
          value={caseId}
          onChange={e => setCaseId(e.target.value)}
          placeholder="e.g. V411628359"
          onKeyDown={e => e.key === 'Enter' && handleApply()}
        />
      </div>

      <div className="scope-field">
        <label className="scope-label" htmlFor="scope-vendor-id">Vendor ID (optional)</label>
        <input
          id="scope-vendor-id"
          className="scope-input"
          type="text"
          value={vendorId}
          onChange={e => setVendorId(e.target.value)}
          placeholder="e.g. 7003196321"
          onKeyDown={e => e.key === 'Enter' && handleApply()}
        />
      </div>

      <div className="scope-actions">
        <button className="scope-btn scope-btn--apply" onClick={handleApply} id="scope-apply-btn">
          Apply Scope
        </button>
        {hasScope && (
          <button className="scope-btn scope-btn--clear" onClick={handleClear} id="scope-clear-btn">
            Clear
          </button>
        )}
      </div>

      {hasScope && (
        <div className="scope-chip" id="scope-active-chip">
          <span className="scope-chip-icon">🔒</span>
          <span className="scope-chip-text">
            Scoped: {[caseId && `Case ${caseId}`, vendorId && `Vendor ${vendorId}`].filter(Boolean).join(' + ')}
          </span>
        </div>
      )}
    </aside>
  );
}
