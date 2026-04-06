import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import ResultTable from './ResultTable';
import ProcessPathFlow from './ProcessPathFlow';
import './MessageBubble.css';

// Minimal custom theme matching our palette
const sqlTheme = {
  'pre[class*="language-"]': { background: '#1E1E1E', borderRadius: '8px', padding: '16px', margin: '0', fontSize: '13px', lineHeight: '1.6' },
  'code[class*="language-"]': { color: '#D4D4D4', fontFamily: 'var(--font-mono)' },
  'comment': { color: '#6A9955' },
  'keyword': { color: '#569CD6' },
  'string': { color: '#CE9178' },
  'number': { color: '#B5CEA8' },
  'function': { color: '#DCDCAA' },
  'operator': { color: '#D4D4D4' },
  'punctuation': { color: '#D4D4D4' },
};

function formatTime(ts) {
  if (!ts) return '';
  const d = new Date(ts);
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

export default function MessageBubble({ message }) {
  const { role, content, timestamp, sql_query, rows, columns, data_sources,
    suggested_questions, agent_checks, process_path, needs_clarification, total_count, returned_count } = message;

  const isUser = role === 'user';

  return (
    <div className={`message-row ${isUser ? 'message-row--user' : 'message-row--assistant'}`}>
      {!isUser && <div className="message-avatar">AI</div>}

      <div className={`message-bubble ${isUser ? 'bubble--user' : 'bubble--assistant'}`}>
        {/* Main content */}
        <div className="message-content">
          {isUser ? (
            <p>{content}</p>
          ) : (
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ node, inline, className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '');
                  return !inline && match ? (
                    <SyntaxHighlighter
                      style={sqlTheme}
                      language={match[1]}
                      PreTag="div"
                      {...props}
                    >
                      {String(children).replace(/\n$/, '')}
                    </SyntaxHighlighter>
                  ) : (
                    <code className="inline-code" {...props}>{children}</code>
                  );
                }
              }}
            >
              {content}
            </ReactMarkdown>
          )}
        </div>

        {/* SQL Query Block */}
        {sql_query && (
          <div className="sql-block">
            <div className="sql-block-header">
              <span className="sql-block-label">SQL Query</span>
              <button
                className="sql-copy-btn"
                onClick={() => navigator.clipboard.writeText(sql_query)}
                title="Copy SQL"
              >
                📋
              </button>
            </div>
            <SyntaxHighlighter
              style={sqlTheme}
              language="sql"
              PreTag="div"
              customStyle={{ margin: 0, borderRadius: '0 0 8px 8px' }}
            >
              {sql_query}
            </SyntaxHighlighter>
          </div>
        )}

        {/* Result Table */}
        {rows && rows.length > 0 && columns && (
          <ResultTable
            rows={rows}
            columns={columns}
            totalCount={total_count}
            returnedCount={returned_count}
          />
        )}

        {/* Process Path (Flowchart) */}
        {process_path && (
          <ProcessPathFlow data={process_path} />
        )}

        {/* Agent Checks (for assistant messages with structured checks) */}
        {!isUser && agent_checks && (
          <div className="agent-sections">
            <div className="agent-section agent-section--answer">
              <h4 className="agent-section-title">AGENT ANSWER</h4>
              <div className="agent-section-content">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{agent_checks.answer || ''}</ReactMarkdown>
              </div>
            </div>
            <div className="agent-section agent-section--checks">
              <h4 className="agent-section-title agent-section-title--warning">AGENT CHECKS</h4>
              <div className="agent-section-content">
                {agent_checks.checks?.map((check, i) => (
                  <div key={i} className={`agent-check agent-check--${check.level || 'info'}`}>
                    <span className="agent-check-label">{check.label}:</span>
                    <span className="agent-check-value">{check.value}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Data Sources chips */}
        {data_sources && data_sources.length > 0 && (
          <div className="data-sources">
            {data_sources.map((ds, i) => (
              <span key={i} className="data-source-chip">{ds}</span>
            ))}
          </div>
        )}

        {/* Timestamp */}
        <div className="message-time">{formatTime(timestamp)}</div>
      </div>

      {isUser && <div className="message-avatar message-avatar--user">ME</div>}
    </div>
  );
}
