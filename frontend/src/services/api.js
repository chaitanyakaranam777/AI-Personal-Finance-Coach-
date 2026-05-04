import axios from 'axios';

const API = axios.create({ baseURL: 'http://localhost:8000' });

API.interceptors.request.use(cfg => {
  const token = localStorage.getItem('fincoach_token');
  if (token) cfg.headers.Authorization = `Bearer ${token}`;
  return cfg;
});

export const login = (email, password) =>
  API.post('/api/auth/login', { email, password });

export const register = (email, password, full_name) =>
  API.post('/api/auth/register', { email, password, full_name });

export const getMe = () => API.get('/api/auth/me');
export const getSummary = () => API.get('/api/finance/summary');
export const getRecords = () => API.get('/api/finance/records?limit=500');
export const importCSV = (rows) => API.post('/api/finance/import-csv', rows);
export const sendChat = (messages) => API.post('/api/chat/message', { messages });

export default API;
