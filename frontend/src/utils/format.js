export function formatLastSeen(value) {
  if (!value) return 'Never'
  const date = new Date(value)
  return Number.isNaN(date.valueOf())
    ? 'Unknown'
    : date.toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
}
