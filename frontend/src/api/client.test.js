import assert from 'node:assert/strict'
import { afterEach, test } from 'node:test'

import { api } from './client.js'

const originalFetch = globalThis.fetch

afterEach(() => {
  globalThis.fetch = originalFetch
})

test('onboarding sends the management IP to the existing device endpoint', async () => {
  let captured
  globalThis.fetch = async (url, options) => {
    captured = { url, options }
    return new Response('{"id":7}', { status: 201 })
  }

  const response = await api.onboardDevice('192.168.1.10')

  assert.equal(response.id, 7)
  assert.equal(captured.url, '/api/devices')
  assert.equal(captured.options.method, 'POST')
  assert.deepEqual(JSON.parse(captured.options.body), {
    management_ip: '192.168.1.10',
  })
})

test('API validation messages are surfaced to the caller', async () => {
  globalThis.fetch = async () =>
    new Response(
      JSON.stringify({
        detail: [{ loc: ['body', 'management_ip'], msg: 'Invalid address' }],
      }),
      { status: 422 },
    )

  await assert.rejects(api.onboardDevice('invalid'), {
    message: 'management_ip: Invalid address',
  })
})

test('device status history uses the per-device history endpoint', async () => {
  let requestedUrl
  globalThis.fetch = async (url) => {
    requestedUrl = url
    return new Response('[]', { status: 200 })
  }

  await api.getStatusHistory(12)
  assert.equal(requestedUrl, '/api/devices/12/status-history')
})

test('network failures show a controller connectivity error', async () => {
  globalThis.fetch = async () => {
    throw new TypeError('Failed to fetch')
  }

  await assert.rejects(api.getDevices(), {
    message: 'Unable to reach the controller API. Check that the backend is running.',
  })
})
