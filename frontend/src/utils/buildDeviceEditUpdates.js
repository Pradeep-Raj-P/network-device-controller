const DEVICE_FIELDS = ['device_name', 'device_type', 'mac_address']
const CONFIGURATION_FIELDS = ['ssid', 'vlan_id', 'location']

export function buildDeviceEditUpdates(device, values) {
  const deviceUpdates = {}
  for (const field of DEVICE_FIELDS) {
    const value = field === 'mac_address'
      ? values[field].trim() || null
      : values[field].trim()
    if (value !== (device[field] ?? null)) deviceUpdates[field] = value
  }

  const configurationUpdates = {}
  for (const field of CONFIGURATION_FIELDS) {
    const value = field === 'vlan_id'
      ? values[field] === '' ? null : Number(values[field])
      : values[field].trim() || null
    if (value !== (device.configuration?.[field] ?? null)) {
      configurationUpdates[field] = value
    }
  }

  return { deviceUpdates, configurationUpdates }
}
