import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Campaigns API
export const campaignsApi = {
  getAll: (page = 1, perPage = 10) => 
    api.get(`/campaigns?page=${page}&per_page=${perPage}`),
  
  getById: (id: number) => 
    api.get(`/campaigns/${id}`),
  
  create: (data: { name: string; target_username: string; max_posts: number }) => 
    api.post('/campaigns', data),
  
  delete: (id: number) => 
    api.delete(`/campaigns/${id}`),
  
  getPosts: (id: number, page = 1, perPage = 20) => 
    api.get(`/campaigns/${id}/posts?page=${page}&per_page=${perPage}`),
  
  getEmails: (id: number, page = 1, perPage = 50, status?: string) => 
    api.get(`/campaigns/${id}/emails?page=${page}&per_page=${perPage}${status ? `&status=${status}` : ''}`),
  
  getStats: (id: number) => 
    api.get(`/campaigns/${id}/stats`),
  
  start: (id: number) => 
    api.post(`/campaigns/${id}/start`),
  
  runOCR: (id: number) => 
    api.post(`/campaigns/${id}/ocr`),
  
  sendEmails: (id: number) => 
    api.post(`/campaigns/${id}/send`),
};

// Dashboard API
export const dashboardApi = {
  getStats: () => api.get('/dashboard/stats'),
  getActivity: () => api.get('/dashboard/activity'),
};

// Scraper API
export const scraperApi = {
  start: (campaignId: number) => 
    api.post('/scraper/start', { campaign_id: campaignId }),
  
  getStatus: () => api.get('/scraper/status'),
  
  stop: () => api.post('/scraper/stop'),
};

// OCR API
export const ocrApi = {
  process: (campaignId: number) => 
    api.post('/ocr/process', { campaign_id: campaignId }),
  
  getStatus: (campaignId: number) => 
    api.get(`/ocr/status/${campaignId}`),
};

// Email API
export const emailApi = {
  send: (campaignId: number, provider?: string) => 
    api.post('/emails/send', { campaign_id: campaignId, provider }),
  
  getStatus: () => api.get('/emails/status'),
  
  getStats: () => api.get('/emails/stats'),
};

// Settings API
export const settingsApi = {
  getAll: () => api.get('/settings'),
  
  update: (data: any) => api.put('/settings', data),
  
  updateApiKeys: (data: any) => api.post('/settings/api-keys', data),
};

// Auth API
export const authApi = {
  login: (email: string, password: string) => 
    api.post('/auth/login', { email, password }),
  
  logout: () => api.post('/auth/logout'),
  
  me: () => api.get('/auth/me'),
};

export default api;
