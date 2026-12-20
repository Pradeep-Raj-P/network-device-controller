import { useState } from 'react'

export default function DeviceDialog({ mode, device, onClose, onSave, saving, error }) {
  const [values, setValues] = useState({
    management_ip: '',
    device_name: device?.device_name || '',
    device_type: device?.device_type || '',
    mac_address: device?.mac_address || '',
    ssid: device?.configuration?.ssid || '',
    vlan_id: device?.configuration?.vlan_id ?? '',
    location: device?.configuration?.location || '',
  })
  const isOnboarding = mode === 'onboard'

  function updateField(event) {
    setValues((current) => ({ ...current, [event.target.name]: event.target.value }))
  }

  function submit(event) {
    event.preventDefault()
    const payload = isOnboarding
      ? { management_ip: values.management_ip.trim() }
      : {
          device_name: values.device_name.trim(),
          device_type: values.device_type.trim(),
          mac_address: values.mac_address.trim() || null,
          ssid: values.ssid.trim() || null,
          vlan_id: values.vlan_id === '' ? null : Number(values.vlan_id),
          location: values.location.trim() || null,
        }
    onSave(payload)
  }

  return (
    <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section className="dialog-card" role="dialog" aria-modal="true" aria-labelledby="dialog-title">
        <div className="dialog-heading">
          <div>
            <span className="eyebrow">{isOnboarding ? 'DEVICE ONBOARDING' : 'DEVICE CONFIGURATION'}</span>
            <h2 id="dialog-title">{isOnboarding ? 'Connect a device' : 'Edit device configuration'}</h2>
            <p>{isOnboarding ? 'The controller will verify the device over gRPC before adding it.' : 'Update device details and network settings. Network changes are synchronized to the device.'}</p>
          </div>
          <button className="icon-button close-button" type="button" aria-label="Close dialog" onClick={onClose}>×</button>
        </div>
        <form className="dialog-form" onSubmit={submit}>
          {isOnboarding ? (
            <label>
              Management IP address
              <input autoFocus name="management_ip" type="text" inputMode="decimal" placeholder="192.168.1.10" required value={values.management_ip} onChange={updateField} />
              <span className="field-hint">The device must be reachable on its configured gRPC port.</span>
            </label>
          ) : (
            <>
              <section className="dialog-section" aria-labelledby="device-fields-heading">
                <h3 className="dialog-section-title" id="device-fields-heading">Device details</h3>
                <label>Device name<input autoFocus name="device_name" maxLength="100" required value={values.device_name} onChange={updateField} /></label>
                <div className="dialog-field-grid">
                  <label>Device type<input name="device_type" maxLength="50" required value={values.device_type} onChange={updateField} /></label>
                  <label>MAC address<input name="mac_address" maxLength="17" placeholder="AA:BB:CC:DD:EE:FF" value={values.mac_address} onChange={updateField} /></label>
                </div>
                <span className="field-hint">Management IP is immutable after onboarding.</span>
              </section>
              <section className="dialog-section" aria-labelledby="network-fields-heading">
                <h3 className="dialog-section-title" id="network-fields-heading">Network configuration</h3>
                <label>Network name (SSID)<input name="ssid" maxLength="32" placeholder="Wireless network name" value={values.ssid} onChange={updateField} /></label>
                <div className="form-row">
                  <label>VLAN ID<input name="vlan_id" type="number" min="1" max="4094" placeholder="Optional" value={values.vlan_id} onChange={updateField} /></label>
                  <label>Location<input name="location" maxLength="200" placeholder="Building or floor" value={values.location} onChange={updateField} /></label>
                </div>
              </section>
            </>
          )}
          {error && <div className="dialog-error" role="alert">{error}</div>}
          <div className="dialog-actions">
            <button className="button button-secondary" type="button" onClick={onClose}>Cancel</button>
            <button className="button button-primary" type="submit" disabled={saving}>{saving ? 'Saving…' : isOnboarding ? 'Onboard device' : 'Save all changes'}</button>
          </div>
        </form>
      </section>
    </div>
  )
}
