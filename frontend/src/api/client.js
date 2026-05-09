const BASE_URL = '/api';

async function request(url, options = {}) {
  const res = await fetch(`${BASE_URL}${url}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text().catch(() => res.statusText);
    throw new Error(`API ${res.status}: ${err}`);
  }
  return res.json();
}

export function sendMessage(conversationId, message) {
  return request('/chat', {
    method: 'POST',
    body: JSON.stringify({ conversation_id: conversationId, message }),
  });
}

export function getConversations() {
  return request('/conversations');
}

export function getConversationMessages(id) {
  return request(`/conversations/${id}/messages`);
}

export function createConversation(title) {
  return request('/conversations', {
    method: 'POST',
    body: JSON.stringify({ title }),
  });
}

export function getProperties(filters = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== '' && v !== undefined && v !== null) params.append(k, v);
  });
  const qs = params.toString();
  return request(`/properties${qs ? `?${qs}` : ''}`);
}

export function getProperty(id) {
  return request(`/properties/${id}`);
}

export function getPropertyStats() {
  return request('/properties/stats');
}

export function getClients() {
  return request('/clients');
}

export function getClient(id) {
  return request(`/clients/${id}`);
}

export function getClientMatches(id) {
  return request(`/clients/${id}/matches`);
}
