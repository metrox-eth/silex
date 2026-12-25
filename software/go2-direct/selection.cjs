// Choose only an unambiguous paired Go2 from the signed-in account.
// This suffix is a device selector, never an authentication factor.
exports.chooseGo2 = (devices, suffix) => {
  const value = String(suffix).trim().toUpperCase()
  if (!Array.isArray(devices) || !/^[A-Z0-9]{4}$/.test(value)) return null
  const matches = devices.filter(d => typeof d?.sn === 'string'
    && /^B42D[A-Za-z0-9]{12}$/.test(d.sn)
    && d.sn.slice(-4).toUpperCase() === value)
  return matches.length === 1 ? matches[0] : null
}
