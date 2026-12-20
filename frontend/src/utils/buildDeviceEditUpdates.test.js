import assert from 'node:assert/strict'
import { test } from 'node:test'

import { buildDeviceEditUpdates } from './buildDeviceEditUpdates.js'

const device = {
  device_name: 'Office AP',
  device_type: 'wireless_access_point',
  mac_address: 'AA:BB:CC:DD:EE:FF',
  configuration: {
    ssid: 'Office',
    vlan_id: 20,
    location: 'Floor 1',
  },
}

test('builds separate device and configuration updates and converts form values', () => {
  const updates = buildDeviceEditUpdates(device, {
    device_name: 'Lobby AP',
    device_type: 'wireless_router',
    mac_address: '',
    ssid: 'Guest',
    vlan_id: '30',
    location: 'Lobby',
  })

  assert.deepEqual(updates, {
    deviceUpdates: {
      device_name: 'Lobby AP',
      device_type: 'wireless_router',
      mac_address: null,
    },
    configurationUpdates: {
      ssid: 'Guest',
      vlan_id: 30,
      location: 'Lobby',
    },
  })
})

test('omits unchanged fields so metadata-only edits do not trigger configuration sync', () => {
  const updates = buildDeviceEditUpdates(device, {
    device_name: 'Office AP',
    device_type: 'wireless_access_point',
    mac_address: 'AA:BB:CC:DD:EE:FF',
    ssid: 'Office',
    vlan_id: '20',
    location: 'Floor 1',
  })

  assert.deepEqual(updates, {
    deviceUpdates: {},
    configurationUpdates: {},
  })
})

test('represents cleared optional configuration fields as null', () => {
  const updates = buildDeviceEditUpdates(device, {
    device_name: 'Office AP',
    device_type: 'wireless_access_point',
    mac_address: 'AA:BB:CC:DD:EE:FF',
    ssid: '',
    vlan_id: '',
    location: '',
  })

  assert.deepEqual(updates.configurationUpdates, {
    ssid: null,
    vlan_id: null,
    location: null,
  })
})
