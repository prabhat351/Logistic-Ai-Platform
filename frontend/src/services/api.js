import axios from 'axios';

const API_BASE_URL = 'http://localhost:8002';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000, // 10 second timeout
  headers: {
    'Content-Type': 'application/json',
  },
});

// Health & Config
export const getHealth = () => api.get('/health');
export const getConfigStatus = () => api.get('/config/status');
export const updateConfig = (config) => api.post('/config/update', config);

// Dashboard & Analytics
export const getDashboardAnalytics = () => api.get('/api/analytics/dashboard');
export const getModelPerformance = () => api.get('/api/analytics/model-performance');
export const getKPIs = () => api.get('/api/analytics/kpis');

// Partner Onboarding
export const processOnboarding = (data) => api.post('/api/onboarding/process', data);
export const getOnboardingStatus = (partnerId) => api.get(`/api/onboarding/status/${partnerId}`);
export const getComplianceStatus = (partnerId) => api.get(`/api/onboarding/compliance/${partnerId}`);

// Email Router
export const routeEmail = (data) => api.post('/api/email/route', data);
export const getEmailClassifications = () => api.get('/api/email/classifications');

// Tracking
export const predictTracking = (data) => api.post('/api/tracking/predict', data);
export const getAllShipments = () => api.get('/api/tracking/shipments');
export const getShipmentTracking = (shipmentId) => api.get(`/api/tracking/${shipmentId}`);

// Billing
export const reconcileBilling = (data) => api.post('/api/billing/reconcile', data);
export const getInvoices = (status) => api.get('/api/billing/invoices', { params: { status } });
export const getBillingDisputes = () => api.get('/api/billing/disputes');

// Chat
export const sendChatMessage = (data) => api.post('/api/chat', data);

// Review Queue
export const getReviewQueue = (agentType) => api.get('/api/review/queue', { params: { agent_type: agentType } });
export const approveAction = (actionId, approvedBy) => api.post(`/api/review/approve/${actionId}`, null, { params: { approved_by: approvedBy } });
export const rejectAction = (actionId, reason, rejectedBy) => api.post(`/api/review/reject/${actionId}`, null, { params: { reason, rejected_by: rejectedBy } });
export const applyOverride = (data) => api.post('/api/override', data);

// Audit
export const getAuditLogs = (params) => api.get('/api/audit/logs', { params });

// Safety
export const getSafetyThresholds = () => api.get('/api/safety/thresholds');
export const updateSafetyThresholds = (data) => api.post('/api/safety/thresholds', data);

// Model Management
export const getModelVersion = () => api.get('/api/model/version');
export const getReadOnlyMode = () => api.get('/api/model/read-only');
export const setReadOnlyMode = (enabled, reason) => api.post('/api/model/read-only', null, { params: { enabled, reason } });

export default api;
