import axios from 'axios';

const baseURL = import.meta.env.VITE_API_BASE_URL || '';

export const apiClient = axios.create({
  baseURL,
  timeout: 35000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export function extractApiError(err, fallback = 'Something went wrong while contacting SafeSky.') {
  if (err?.response?.data?.detail) {
    return typeof err.response.data.detail === 'string'
      ? err.response.data.detail
      : JSON.stringify(err.response.data.detail);
  }
  if (err?.message) {
    return err.message;
  }
  return fallback;
}

export const safeSkyApi = {
  getHealth: () => apiClient.get('/api/health').then((r) => r.data),

  getOverview: (params) =>
    apiClient.get('/api/environment/overview', { params }).then((r) => r.data),

  getAirQuality: (params) => apiClient.get('/api/air-quality', { params }).then((r) => r.data),

  getWeather: (params) => apiClient.get('/api/weather', { params }).then((r) => r.data),

  getForecast: (params) =>
    apiClient.get('/api/air-quality/forecast', { params }).then((r) => r.data),

  searchLocations: (q, limit = 6) =>
    apiClient.get('/api/locations/search', { params: { q, limit } }).then((r) => r.data),

  reverseGeocode: (latitude, longitude) =>
    apiClient
      .get('/api/locations/reverse', { params: { latitude, longitude } })
      .then((r) => r.data),

  chatWithAssistant: (payload) =>
    apiClient.post('/api/assistant/chat', payload).then((r) => r.data),

  streamAssistantChat: async (payload, { onMeta, onDelta, onDone, onError, signal } = {}) => {
    const resp = await fetch(`${baseURL}/api/assistant/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal,
    });
    if (!resp.ok || !resp.body) {
      throw new Error(`Stream request failed (${resp.status})`);
    }
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';
      for (const rawLine of lines) {
        const line = rawLine.trim();
        if (!line.startsWith('data:')) continue;
        const jsonStr = line.slice(5).trim();
        if (!jsonStr) continue;
        try {
          const evt = JSON.parse(jsonStr);
          if (evt.type === 'meta') onMeta?.(evt);
          else if (evt.type === 'delta') onDelta?.(evt.content || '');
          else if (evt.type === 'done') onDone?.(evt);
          else if (evt.type === 'error') onError?.(evt);
        } catch {
          // Ignore incomplete line fragments
        }
      }
    }
  },

  getChatHistory: (sessionId) =>
    apiClient.get('/api/assistant/history', { params: { session_id: sessionId } }).then((r) => r.data),

  clearChatHistory: (sessionId) =>
    apiClient
      .delete('/api/assistant/history', { params: { session_id: sessionId } })
      .then((r) => r.data),

  getRecommendations: (payload) =>
    apiClient.post('/api/assistant/recommendations', payload).then((r) => r.data),

  generateDailyPlan: (payload) =>
    apiClient.post('/api/planner/generate', payload).then((r) => r.data),

  getLatestPlan: (sessionId) =>
    apiClient.get('/api/planner/latest', { params: { session_id: sessionId } }).then((r) => r.data),

  getIndoorAdvice: (payload) =>
    apiClient.post('/api/indoor/advice', payload).then((r) => r.data),

  getSustainableSuggestions: (payload) =>
    apiClient.post('/api/sustainable/suggestions', payload).then((r) => r.data),

  calculateImpact: (payload) =>
    apiClient.post('/api/impact/calculate', payload).then((r) => r.data),

  getEmissionFactors: () => apiClient.get('/api/impact/factors').then((r) => r.data),

  getProfile: (sessionId) =>
    apiClient.get('/api/profile', { params: { session_id: sessionId } }).then((r) => r.data),

  saveProfile: (payload) => apiClient.post('/api/profile', payload).then((r) => r.data),

  getHistory: (sessionId, limit = 20) =>
    apiClient.get('/api/history', { params: { session_id: sessionId, limit } }).then((r) => r.data),

  getAlerts: (params) => apiClient.get('/api/alerts', { params }).then((r) => r.data),
};

