export function filterDevices(devices, filters = {}) {
  const query = filters.query?.trim().toLocaleLowerCase() || ''
  const status = filters.status || 'all'
  const sync = filters.sync || 'all'

  return devices.filter((device) => {
    if (status !== 'all' && device.status !== status) return false
    if (sync !== 'all' && device.configuration?.sync_status !== sync) return false
    if (!query) return true

    return [
      device.device_name,
      device.device_id,
      device.device_type,
      device.management_ip,
      device.mac_address,
      device.configuration?.ssid,
      device.configuration?.location,
      device.configuration?.vlan_id,
    ].some((value) => String(value ?? '').toLocaleLowerCase().includes(query))
  })
}
