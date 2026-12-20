const API_BASE = '/api'

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...options.headers,
      },
    })
  } catch {
    throw new Error('Unable to reach the controller API. Check that the backend is running.')
  }

  const body = await response.text()
  let data
  try {
    data = body ? JSON.parse(body) : null
  } catch {
    if (response.ok) {
      throw new Error('The controller returned an invalid response.')
    }
  }

  if (!response.ok) {
    const detail = data?.detail
    const message = Array.isArray(detail)
      ? detail.map((item) => `${item.loc?.slice(1).join('.') || 'Request'}: ${item.msg}`).join('; ')
      : detail
    throw new Error(message || `Request failed with status ${response.status}.`)
  }

  return data
}

function jsonRequest(method, payload) {
  return { method, body: JSON.stringify(payload) }
}

export const api = {
  getDevices: () => request('/devices'),
  getSummary: () => request('/monitoring/summary'),
  getStatusHistory: (deviceId) => request(`/devices/${deviceId}/status-history`),
  onboardDevice: (management_ip) =>
    request('/devices', jsonRequest('POST', { management_ip })),
  updateDevice: (deviceId, payload) =>
    request(`/devices/${deviceId}`, jsonRequest('PUT', payload)),
  deleteDevice: (deviceId) =>
    request(`/devices/${deviceId}`, { method: 'DELETE' }),
  updateConfiguration: (deviceId, payload) =>
    request(`/devices/${deviceId}/config`, jsonRequest('PUT', payload)),
  retryConfigurationSync: (deviceId) =>
    request(`/devices/${deviceId}/config/sync`, { method: 'POST' }),
}
