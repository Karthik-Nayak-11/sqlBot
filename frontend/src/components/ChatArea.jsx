import React, { useRef, useEffect } from 'react';
import MessageBubble from './MessageBubble';
import TypingIndicator from './TypingIndicator';
import './ChatArea.css';

export default function ChatArea({
  messages,
  isLoading,
  inputValue,
  onInputChange,
  onSend,
  suggestedQuestions,
  onSuggestionClick,
  scope,
}) {
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      onSend();
    }
  };

  const scopeStr = [
    scope?.case_id && `Case ${scope.case_id}`,
    scope?.vendor_id && `Vendor ${scope.vendor_id}`,
  ].filter(Boolean).join(' + ');

  return (
    <div className="chat-area" id="chat-area">
      {/* Messages */}
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="chat-empty">
            <div className="chat-empty-icon">💬</div>
            <h2 className="chat-empty-title">SQL Chatbot</h2>
            <p className="chat-empty-desc">
              Ask questions about your SAP P2P data in natural language.
              The bot will generate and execute queries safely.
            </p>
            <div className="chat-empty-examples">
              <p className="chat-empty-examples-label">Try asking:</p>
              {[
                'How many purchase orders are there?',
                'List all vendors with their country',
                'Show PO line items for the latest orders',
                'What is the total invoice value by vendor?',
              ].map((q, i) => (
                <button
                  key={i}
                  className="chat-example-btn"
                  onClick={() => onSuggestionClick(q)}
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <MessageBubble key={i} message={msg} />
        ))}

        {isLoading && <TypingIndicator />}

        <div ref={messagesEndRef} />
      </div>

      {/* Suggested follow-ups */}
      {suggestedQuestions.length > 0 && !isLoading && (
        <div className="suggested-questions" id="suggested-questions">
          <span className="suggested-label">SUGGESTED FOLLOW-UPS</span>
          <div className="suggested-chips">
            {suggestedQuestions.map((q, i) => (
              <button
                key={i}
                className="suggested-chip"
                onClick={() => onSuggestionClick(q)}
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input bar */}
      <div className="chat-input-bar" id="chat-input-bar">
        <div className="chat-input-wrapper">
          <input
            ref={inputRef}
            id="chat-input"
            className="chat-input"
            type="text"
            value={inputValue}
            onChange={e => onInputChange(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={scopeStr ? `Ask about ${scopeStr}...` : 'Ask a question about your data...'}
            disabled={isLoading}
          />
          <button
            className="chat-send-btn"
            onClick={onSend}
            disabled={isLoading || !inputValue.trim()}
            id="chat-send-btn"
          >
            →
          </button>
        </div>
      </div>
    </div>
  );
}
