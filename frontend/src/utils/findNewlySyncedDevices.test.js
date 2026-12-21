import assert from 'node:assert/strict'
import test from 'node:test'

import { findNewlySyncedDevices } from './findNewlySyncedDevices.js'

test('finds devices that became synced after the previous dashboard refresh', () => {
  const devices = [
    { id: 1, device_name: 'Lobby AP', configuration: { sync_status: 'synced' } },
    { id: 2, device_name: 'Office AP', configuration: { sync_status: 'out_of_sync' } },
    { id: 3, device_name: 'New AP', configuration: { sync_status: 'synced' } },
  ]

  const changed = findNewlySyncedDevices(
    new Map([[1, 'out_of_sync'], [2, 'out_of_sync']]),
    devices,
  )

  assert.deepEqual(changed.map((device) => device.device_name), ['Lobby AP'])
})
