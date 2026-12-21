import { useCallback, useEffect, useMemo, useRef, useState } from 'react'

import { api } from './api/client.js'
import DeviceDetailsPanel from './components/DeviceDetailsPanel.jsx'
import DeviceDialog from './components/DeviceDialog.jsx'
import DeviceTable from './components/DeviceTable.jsx'
import MetricCard from './components/MetricCard.jsx'
import { buildDeviceEditUpdates } from './utils/buildDeviceEditUpdates.js'
import { findNewlySyncedDevices } from './utils/findNewlySyncedDevices.js'
import { filterDevices } from './utils/filterDevices.js'
import { sortDevices } from './utils/sortDevices.js'
import './App.css'

const REFRESH_INTERVAL_MS = 15_000

function App() {
  const [devices, setDevices] = useState([])
  const [summary, setSummary] = useState({
    total_devices: 0,
    online_devices: 0,
    offline_devices: 0,
    last_checked: null,
  })
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [notice, setNotice] = useState(null)
  const [lastUpdated, setLastUpdated] = useState(null)
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [syncFilter, setSyncFilter] = useState('all')
  const [sortOrder, setSortOrder] = useState('name_asc')
  const [activeSection, setActiveSection] = useState(() => (
    window.location.hash === '#devices' ? 'devices' : 'overview'
  ))
  const [selectedDeviceId, setSelectedDeviceId] = useState(null)
  const [dialogMode, setDialogMode] = useState(null)
  const [dialogDevice, setDialogDevice] = useState(null)
  const [dialogError, setDialogError] = useState('')
  const [detailNotice, setDetailNotice] = useState(null)
  const [working, setWorking] = useState(false)
  const previousSyncStatuses = useRef(new Map())
  const handledSyncNotifications = useRef(new Set())

  const loadDashboard = useCallback(async (quiet = false) => {
    if (quiet) setRefreshing(true)
    else setLoading(true)
    try {
      const [nextDevices, nextSummary] = await Promise.all([
        api.getDevices(),
        api.getSummary(),
      ])
      const newlySynced = findNewlySyncedDevices(
        previousSyncStatuses.current,
        nextDevices,
      )
      const shouldNotify = newlySynced.filter((device) => {
        const wasHandled = handledSyncNotifications.current.delete(device.id)
        return !wasHandled
      })
      previousSyncStatuses.current = new Map(
        nextDevices.map((device) => [device.id, device.configuration?.sync_status]),
      )
      setDevices(nextDevices)
      setSummary(nextSummary)
      setLastUpdated(new Date())
      setLoadError('')
      if (shouldNotify.length) {
        const names = shouldNotify.map((device) => device.device_name).join(', ')
        showNotice('success', `Automatic configuration sync completed for ${names}.`)
      }
    } catch (error) {
      setLoadError(error.message)
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  useEffect(() => {
    const initialLoad = window.setTimeout(() => loadDashboard(), 0)
    const timer = window.setInterval(() => loadDashboard(true), REFRESH_INTERVAL_MS)
    return () => {
      window.clearTimeout(initialLoad)
      window.clearInterval(timer)
    }
  }, [loadDashboard])

  useEffect(() => {
    function syncActiveSection() {
      setActiveSection(window.location.hash === '#devices' ? 'devices' : 'overview')
    }

    window.addEventListener('hashchange', syncActiveSection)
    return () => window.removeEventListener('hashchange', syncActiveSection)
  }, [])

  const selectedDevice = devices.find((device) => device.id === selectedDeviceId)
  const controllerStatus = loading
    ? 'Connecting to controller'
    : loadError
      ? 'Controller unavailable'
      : 'Controller online'
  const filteredDevices = useMemo(() => {
    const filtered = filterDevices(devices, { query, status: statusFilter, sync: syncFilter })
    return sortDevices(filtered, sortOrder)
  }, [devices, query, statusFilter, syncFilter, sortOrder])
  const hasFilters = Boolean(query.trim()) || statusFilter !== 'all' || syncFilter !== 'all'
  const syncIssues = devices.filter((device) => device.configuration?.sync_status === 'out_of_sync').length

  function showNotice(kind, message) {
    setNotice({ kind, message })
  }

  function openEdit(device) {
    setDialogDevice(device)
    setDialogError('')
    setDialogMode('edit')
  }

  function openDetails(device) {
    setDetailNotice(null)
    setSelectedDeviceId(device.id)
  }

  function clearFilters() {
    setQuery('')
    setStatusFilter('all')
    setSyncFilter('all')
  }

  function suppressNextSyncNotification(deviceId, syncStatus) {
    if (
      previousSyncStatuses.current.get(deviceId) === 'out_of_sync'
      && syncStatus === 'synced'
    ) {
      handledSyncNotifications.current.add(deviceId)
    }
  }

  async function saveDevice(payload) {
    setWorking(true)
    let deviceDetailsSaved = false
    try {
      if (dialogMode === 'onboard') {
        const added = await api.onboardDevice(payload.management_ip)
        setSelectedDeviceId(added.id)
        const message = `${added.device_name} was onboarded successfully.`
        setDetailNotice({ kind: 'success', message })
        showNotice('success', message)
      } else {
        const { deviceUpdates, configurationUpdates } = buildDeviceEditUpdates(dialogDevice, payload)
        const hasDeviceUpdates = Object.keys(deviceUpdates).length > 0
        const hasConfigurationUpdates = Object.keys(configurationUpdates).length > 0
        let configurationResult = null

        if (hasDeviceUpdates) {
          const updatedDevice = await api.updateDevice(dialogDevice.id, deviceUpdates)
          suppressNextSyncNotification(
            dialogDevice.id,
            updatedDevice.configuration?.sync_status,
          )
          deviceDetailsSaved = true
        }
        if (hasConfigurationUpdates) {
          configurationResult = await api.updateConfiguration(dialogDevice.id, configurationUpdates)
          suppressNextSyncNotification(
            dialogDevice.id,
            configurationResult.sync_status,
          )
        }

        const message = configurationResult
          ? `${hasDeviceUpdates ? 'Device details updated. ' : ''}Network configuration v${configurationResult.config_version} ${configurationResult.sync_status === 'synced' ? 'synchronized.' : 'saved but not synchronized.'}`
          : hasDeviceUpdates
            ? 'Device details have been updated.'
            : 'No changes to save.'
        const noticeKind = configurationResult?.sync_status !== undefined && configurationResult.sync_status !== 'synced'
          ? 'error'
          : 'success'
        showNotice(noticeKind, message)
        if (selectedDeviceId === dialogDevice.id) {
          setDetailNotice({ kind: noticeKind, message })
        }
      }
      setDialogError('')
      setDialogMode(null)
      await loadDashboard(true)
    } catch (error) {
      const message = deviceDetailsSaved
        ? `Device details were saved, but the network configuration update failed: ${error.message}`
        : error.message
      setDialogError(message)
      if (deviceDetailsSaved) {
        showNotice('error', message)
        if (selectedDeviceId === dialogDevice.id) {
          setDetailNotice({ kind: 'error', message })
        }
      }
      if (dialogMode === 'edit') await loadDashboard(true)
    } finally {
      setWorking(false)
    }
  }

  async function saveConfiguration(device, payload) {
    setWorking(true)
    try {
      const result = await api.updateConfiguration(device.id, payload)
      suppressNextSyncNotification(device.id, result.sync_status)
      const message = result.sync_status === 'synced'
        ? `Configuration v${result.config_version} synchronized.`
        : 'Configuration was saved but could not be synchronized.'
      const kind = result.sync_status === 'synced' ? 'success' : 'error'
      showNotice(kind, message)
      setDetailNotice({ kind, message })
      await loadDashboard(true)
    } catch (error) {
      showNotice('error', error.message)
      setDetailNotice({ kind: 'error', message: error.message })
      await loadDashboard(true)
    } finally {
      setWorking(false)
    }
  }

  async function retrySync(device) {
    setWorking(true)
    try {
      const result = await api.retryConfigurationSync(device.id)
      suppressNextSyncNotification(device.id, result.sync_status)
      const message = `Configuration v${result.config_version} is synchronized.`
      showNotice('success', message)
      setDetailNotice({ kind: 'success', message })
      await loadDashboard(true)
    } catch (error) {
      showNotice('error', error.message)
      setDetailNotice({ kind: 'error', message: error.message })
      await loadDashboard(true)
    } finally {
      setWorking(false)
    }
  }

  async function deleteDevice(device) {
    if (!window.confirm(`Remove ${device.device_name} from the controller?`)) return
    setWorking(true)
    try {
      await api.deleteDevice(device.id)
      if (selectedDeviceId === device.id) {
        setSelectedDeviceId(null)
        setDetailNotice(null)
      }
      showNotice('success', `${device.device_name} was removed.`)
      await loadDashboard(true)
    } catch (error) {
      showNotice('error', error.message)
      if (selectedDeviceId === device.id) {
        setDetailNotice({ kind: 'error', message: error.message })
      }
    } finally {
      setWorking(false)
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#overview"
          aria-label="Network Device Controller overview"
          onClick={() => setActiveSection('overview')}
        >
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 32 32">
              <circle cx="8" cy="16" r="3" />
              <circle cx="23" cy="8" r="3" />
              <circle cx="23" cy="24" r="3" />
              <path d="m10.7 14.6 9.5-5M10.7 17.4l9.5 5" />
            </svg>
          </span>
          <span className="brand-name">Network Device Controller</span>
        </a>
        <div className="sidebar-label">MANAGEMENT</div>
        <nav className="side-nav" aria-label="Main navigation">
          <a
            className={`nav-item ${activeSection === 'overview' ? 'nav-active' : ''}`}
            href="#overview"
            onClick={() => setActiveSection('overview')}
          >
            <svg viewBox="0 0 20 20" aria-hidden="true"><rect x="3" y="3" width="5" height="6" rx="1" /><rect x="12" y="3" width="5" height="4" rx="1" /><rect x="12" y="10" width="5" height="7" rx="1" /><rect x="3" y="12" width="5" height="5" rx="1" /></svg>
            Overview
          </a>
          <a
            className={`nav-item ${activeSection === 'devices' ? 'nav-active' : ''}`}
            href="#devices"
            onClick={() => setActiveSection('devices')}
          >
            <svg viewBox="0 0 20 20" aria-hidden="true"><rect x="3" y="4" width="14" height="9" rx="2" /><path d="M7 16h6m-3-3v3M7 8h.01M10 8h.01M13 8h.01" /></svg>
            Device inventory <span className="nav-count">{devices.length}</span>
          </a>
        </nav>
        <div className="sidebar-bottom">
          <div className="controller-card">
            <span className={`controller-led ${loadError ? 'controller-led-error' : ''} ${loading ? 'controller-led-pending' : ''}`} />
            <div><strong>{controllerStatus}</strong><small>{loadError ? 'Check the controller API' : loading ? 'Connecting to API' : 'API connection active'}</small></div>
          </div>
          <span className="sidebar-version">Network Device Controller</span>
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar">
          <div className="breadcrumbs">
            <span>Network Device Controller</span>
            <span className="crumb-slash">/</span>
            <strong>{activeSection === 'devices' ? 'Device inventory' : 'Overview'}</strong>
          </div>
          <div className="topbar-right">
            <span className="refresh-caption">{lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : 'Live updates enabled'}</span>
            <button className={`icon-button refresh-button ${refreshing ? 'is-refreshing' : ''}`} onClick={() => loadDashboard(true)} type="button" aria-label="Refresh dashboard" disabled={refreshing}>
              <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M16 8a6 6 0 0 0-10.4-2L4 7.5M4 4v3.5h3.5M4 12a6 6 0 0 0 10.4 2L16 12.5M16 16v-3.5h-3.5" /></svg>
            </button>
            <span className="user-avatar" aria-label="Controller administrator">NC</span>
          </div>
        </header>

        <div className="page-content">
          <section className="page-heading">
            <div>
              <span className="eyebrow">NETWORK DEVICE MANAGEMENT</span>
              <h1>Device fleet overview</h1>
              <p>Onboarding, health and configuration for every managed access point.</p>
            </div>
            <button className="button button-primary onboard-button" onClick={() => { setDialogDevice(null); setDialogError(''); setDialogMode('onboard') }} type="button">
              <span aria-hidden="true">+</span> Onboard device
            </button>
          </section>

          {notice && (
            <div className={`notice notice-${notice.kind}`} role={notice.kind === 'error' ? 'alert' : 'status'}>
              <span>{notice.kind === 'success' ? '✓' : '!'}</span>
              {notice.message}
              <button type="button" aria-label="Dismiss message" onClick={() => setNotice(null)}>×</button>
            </div>
          )}
          {loadError && (
            <div className="notice notice-error" role="alert">
              <span>!</span>{loadError}
              <button className="text-button" type="button" onClick={() => loadDashboard(true)}>Try again</button>
            </div>
          )}

          <section className="metrics-grid" aria-label="Device summary">
            <MetricCard label="Registered devices" value={summary.total_devices} note="Across this controller" tone="ink" />
            <MetricCard label="Online" value={summary.online_devices} note="Responding to health checks" tone="green" />
            <MetricCard label="Offline" value={summary.offline_devices} note="Needs attention" tone="amber" />
            <MetricCard label="Sync attention" value={syncIssues} note="Configurations out of sync" tone="sage" />
          </section>

          <section className="devices-section" id="devices">
            <div className="section-heading">
              <div>
                <h2>Network topology <span className="count-pill">{devices.length}</span></h2>
                <p>Live connectivity, configuration and controls for each managed endpoint.</p>
              </div>
              <div className="table-tools">
                <label className="search-field">
                  <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.7" cy="8.7" r="5.3" /><path d="m13 13 4 4" /></svg>
                  <input aria-label="Search devices" placeholder="Search name, IP, SSID..." value={query} onChange={(event) => setQuery(event.target.value)} />
                  {query && <button aria-label="Clear search" onClick={() => setQuery('')} type="button">×</button>}
                </label>
                <label className="filter-field">
                  <span>Status</span>
                  <select aria-label="Filter by device status" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
                    <option value="all">All devices</option>
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                  </select>
                </label>
                <label className="filter-field">
                  <span>Configuration</span>
                  <select aria-label="Filter by configuration status" value={syncFilter} onChange={(event) => setSyncFilter(event.target.value)}>
                    <option value="all">All configs</option>
                    <option value="synced">Synced</option>
                    <option value="out_of_sync">Out of sync</option>
                  </select>
                </label>
                <label className="filter-field">
                  <span>Sort by</span>
                  <select aria-label="Sort devices" value={sortOrder} onChange={(event) => setSortOrder(event.target.value)}>
                    <option value="name_asc">Name A–Z</option>
                    <option value="name_desc">Name Z–A</option>
                    <option value="status">Online first</option>
                    <option value="last_seen">Recently seen</option>
                    <option value="ip">Management IP</option>
                  </select>
                </label>
                {hasFilters && (
                  <button className="clear-filters" type="button" onClick={clearFilters}>
                    Clear filters
                  </button>
                )}
              </div>
            </div>

            {loading ? (
              <div className="loading-state"><span className="spinner" /> Loading device inventory…</div>
            ) : (
              <DeviceTable
                devices={filteredDevices}
                isFiltered={hasFilters}
                onClearFilters={clearFilters}
                onOpen={openDetails}
                onEdit={openEdit}
                onDelete={deleteDevice}
                onRetrySync={retrySync}
                busy={working}
              />
            )}
            <footer className="table-footer">
              <span>Showing {filteredDevices.length} of {devices.length} devices</span>
              <span>Health checks every 60 seconds <span className="footer-divider">·</span> UI refreshes every 15 seconds</span>
            </footer>
          </section>

          <footer className="page-footer">
            <span>Network Device Controller</span>
            <span>Last health check {summary.last_checked ? new Date(summary.last_checked).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'pending first check'}</span>
          </footer>
        </div>
      </main>

      {selectedDevice && (
        <DeviceDetailsPanel
          key={`${selectedDevice.id}-${selectedDevice.configuration?.config_version ?? 0}`}
          device={selectedDevice}
          onClose={() => { setSelectedDeviceId(null); setDetailNotice(null) }}
          onEdit={openEdit}
          onDelete={deleteDevice}
          onSaveConfiguration={(payload) => saveConfiguration(selectedDevice, payload)}
          onRetrySync={retrySync}
          busy={working}
          notice={detailNotice}
        />
      )}
      {dialogMode && (
        <DeviceDialog
          mode={dialogMode}
          device={dialogDevice}
          onClose={() => { setDialogMode(null); setDialogError('') }}
          onSave={saveDevice}
          saving={working}
          error={dialogError}
        />
      )}
    </div>
  )
}

export default App
