import React, { useState, useEffect, useCallback } from 'react';
import Navbar from './components/Navbar';
import ScopePanel from './components/ScopePanel';
import ChatArea from './components/ChatArea';
import InfoSidebar from './components/InfoSidebar';
import { sendMessage, checkHealth } from './services/api';
import './App.css';

export default function App() {
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [scope, setScope] = useState({ case_id: null, vendor_id: null });
  const [suggestedQuestions, setSuggestedQuestions] = useState([]);
  const [lastResponse, setLastResponse] = useState(null);
  const [healthData, setHealthData] = useState(null);
  const [isConnected, setIsConnected] = useState(false);

  // Check backend health on mount
  useEffect(() => {
    const checkBackend = async () => {
      try {
        const data = await checkHealth();
        setHealthData(data);
        setIsConnected(data.status === 'ok');
      } catch {
        setIsConnected(false);
      }
    };
    checkBackend();
    const interval = setInterval(checkBackend, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleSend = useCallback(async () => {
    const text = inputValue.trim();
    if (!text || isLoading) return;

    // Add user message
    const userMsg = {
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    };
    setMessages(prev => [...prev, userMsg]);
    setInputValue('');
    setIsLoading(true);
    setSuggestedQuestions([]);

    try {
      // Build conversation history for context
      const history = messages.map(m => ({
        role: m.role,
        content: m.content,
      }));

      const activeScope = (scope.case_id || scope.vendor_id) ? scope : null;
      const data = await sendMessage(text, history, activeScope);

      // Build assistant message
      const assistantMsg = {
        role: 'assistant',
        content: data.assistant_reply || 'I processed your query.',
        timestamp: new Date().toISOString(),
        sql_query: data.sql_query,
        rows: data.rows,
        columns: data.columns,
        data_sources: data.data_sources || [],
        total_count: data.total_count,
        returned_count: data.returned_count,
        needs_clarification: data.needs_clarification,
      };

      setMessages(prev => [...prev, assistantMsg]);
      setSuggestedQuestions(data.suggested_questions || []);
      setLastResponse(data);
    } catch (error) {
      const errorMsg = {
        role: 'assistant',
        content: `**Error:** ${error.response?.data?.detail || error.message || 'Failed to get response from server. Is the backend running?'}`,
        timestamp: new Date().toISOString(),
      };
      setMessages(prev => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  }, [inputValue, isLoading, messages, scope]);

  const handleSuggestionClick = (question) => {
    setInputValue(question);
    // Auto-send the suggestion
    setTimeout(() => {
      setInputValue('');
      const userMsg = {
        role: 'user',
        content: question,
        timestamp: new Date().toISOString(),
      };
      setMessages(prev => [...prev, userMsg]);
      setIsLoading(true);
      setSuggestedQuestions([]);

      const history = messages.map(m => ({ role: m.role, content: m.content }));
      const activeScope = (scope.case_id || scope.vendor_id) ? scope : null;

      sendMessage(question, history, activeScope)
        .then(data => {
          const assistantMsg = {
            role: 'assistant',
            content: data.assistant_reply || 'I processed your query.',
            timestamp: new Date().toISOString(),
            sql_query: data.sql_query,
            rows: data.rows,
            columns: data.columns,
            data_sources: data.data_sources || [],
            total_count: data.total_count,
            returned_count: data.returned_count,
          };
          setMessages(prev => [...prev, assistantMsg]);
          setSuggestedQuestions(data.suggested_questions || []);
          setLastResponse(data);
        })
        .catch(error => {
          setMessages(prev => [...prev, {
            role: 'assistant',
            content: `**Error:** ${error.message}`,
            timestamp: new Date().toISOString(),
          }]);
        })
        .finally(() => setIsLoading(false));
    }, 50);
  };

  return (
    <div className="app" id="app-root">
      <Navbar isConnected={isConnected} />
      <div className="app-body">
        <ChatArea
          messages={messages}
          isLoading={isLoading}
          inputValue={inputValue}
          onInputChange={setInputValue}
          onSend={handleSend}
          suggestedQuestions={suggestedQuestions}
          onSuggestionClick={handleSuggestionClick}
          scope={null}
        />
        <InfoSidebar
          lastResponse={lastResponse}
          scope={null}
          healthData={healthData}
        />
      </div>
    </div>
  );
}
