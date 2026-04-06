import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
});

export async function sendMessage(message, conversationHistory = [], scope = null) {
  const payload = {
    message,
    conversation_history: conversationHistory,
  };
  if (scope) {
    payload.scope = scope;
  }
  const response = await api.post('/api/sql-chat', payload);
  return response.data;
}

export async function checkHealth() {
  const response = await api.get('/api/health');
  return response.data;
}

export async function listTables() {
  const response = await api.get('/api/tables');
  return response.data;
}

export default api;
