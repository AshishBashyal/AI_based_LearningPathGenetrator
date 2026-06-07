import axios from 'axios';

const API_URL = 'http://localhost:8000/api';

export const api = axios.create({
  baseURL: API_URL,
});

export const getPaths = () => api.get('/paths').then(res => res.data);
export const getPath = (id) => api.get(`/paths/${id}`).then(res => res.data);
export const generatePath = (data) => api.post('/paths', data).then(res => res.data);
export const deletePath = (id) => api.delete(`/paths/${id}`).then(res => res.data);

export const updateProgress = (data) => api.post('/progress', data).then(res => res.data);
export const getStats = () => api.get('/stats').then(res => res.data);

export const generateQuiz = (data) => api.post('/quiz/generate', data).then(res => res.data);
export const gradeMcq = (data) => api.post('/quiz/grade/mcq', data).then(res => res.data);
export const gradeShort = (data) => api.post('/quiz/grade/short', data).then(res => res.data);

export const submitReview = (formData) => api.post('/review', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
}).then(res => res.data);
export const getReviews = (pathId) => api.get(`/review/${pathId}`).then(res => res.data);
