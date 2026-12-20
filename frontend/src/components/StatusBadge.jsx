export default function StatusBadge({ status }) {
  const label = status === 'synced' ? 'Synced' : status === 'online' ? 'Online' : status === 'offline' ? 'Offline' : 'Out of sync'
  return (
    <span className={`status-badge status-${status}`}>
      <span className="status-dot" aria-hidden="true" />
      {label}
    </span>
  )
}
