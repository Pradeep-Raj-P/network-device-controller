import StatusBadge from './StatusBadge.jsx'
import { formatLastSeen } from '../utils/format.js'

function DeviceActions({ device, onOpen, onEdit, onDelete }) {
  return (
    <div className="table-actions">
      <button className="text-button" onClick={() => onOpen(device)} type="button">
        Details
      </button>
      <button className="icon-button" aria-label={`Edit ${device.device_name}`} onClick={() => onEdit(device)} type="button">
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="m13.8 3.2 3 3-9.7 9.7-4.1 1.1 1.1-4.1 9.7-9.7Zm-1.1 1.1 3 3" /></svg>
      </button>
      <button className="icon-button danger-icon" aria-label={`Delete ${device.device_name}`} onClick={() => onDelete(device)} type="button">
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 6h12m-10 0 .7 10h6.6L14 6M8 6V4h4v2m-3 3v4m2-4v4" /></svg>
      </button>
    </div>
  )
}

export default function DeviceTable({ devices, isFiltered, onClearFilters, onOpen, onEdit, onDelete }) {
  if (!devices.length) {
    return (
      <div className="empty-state">
        <div className="empty-mark" aria-hidden="true">◎</div>
        <h3>{isFiltered ? 'No matching devices' : 'No devices registered'}</h3>
        <p>{isFiltered ? 'Try another search or clear the selected filters.' : 'Onboard a reachable access point to begin managing your network.'}</p>
        {isFiltered && <button className="clear-filters empty-clear" type="button" onClick={onClearFilters}>Clear filters</button>}
      </div>
    )
  }

  return (
    <div className="table-scroll">
      <table className="device-table">
        <thead>
          <tr>
            <th>Device</th>
            <th>Management IP</th>
            <th>Connectivity</th>
            <th>Configuration</th>
            <th>Last seen</th>
            <th aria-label="Actions" />
          </tr>
        </thead>
        <tbody>
          {devices.map((device) => {
            const config = device.configuration
            return (
              <tr key={device.id}>
                <td>
                  <button className="device-name-button" onClick={() => onOpen(device)} type="button">
                    <span className="device-avatar" aria-hidden="true">{device.device_name.slice(0, 1).toUpperCase()}</span>
                    <span>
                      <strong>{device.device_name}</strong>
                      <small>{device.device_type}</small>
                    </span>
                  </button>
                </td>
                <td className="mono">{device.management_ip}</td>
                <td><StatusBadge status={device.status} /></td>
                <td>
                  {config ? (
                    <div className="config-cell">
                      <strong>{config.ssid || 'Not configured'}</strong>
                      <small>VLAN {config.vlan_id ?? '—'} <span>·</span> v{config.config_version}</small>
                      <StatusBadge status={config.sync_status} />
                    </div>
                  ) : <span className="muted">No configuration</span>}
                </td>
                <td className="last-seen">{formatLastSeen(device.last_seen)}</td>
                <td><DeviceActions device={device} onOpen={onOpen} onEdit={onEdit} onDelete={onDelete} /></td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
