import React, { useState } from 'react';
import './ResultTable.css';

const PAGE_SIZE = 10;

export default function ResultTable({ rows, columns, totalCount, returnedCount }) {
  const [page, setPage] = useState(0);

  if (!rows || rows.length === 0) return null;

  const totalPages = Math.ceil(rows.length / PAGE_SIZE);
  const start = page * PAGE_SIZE;
  const end = Math.min(start + PAGE_SIZE, rows.length);
  const pageRows = rows.slice(start, end);

  return (
    <div className="result-table-wrapper" id="result-table">
      <div className="result-table-header">
        <span className="result-table-label">Query Results</span>
        <span className="result-table-count">
          Showing {start + 1}–{end} of {returnedCount || rows.length}
          {totalCount && totalCount !== returnedCount && ` (${totalCount} total)`}
        </span>
      </div>

      <div className="result-table-scroll">
        <table className="result-table">
          <thead>
            <tr>
              {columns.map((col, i) => (
                <th key={i}>{col}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {pageRows.map((row, ri) => (
              <tr key={ri}>
                {columns.map((col, ci) => (
                  <td key={ci} title={row[col] != null ? String(row[col]) : ''}>
                    {row[col] != null ? String(row[col]) : '—'}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="result-table-pagination">
          <button
            className="page-btn"
            disabled={page === 0}
            onClick={() => setPage(p => p - 1)}
          >
            ← Prev
          </button>
          <span className="page-info">Page {page + 1} of {totalPages}</span>
          <button
            className="page-btn"
            disabled={page >= totalPages - 1}
            onClick={() => setPage(p => p + 1)}
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}
