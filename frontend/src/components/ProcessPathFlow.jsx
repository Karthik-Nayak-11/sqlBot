import React from 'react';
import './ProcessPathFlow.css';

export default function ProcessPathFlow({ data }) {
  if (!data || !data.nodes) return null;
  const { global_metrics, nodes } = data;

  return (
    <div className="process-flow-container">
      {/* Header */}
      <div className="process-flow-header">
        <div className="flow-title-row">
          <div className="flow-title-badge">|</div>
          <h3 className="flow-title">{global_metrics?.path_name || 'PROCESS PATH'} - {global_metrics?.case_percentage || '100%'} OF CASES</h3>
          <span className="flow-confidence">{global_metrics?.confidence || 'MEDIUM CONFIDENCE'}</span>
        </div>
        <div className="flow-sub-metrics">
          <span className="flow-pill flow-pill--green">● {global_metrics?.golden_path || '100% follow golden path'}</span>
          <span className="flow-pill flow-pill--gray">{global_metrics?.total_cases || '0'} cases</span>
          {global_metrics?.date_range && <span className="flow-pill flow-pill--gray">{global_metrics.date_range}</span>}
        </div>
      </div>

      {/* Box */}
      <div className="process-flow-box">
        <div className="process-flow-layout">
          {/* Timeline Nodes */}
          <div className="process-nodes">
            {nodes.map((node, i) => (
              <React.Fragment key={node.id || i}>
                <div className={`process-node-card process-node--${node.color || 'gray'}`}>
                  {node.type && <div className={`node-badge node-badge--${node.color || 'gray'}`}>{node.type}</div>}
                  <div className="node-content">
                    <div className={`node-circle node-circle--${node.color || 'gray'}`}>{i + 1}</div>
                    <div className="node-details">
                      <h4 className="node-name">{node.name}</h4>
                      <div className="node-metric-pill">{node.metric}</div>
                    </div>
                  </div>
                </div>
                {i < nodes.length - 1 && (
                  <div className="node-arrow">↓</div>
                )}
              </React.Fragment>
            ))}
          </div>

          {/* Right Metrics Floating */}
          {global_metrics && (
            <div className="process-side-metrics">
              <div className="side-metric-title">METRICS</div>
              <div className="side-metric-box side-metric--yellow">
                <div className="sm-label">E2E</div>
                <div className="sm-val">{global_metrics.e2e_days || '0'}</div>
              </div>
              <div className="side-metric-box side-metric--red">
                <div className="sm-label">EXC</div>
                <div className="sm-val">{global_metrics.exception_rate || '0%'}</div>
              </div>
              {global_metrics.bottleneck_val && (
                <div className="side-metric-box side-metric--red">
                  <div className="sm-label">BN</div>
                  <div className="sm-val">{global_metrics.bottleneck_val}</div>
                </div>
              )}
              <div className="side-metric-box side-metric--gray">
                <div className="sm-label">CASES</div>
                <div className="sm-val">{global_metrics.total_cases}</div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Footer Metrics */}
      {global_metrics && (
        <div className="process-flow-footer">
          <div className="footer-metric-row">
            <span className="footer-metric footer-metric--yellow">⏱️ End-to-end: {global_metrics.e2e_days}</span>
            <span className="footer-metric footer-metric--red">⚠️ Exception rate: {global_metrics.exception_rate}</span>
          </div>
          {global_metrics.bottleneck && (
            <div className="footer-metric-row">
              <span className="footer-metric footer-metric--orange">🔥 Bottleneck: {global_metrics.bottleneck}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
