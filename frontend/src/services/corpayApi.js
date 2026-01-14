/**
 * Corpay API Service for Logistics AI Platform
 * =============================================
 * Centralized API service for all Corpay Fleet Intelligence features.
 * Add this to your frontend services folder.
 */

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8002';
const CORPAY_API = `${API_BASE}/api/corpay`;

/**
 * Generic fetch wrapper with error handling
 */
async function fetchApi(endpoint, options = {}) {
  const url = `${CORPAY_API}${endpoint}`;
  
  const config = {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  };
  
  try {
    const response = await fetch(url, config);
    
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Request failed' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error(`API Error [${endpoint}]:`, error);
    throw error;
  }
}

// ============== Dashboard ==============

export async function getCorpayDashboard() {
  return fetchApi('/dashboard');
}

// ============== Fuel Cards ==============

export async function getFuelCards(status = null) {
  const params = status ? `?status=${status}` : '';
  return fetchApi(`/cards${params}`);
}

export async function getFuelCard(cardId) {
  return fetchApi(`/cards/${cardId}`);
}

export async function createFuelCard(cardData) {
  return fetchApi('/cards', {
    method: 'POST',
    body: JSON.stringify(cardData),
  });
}

export async function updateFuelCardStatus(cardId, status, reason = null) {
  return fetchApi(`/cards/${cardId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status, reason }),
  });
}

// ============== Transactions ==============

export async function getTransactions(params = {}) {
  const queryString = new URLSearchParams(
    Object.entries(params).filter(([_, v]) => v != null)
  ).toString();
  return fetchApi(`/transactions${queryString ? `?${queryString}` : ''}`);
}

export async function getTransaction(transactionId) {
  return fetchApi(`/transactions/${transactionId}`);
}

export async function authorizeTransaction(transactionData) {
  return fetchApi('/transactions/authorize', {
    method: 'POST',
    body: JSON.stringify(transactionData),
  });
}

// ============== Spend Controls ==============

export async function getSpendControls(params = {}) {
  const queryString = new URLSearchParams(
    Object.entries(params).filter(([_, v]) => v != null)
  ).toString();
  return fetchApi(`/controls${queryString ? `?${queryString}` : ''}`);
}

export async function createSpendControl(controlData) {
  return fetchApi('/controls', {
    method: 'POST',
    body: JSON.stringify(controlData),
  });
}

// ============== AP Invoices ==============

export async function getInvoices(params = {}) {
  const queryString = new URLSearchParams(
    Object.entries(params).filter(([_, v]) => v != null)
  ).toString();
  return fetchApi(`/invoices${queryString ? `?${queryString}` : ''}`);
}

export async function submitInvoice(invoiceData) {
  return fetchApi('/invoices', {
    method: 'POST',
    body: JSON.stringify(invoiceData),
  });
}

export async function approveInvoice(invoiceId, approvalData) {
  return fetchApi(`/invoices/${invoiceId}/approve`, {
    method: 'POST',
    body: JSON.stringify(approvalData),
  });
}

// ============== Fraud Alerts ==============

export async function getFraudAlerts(params = {}) {
  const queryString = new URLSearchParams(
    Object.entries(params).filter(([_, v]) => v != null)
  ).toString();
  return fetchApi(`/alerts${queryString ? `?${queryString}` : ''}`);
}

export async function resolveFraudAlert(alertId, resolutionData) {
  return fetchApi(`/alerts/${alertId}/resolve`, {
    method: 'POST',
    body: JSON.stringify(resolutionData),
  });
}

// ============== Analytics ==============

export async function getAnalyticsSummary(fleetId = null) {
  const params = fleetId ? `?fleet_id=${fleetId}` : '';
  return fetchApi(`/analytics/summary${params}`);
}

export async function generateAnalyticsReport(reportParams) {
  return fetchApi('/analytics/report', {
    method: 'POST',
    body: JSON.stringify(reportParams),
  });
}

// ============== Export all as object ==============

const corpayApi = {
  // Dashboard
  getDashboard: getCorpayDashboard,
  
  // Cards
  getCards: getFuelCards,
  getCard: getFuelCard,
  createCard: createFuelCard,
  updateCardStatus: updateFuelCardStatus,
  
  // Transactions
  getTransactions,
  getTransaction,
  authorizeTransaction,
  
  // Controls
  getControls: getSpendControls,
  createControl: createSpendControl,
  
  // Invoices
  getInvoices,
  submitInvoice,
  approveInvoice,
  
  // Alerts
  getAlerts: getFraudAlerts,
  resolveAlert: resolveFraudAlert,
  
  // Analytics
  getSummary: getAnalyticsSummary,
  generateReport: generateAnalyticsReport,
};

export default corpayApi;