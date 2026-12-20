import assert from 'node:assert/strict'
import { test } from 'node:test'

import { filterDevices } from './filterDevices.js'

const devices = [
  {
    id: 1,
    device_name: 'Lobby AP',
    device_id: 'ap-lobby',
    device_type: 'Access point',
    management_ip: '172.30.0.11',
    status: 'online',
    configuration: { ssid: 'Guest WiFi', location: 'Lobby', vlan_id: 24, sync_status: 'synced' },
  },
  {
    id: 2,
    device_name: 'Floor 2 AP',
    device_id: 'ap-floor-2',
    device_type: 'Access point',
    management_ip: '172.30.0.12',
    status: 'offline',
    configuration: { ssid: 'Staff', location: 'Floor 2', vlan_id: 80, sync_status: 'out_of_sync' },
  },
]

test('search filters by device fields and configuration values', () => {
  assert.deepEqual(filterDevices(devices, { query: 'guest wifi' }).map(({ id }) => id), [1])
  assert.deepEqual(filterDevices(devices, { query: '172.30.0.12' }).map(({ id }) => id), [2])
})

test('status and sync filters can be combined', () => {
  assert.deepEqual(
    filterDevices(devices, { status: 'offline', sync: 'out_of_sync' }).map(({ id }) => id),
    [2],
  )
  assert.deepEqual(filterDevices(devices, { status: 'online', sync: 'out_of_sync' }), [])
})
