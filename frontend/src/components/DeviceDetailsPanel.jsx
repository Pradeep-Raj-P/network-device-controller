import { useEffect, useState } from 'react'

import { api } from '../api/client.js'
import { formatLastSeen } from '../utils/format.js'
import StatusBadge from './StatusBadge.jsx'

export default function DeviceDetailsPanel({ device, onClose, onEdit, onDelete, onSaveConfiguration, onRetrySync, busy, notice }) {
  const [history, setHistory] = useState([])
  const [historyError, setHistoryError] = useState('')
  const [configuration, setConfiguration] = useState({
    ssid: device.configuration?.ssid || '',
    vlan_id: device.configuration?.vlan_id ?? '',
    location: device.configuration?.location || '',
  })

  useEffect(() => {
    let active = true
    const refreshHistory = () => {
      api.getStatusHistory(device.id)
        .then((items) => {
          if (active) {
            setHistory(items)
            setHistoryError('')
          }
        })
        .catch((error) => {
          if (active) setHistoryError(error.message)
        })
    }
    refreshHistory()
    const timer = window.setInterval(refreshHistory, 15_000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [device.id])

  function updateField(event) {
    setConfiguration((current) => ({ ...current, [event.target.name]: event.target.value }))
  }

  function submitConfiguration(event) {
    event.preventDefault()
    onSaveConfiguration({
      ssid: configuration.ssid.trim() || null,
      vlan_id: configuration.vlan_id === '' ? null : Number(configuration.vlan_id),
      location: configuration.location.trim() || null,
    })
  }

  return (
    <div className="drawer-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <aside className="details-panel" aria-label={`${device.device_name} details`}>
        <div className="details-topbar">
          <span className="eyebrow">DEVICE DETAILS</span>
          <button className="icon-button close-button" aria-label="Close details" onClick={onClose} type="button">×</button>
        </div>
        <div className="details-title">
          <span className="device-avatar device-avatar-large" aria-hidden="true">{device.device_name.slice(0, 1).toUpperCase()}</span>
          <div><h2>{device.device_name}</h2><p>{device.device_type}</p></div>
        </div>
        <div className="detail-status-row">
          <StatusBadge status={device.status} />
          <span className="detail-ip">{device.management_ip}</span>
        </div>
        <div className="details-actions">
          <button className="button button-secondary" onClick={() => onEdit(device)} type="button">Edit device</button>
          <button className="button button-danger" onClick={() => onDelete(device)} type="button">Remove</button>
        </div>
        {notice && (
          <div className={`notice detail-notice notice-${notice.kind}`} role={notice.kind === 'error' ? 'alert' : 'status'}>
            <span>{notice.kind === 'success' ? '✓' : '!'}</span>
            {notice.message}
          </div>
        )}

        <section className="detail-section">
          <div className="section-title-row"><h3>Device information</h3><span className="section-rule" /></div>
          <dl className="detail-list">
            <div><dt>Device ID</dt><dd className="mono">{device.device_id || '—'}</dd></div>
            <div><dt>MAC address</dt><dd className="mono">{device.mac_address || '—'}</dd></div>
            <div><dt>Last seen</dt><dd>{formatLastSeen(device.last_seen)}</dd></div>
          </dl>
        </section>

        <section className="detail-section">
          <div className="section-title-row">
            <h3>Configuration</h3>
            {device.configuration && <StatusBadge status={device.configuration.sync_status} />}
          </div>
          <form className="configuration-form" onSubmit={submitConfiguration}>
            <label>Network name (SSID)<input name="ssid" maxLength="32" placeholder="Wireless network name" value={configuration.ssid} onChange={updateField} /></label>
            <div className="form-row">
              <label>VLAN ID<input name="vlan_id" type="number" min="1" max="4094" placeholder="Optional" value={configuration.vlan_id} onChange={updateField} /></label>
              <label>Location<input name="location" maxLength="200" placeholder="Building or floor" value={configuration.location} onChange={updateField} /></label>
            </div>
            <div className="config-footer">
              <span>Version {device.configuration?.config_version ?? '—'}</span>
              <button className="button button-primary" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Save & sync'}</button>
            </div>
          </form>
          {device.configuration?.sync_status === 'out_of_sync' && (
            <div className="sync-retry">
              <span>Desired settings are waiting to be applied.</span>
              <button className="text-button" type="button" disabled={busy} onClick={() => onRetrySync(device)}>Retry sync</button>
            </div>
          )}
        </section>

        <section className="detail-section history-section">
          <div className="section-title-row"><h3>Status history</h3><span className="section-rule" /></div>
          {historyError ? <p className="inline-error">{historyError}</p> : history.length ? (
            <ol className="history-list">
              {history.map((event) => (
                <li key={event.id}>
                  <span className={`history-marker marker-${event.status}`} />
                  <span className="history-copy"><strong>Device {event.status}</strong><small>{formatLastSeen(event.changed_at)}</small></span>
                </li>
              ))}
            </ol>
          ) : <p className="muted">No connectivity changes have been recorded yet.</p>}
        </section>
      </aside>
    </div>
  )
}
