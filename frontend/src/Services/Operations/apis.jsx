import { api, BASE_URL } from './apiConnector.jsx';

// WiFi
export const wifiAPI = {
  scan: () => api.get('/scan'),
  enableMonitor: () => api.post('/monitor/enable', {}),
  disableMonitor: () => api.post('/monitor/disable', {}),
  macVendor: (mac) => api.post('/mac-vendor', { mac }),
  deauth: (payload) => api.post('/deauth', payload),
  stopDeauth: () => api.post('/deauth/stop', {}),
  crack: (payload) => api.post('/crack-wifi', payload),
};

// HackRF
export const hackrfAPI = {
  devices: () => api.get('/devices'),
  txStart: (payload) => api.post('/tx/start', payload),
  txStop: (payload) => api.post('/tx/stop', payload),
  rxStart: (payload) => api.post('/rx/start', payload),
  rxStop: (payload) => api.post('/rx/stop', payload),
  transmitAudio: (payload) => api.post('/hackrf-transmit-audio', payload),
};

// Drone
export const droneAPI = {
  upload: (formData) => fetch('http://localhost:5000/drone/upload', { method: 'POST', body: formData }).then(r => r.json()),
  parse: (payload) => api.post('/drone/parse', payload),
  analyze: (payload) => api.post('/drone/analyze', payload),
  telemetry: (payload) => api.post('/drone/telemetry', payload),
  parseHistory: () => api.get('/drone/parse/history'),
  analyzeHistory: () => api.get('/drone/analyze/history'),
  pathHistory: () => api.get('/drone/path_analysis/history'),
  telemetryHistory: () => api.get('/drone/telemetry_visualization/history'),
  detectStart: (payload) => api.post('/drone/detect/start', payload || {}),
  detectStop: () => api.post('/drone/detect/stop', {}),
  detectStatus: () => api.get('/drone/detect/status'),
  detectStream: () => `${BASE_URL}/drone/detect/stream`,
  detectList: (limit) => api.get(`/drone/detect/list${limit ? `?limit=${limit}` : ''}`),
  detectStats: () => api.get('/drone/detect/stats'),
};


