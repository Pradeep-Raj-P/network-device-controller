import assert from 'node:assert/strict'
import { test } from 'node:test'

import { sortDevices } from './sortDevices.js'

const devices = [
  { id: 1, device_name: 'AP 10', management_ip: '172.30.0.10', status: 'offline', last_seen: null },
  { id: 2, device_name: 'AP 2', management_ip: '172.30.0.2', status: 'online', last_seen: '2026-12-20T10:00:00Z' },
  { id: 3, device_name: 'AP 1', management_ip: '172.30.0.1', status: 'online', last_seen: '2026-12-21T10:00:00Z' },
]

test('sorts names and IP addresses naturally without mutating the source array', () => {
  assert.deepEqual(sortDevices(devices, 'name_asc').map(({ id }) => id), [3, 2, 1])
  assert.deepEqual(sortDevices(devices, 'ip').map(({ id }) => id), [3, 2, 1])
  assert.deepEqual(devices.map(({ id }) => id), [1, 2, 3])
})

test('sorts online devices first and last-seen timestamps newest first', () => {
  assert.deepEqual(sortDevices(devices, 'status').map(({ id }) => id), [3, 2, 1])
  assert.deepEqual(sortDevices(devices, 'last_seen').map(({ id }) => id), [3, 2, 1])
})

test('places devices without valid last-seen timestamps last', () => {
  const devicesWithInvalidTime = [
    { ...devices[0], last_seen: 'invalid' },
    ...devices.slice(1),
  ]

  assert.deepEqual(sortDevices(devicesWithInvalidTime, 'last_seen').map(({ id }) => id), [3, 2, 1])
})
