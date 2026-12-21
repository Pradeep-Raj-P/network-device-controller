function compareNames(left, right) {
  return left.device_name.localeCompare(right.device_name, undefined, {
    numeric: true,
    sensitivity: 'base',
  })
}

function compareLastSeen(left, right) {
  const leftTime = left.last_seen ? Date.parse(left.last_seen) : Number.NaN
  const rightTime = right.last_seen ? Date.parse(right.last_seen) : Number.NaN
  const leftHasTime = Number.isFinite(leftTime)
  const rightHasTime = Number.isFinite(rightTime)

  if (!leftHasTime && !rightHasTime) return compareNames(left, right)
  if (!leftHasTime) return 1
  if (!rightHasTime) return -1
  return rightTime - leftTime || compareNames(left, right)
}

export function sortDevices(devices, order = 'name_asc') {
  const comparators = {
    name_asc: compareNames,
    name_desc: (left, right) => compareNames(right, left),
    status: (left, right) => {
      const statusOrder = { online: 0, offline: 1 }
      return (statusOrder[left.status] ?? 2) - (statusOrder[right.status] ?? 2)
        || compareNames(left, right)
    },
    last_seen: compareLastSeen,
    ip: (left, right) => left.management_ip.localeCompare(right.management_ip, undefined, {
      numeric: true,
      sensitivity: 'base',
    }),
  }

  const compare = comparators[order] || comparators.name_asc
  return [...devices].sort(compare)
}
