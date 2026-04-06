import React from 'react';
import './InfoSidebar.css';

export default function InfoSidebar({ lastResponse, scope, healthData }) {
  const dataSources = lastResponse?.data_sources || [];
  const tableCount = healthData?.tables_loaded || 0;
  const relationshipCount = healthData?.relationships || 0;

  return (
    <aside className="info-sidebar" id="info-sidebar">
      {/* Agent Used */}
      <div className="info-card">
        <h4 className="info-card-title">Agent used</h4>
        <div className="agent-info">
          <p className="agent-name">Knowledge DB Query Assistant</p>
          <p className="agent-desc">
            Searches the knowledge database and returns concise scoped answers.
          </p>
        </div>
      </div>

      {/* Data Used */}
      <div className="info-card">
        <h4 className="info-card-title">
          Data used
          {dataSources.length > 0 && (
            <span className="info-badge">{dataSources.length}</span>
          )}
        </h4>

        <div className="info-items">
          <div className="info-item">
            <span className="info-item-label">Knowledge DB (uploaded SAP tables)</span>
          </div>

          <div className="info-item">
            <span className="info-item-label">Tables: {tableCount}</span>
          </div>

          <div className="info-item">
            <span className="info-item-label">Relationships: {relationshipCount}</span>
          </div>

          {dataSources.length > 0 && (
            <div className="info-item">
              <span className="info-item-label">
                Tables queried: {dataSources.join(', ')}
              </span>
            </div>
          )}

          {lastResponse?.returned_count != null && (
            <div className="info-item">
              <span className="info-item-label">
                Matching rows scanned – {lastResponse.returned_count}
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Diagnostics */}
      {lastResponse?.diagnostics?.elapsed_ms && (
        <div className="info-card info-card--subtle">
          <h4 className="info-card-title">Diagnostics</h4>
          <div className="info-items">
            <div className="info-item">
              <span className="info-item-label">
                Response time: {lastResponse.diagnostics.elapsed_ms}ms
              </span>
            </div>
          </div>
        </div>
      )}
    </aside>
  );
}
