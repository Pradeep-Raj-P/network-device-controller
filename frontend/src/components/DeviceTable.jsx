import StatusBadge from './StatusBadge.jsx'
import { formatLastSeen } from '../utils/format.js'

function AccessPointIcon() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect x="5" y="12" width="22" height="13" rx="4" />
      <path d="M11 12a5 5 0 0 1 10 0M14 18h.01M18 18h.01M16 21v.01" />
    </svg>
  )
}

function DeviceActions({ device, onOpen, onEdit, onDelete, onRetrySync, busy }) {
  return (
    <div className="device-card-actions" aria-label={`${device.device_name} actions`}>
      {device.configuration?.sync_status === 'out_of_sync' && (
        <button
          className="device-action device-action-sync"
          onClick={() => onRetrySync(device)}
          type="button"
          disabled={busy}
          aria-label={`Retry sync for ${device.device_name}`}
        >
          <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M16 8a6 6 0 0 0-10.4-2L4 7.5M4 4v3.5h3.5M4 12a6 6 0 0 0 10.4 2L16 12.5M16 16v-3.5h-3.5" /></svg>
          Retry sync
        </button>
      )}
      <button className="device-action" onClick={() => onOpen(device)} type="button" aria-label={`View ${device.device_name}`}>
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M2.5 10s2.7-5 7.5-5 7.5 5 7.5 5-2.7 5-7.5 5-7.5-5-7.5-5Z" /><circle cx="10" cy="10" r="2" /></svg>
        View details
      </button>
      <button className="device-action" onClick={() => onEdit(device)} type="button" aria-label={`Edit ${device.device_name}`}>
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="m13.8 3.2 3 3-9.7 9.7-4.1 1.1 1.1-4.1 9.7-9.7Zm-1.1 1.1 3 3" /></svg>
        Edit
      </button>
      <button className="device-action device-action-danger" onClick={() => onDelete(device)} type="button" aria-label={`Delete ${device.device_name}`}>
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 6h12m-10 0 .7 10h6.6L14 6M8 6V4h4v2m-3 3v4m2-4v4" /></svg>
        Delete
      </button>
    </div>
  )
}

function NetworkTopology({ devices, onOpen }) {
  const onlineCount = devices.filter((device) => device.status === 'online').length

  return (
    <div className="topology-panel" aria-label="Network topology">
      <div className="topology-controller">
        <span className="topology-controller-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24"><path d="M12 3v5m0 0-6 4m6-4 6 4M6 12v5m12-5v5M3 19h18" /><circle cx="12" cy="8" r="1.5" /><circle cx="6" cy="12" r="1.5" /><circle cx="18" cy="12" r="1.5" /></svg>
        </span>
        <span className="topology-controller-copy">
          <strong>Controller</strong>
          <small>REST API · gRPC device link</small>
        </span>
        <span className="topology-live"><span /> Live</span>
      </div>
      <div className="topology-link" aria-hidden="true"><span /></div>
      <div className="topology-endpoints">
        {devices.map((device, index) => (
          <button
            className={`topology-endpoint ${device.status === 'online' ? 'endpoint-online' : 'endpoint-offline'}`}
            key={device.id}
            onClick={() => onOpen(device)}
            type="button"
            aria-label={`Open ${device.device_name}, ${device.status}`}
            title={`${device.device_name} · ${device.management_ip}`}
          >
            <span className="topology-endpoint-number">{String(index + 1).padStart(2, '0')}</span>
            <span className="topology-endpoint-dot" />
            <span className="topology-endpoint-name">{device.device_name}</span>
          </button>
        ))}
        {!devices.length && <span className="topology-empty">No endpoints match these filters</span>}
      </div>
      <div className="topology-summary">
        <span><strong>{devices.length}</strong> endpoints in view</span>
        <span className="topology-summary-divider" />
        <span><strong>{onlineCount}</strong> responding</span>
      </div>
    </div>
  )
}

function DeviceCard({ device, onOpen, onEdit, onDelete, onRetrySync, busy }) {
  const config = device.configuration

  return (
    <article className={`device-card ${device.status === 'online' ? 'device-card-online' : 'device-card-offline'}`}>
      <div className="device-card-topline">
        <span className="device-kind"><AccessPointIcon /> ACCESS POINT</span>
        <StatusBadge status={device.status} />
      </div>

      <button className="device-card-heading" onClick={() => onOpen(device)} type="button">
        <span className="device-card-avatar" aria-hidden="true">{device.device_name.slice(0, 1).toUpperCase()}</span>
        <span className="device-card-title">
          <strong>{device.device_name}</strong>
          <small>{device.device_type}</small>
        </span>
        <svg className="device-card-open" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 10h10m-4-4 4 4-4 4" /></svg>
      </button>

      <div className="device-card-address">
        <span className="device-card-address-label">MANAGEMENT ADDRESS</span>
        <span className="mono">{device.management_ip}</span>
      </div>

      <div className="device-card-config">
        <div className="device-card-config-heading">
          <span>NETWORK CONFIG</span>
          {config && <StatusBadge status={config.sync_status} />}
        </div>
        <div className="device-card-config-values">
          <div>
            <small>SSID</small>
            <strong title={config?.ssid || 'Not configured'}>{config?.ssid || 'Not configured'}</strong>
          </div>
          <div>
            <small>VLAN</small>
            <strong>{config?.vlan_id ?? '—'}</strong>
          </div>
          <div>
            <small>VERSION</small>
            <strong>{config ? `v${config.config_version}` : '—'}</strong>
          </div>
        </div>
        {config?.location && <div className="device-card-location"><span aria-hidden="true">⌖</span>{config.location}</div>}
      </div>

      <div className="device-card-last-seen">
        <span className="device-card-last-seen-dot" />
        Last seen <strong>{formatLastSeen(device.last_seen)}</strong>
      </div>

      <DeviceActions
        device={device}
        onOpen={onOpen}
        onEdit={onEdit}
        onDelete={onDelete}
        onRetrySync={onRetrySync}
        busy={busy}
      />
    </article>
  )
}

export default function DeviceTable({
  devices,
  isFiltered,
  onClearFilters,
  onOpen,
  onEdit,
  onDelete,
  onRetrySync,
  busy,
}) {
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
    <div className="fleet-view">
      <NetworkTopology devices={devices} onOpen={onOpen} />
      <div className="device-card-grid">
        {devices.map((device) => (
          <DeviceCard
            key={device.id}
            device={device}
            onOpen={onOpen}
            onEdit={onEdit}
            onDelete={onDelete}
            onRetrySync={onRetrySync}
            busy={busy}
          />
        ))}
      </div>
    </div>
  )
}
