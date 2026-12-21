export function findNewlySyncedDevices(previousStatuses, devices) {
  return devices.filter((device) => (
    previousStatuses.get(device.id) === 'out_of_sync'
    && device.configuration?.sync_status === 'synced'
  ))
}
