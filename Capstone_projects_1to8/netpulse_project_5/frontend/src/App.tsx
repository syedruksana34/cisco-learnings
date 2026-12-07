import { useEffect, useState } from 'react'
import { Activity, CircleCheck, CircleX, Network, RefreshCw, Router, Server } from 'lucide-react'
import './App.css'

type DeviceType = 'router' | 'switch' | 'server'
type DeviceStatus = 'online' | 'offline'

type Device = {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

function isDevice(value: unknown): value is Device {
  if (typeof value !== 'object' || value === null) return false
  const record = value as Record<string, unknown>
  return (
    typeof record.device_id === 'string' &&
    typeof record.name === 'string' &&
    (record.device_type === 'router' || record.device_type === 'switch' || record.device_type === 'server') &&
    typeof record.ip_address === 'string' &&
    (record.status === 'online' || record.status === 'offline')
  )
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      try {
        const response = await fetch('/api/devices', {
          headers: { Accept: 'application/json' },
          signal: controller.signal,
        })
        if (!response.ok) throw new Error('The device service returned an error.')

        const payload: unknown = await response.json()
        if (!Array.isArray(payload) || !payload.every(isDevice)) {
          throw new Error('The device service returned an unexpected response.')
        }

        setDevices(payload)
        setError(null)
      } catch {
        if (!controller.signal.aborted) {
          setError('Unable to load devices. Check the FastAPI service and try again.')
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadDevices()
    return () => controller.abort()
  }, [reloadKey])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.length - onlineCount

  function retryLoad() {
    setError(null)
    setLoading(true)
    setReloadKey((key) => key + 1)
  }

  return (
    <main className="dashboard-shell">
      <header className="page-header">
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true">
            <Network size={21} strokeWidth={2.2} />
          </div>
          <div>
            <p className="eyebrow">Network operations</p>
            <h1>NetPulse</h1>
            <p className="page-subtitle">Device inventory</p>
          </div>
        </div>
        <div className={`connection-state ${error ? 'connection-error' : ''}`} role="status">
          <span className="connection-dot" aria-hidden="true" />
          {loading ? 'Connecting to API' : error ? 'API unavailable' : 'Live inventory'}
        </div>
      </header>

      <section className="summary-grid" aria-label="Device totals">
        <article className="summary-card total-card">
          <div className="summary-icon" aria-hidden="true"><Network size={20} /></div>
          <p className="summary-label">Total devices</p>
          <p className="summary-value">{loading && devices.length === 0 ? '—' : devices.length}</p>
        </article>
        <article className="summary-card online-card">
          <div className="summary-icon" aria-hidden="true"><CircleCheck size={20} /></div>
          <p className="summary-label">Online devices</p>
          <p className="summary-value">{loading && devices.length === 0 ? '—' : onlineCount}</p>
        </article>
        <article className="summary-card offline-card">
          <div className="summary-icon" aria-hidden="true"><CircleX size={20} /></div>
          <p className="summary-label">Offline devices</p>
          <p className="summary-value">{loading && devices.length === 0 ? '—' : offlineCount}</p>
        </article>
      </section>

      <section className="inventory-section" aria-labelledby="inventory-title">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Fleet overview</p>
            <h2 id="inventory-title">Device inventory</h2>
          </div>
          {!loading && !error && <span className="record-count">{devices.length} records</span>}
        </div>

        {loading ? (
          <div className="state-panel" role="status">
            <Activity size={20} aria-hidden="true" />
            <span>Loading device inventory…</span>
          </div>
        ) : error ? (
          <div className="state-panel error-panel" role="alert">
            <p>{error}</p>
            <button type="button" className="retry-button" onClick={retryLoad}>
              <RefreshCw size={16} aria-hidden="true" />
              Try again
            </button>
          </div>
        ) : devices.length === 0 ? (
          <div className="state-panel empty-panel" role="status">
            <Server size={21} aria-hidden="true" />
            <span>No devices registered.</span>
          </div>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th scope="col">Device ID</th>
                  <th scope="col">Name</th>
                  <th scope="col">Type</th>
                  <th scope="col">IP address</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((device) => (
                  <tr key={device.device_id}>
                    <td className="device-id">{device.device_id}</td>
                    <td className="device-name">{device.name}</td>
                    <td>
                      <span className="type-label">
                        {device.device_type === 'router' ? <Router size={15} aria-hidden="true" /> : <Server size={15} aria-hidden="true" />}
                        {device.device_type}
                      </span>
                    </td>
                    <td className="ip-address">{device.ip_address}</td>
                    <td>
                      <span className={`status-label ${device.status}`}>
                        <span className="status-dot" aria-hidden="true" />
                        {device.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  )
}

export default App
