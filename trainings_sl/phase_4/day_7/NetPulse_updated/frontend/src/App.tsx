import { useEffect, useState, type FormEvent } from 'react'
import './App.css'

type DeviceStatus = 'online' | 'offline'
type DeviceType = 'router' | 'switch' | 'server'
type StatusFilter = 'all' | DeviceStatus
type TypeFilter = 'all' | DeviceType

type Device = {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

type DeviceTypeAnalytics = {
  device_type: DeviceType
  total_count: number
  online_count: number
  offline_count: number
}

type DeviceAlertCount = {
  device_id: string
  device_name: string
  alert_count: number
}

type LatestAlert = {
  id: number
  device_id: string
  device_name: string | null
  message: string
  timestamp: string
}

type DeviceAnalytics = {
  total_devices: number
  online_devices: number
  offline_devices: number
  device_type_counts: DeviceTypeAnalytics[]
  total_alerts: number
  alert_counts_per_device: DeviceAlertCount[]
  repeated_alert_devices: DeviceAlertCount[]
  latest_alerts: LatestAlert[]
}

type DeviceForm = {
  device_id: string
  name: string
  device_type: DeviceType | ''
  ip_address: string
}

const EMPTY_FORM: DeviceForm = {
  device_id: '',
  name: '',
  device_type: '',
  ip_address: '',
}

function isDevice(value: unknown): value is Device {
  if (typeof value !== 'object' || value === null) return false
  const device = value as Record<string, unknown>
  return (
    typeof device.device_id === 'string' &&
    typeof device.name === 'string' &&
    (device.device_type === 'router' ||
      device.device_type === 'switch' ||
      device.device_type === 'server') &&
    typeof device.ip_address === 'string' &&
    (device.status === 'online' || device.status === 'offline')
  )
}

function isNonNegativeInteger(value: unknown): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value >= 0
}

function isDeviceTypeAnalytics(value: unknown): value is DeviceTypeAnalytics {
  if (typeof value !== 'object' || value === null) return false
  const counts = value as Record<string, unknown>
  return (
    (counts.device_type === 'router' ||
      counts.device_type === 'switch' ||
      counts.device_type === 'server') &&
    isNonNegativeInteger(counts.total_count) &&
    isNonNegativeInteger(counts.online_count) &&
    isNonNegativeInteger(counts.offline_count)
  )
}

function isDeviceAlertCount(value: unknown): value is DeviceAlertCount {
  if (typeof value !== 'object' || value === null) return false
  const count = value as Record<string, unknown>
  return (
    typeof count.device_id === 'string' &&
    typeof count.device_name === 'string' &&
    isNonNegativeInteger(count.alert_count)
  )
}

function isLatestAlert(value: unknown): value is LatestAlert {
  if (typeof value !== 'object' || value === null) return false
  const alert = value as Record<string, unknown>
  return (
    isNonNegativeInteger(alert.id) &&
    typeof alert.device_id === 'string' &&
    (typeof alert.device_name === 'string' || alert.device_name === null) &&
    typeof alert.message === 'string' &&
    typeof alert.timestamp === 'string'
  )
}

function isDeviceAnalytics(value: unknown): value is DeviceAnalytics {
  if (typeof value !== 'object' || value === null) return false
  const analytics = value as Record<string, unknown>
  return (
    isNonNegativeInteger(analytics.total_devices) &&
    isNonNegativeInteger(analytics.online_devices) &&
    isNonNegativeInteger(analytics.offline_devices) &&
    Array.isArray(analytics.device_type_counts) &&
    analytics.device_type_counts.every(isDeviceTypeAnalytics) &&
    isNonNegativeInteger(analytics.total_alerts) &&
    Array.isArray(analytics.alert_counts_per_device) &&
    analytics.alert_counts_per_device.every(isDeviceAlertCount) &&
    Array.isArray(analytics.repeated_alert_devices) &&
    analytics.repeated_alert_devices.every(isDeviceAlertCount) &&
    Array.isArray(analytics.latest_alerts) &&
    analytics.latest_alerts.every(isLatestAlert)
  )
}

async function readDeviceList(response: Response): Promise<Device[]> {
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`)
  }
  const data: unknown = await response.json()
  if (!Array.isArray(data) || !data.every(isDevice)) {
    throw new Error('The API returned an invalid device list')
  }
  return data
}

async function readDeviceAnalytics(response: Response): Promise<DeviceAnalytics> {
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`)
  }
  const data: unknown = await response.json()
  if (!isDeviceAnalytics(data)) {
    throw new Error('The API returned an invalid analytics response')
  }
  return data
}

async function readApiError(response: Response): Promise<string> {
  const data: unknown = await response.json()
  if (typeof data === 'object' && data !== null && 'detail' in data) {
    const detail = data.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          if (typeof item !== 'object' || item === null) return String(item)
          const error = item as { loc?: unknown; msg?: unknown }
          const field = Array.isArray(error.loc) ? error.loc.at(-1) : 'Device'
          return `${String(field)}: ${String(error.msg ?? 'Invalid value')}`
        })
        .join('; ')
    }
  }
  return `Request failed with status ${response.status}`
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [inventoryLoading, setInventoryLoading] = useState(true)
  const [inventoryError, setInventoryError] = useState<string | null>(null)
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all')
  const [typeFilter, setTypeFilter] = useState<TypeFilter>('all')
  const [refreshVersion, setRefreshVersion] = useState(0)
  const [addFormOpen, setAddFormOpen] = useState(false)
  const [form, setForm] = useState<DeviceForm>(EMPTY_FORM)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    async function loadAnalytics() {
      setAnalyticsLoading(true)
      setAnalyticsError(null)
      try {
        const response = await fetch('/analytics/devices', { signal: controller.signal })
        setAnalytics(await readDeviceAnalytics(response))
      } catch (requestError) {
        if (controller.signal.aborted) return
        setAnalyticsError(
          requestError instanceof Error
            ? requestError.message
            : 'Could not load device analytics',
        )
      } finally {
        if (!controller.signal.aborted) setAnalyticsLoading(false)
      }
    }

    void loadAnalytics()
    return () => controller.abort()
  }, [refreshVersion])

  useEffect(() => {
    const controller = new AbortController()
    const parameters = new URLSearchParams()
    const trimmedSearch = search.trim()
    if (trimmedSearch) parameters.set('search', trimmedSearch)
    if (statusFilter !== 'all') parameters.set('status', statusFilter)
    if (typeFilter !== 'all') parameters.set('device_type', typeFilter)
    const query = parameters.toString()

    async function loadInventory() {
      setInventoryLoading(true)
      setInventoryError(null)
      try {
        const response = await fetch(`/devices${query ? `?${query}` : ''}`, {
          signal: controller.signal,
        })
        setDevices(await readDeviceList(response))
      } catch (requestError) {
        if (controller.signal.aborted) return
        setInventoryError(
          requestError instanceof Error ? requestError.message : 'Could not load devices',
        )
      } finally {
        if (!controller.signal.aborted) setInventoryLoading(false)
      }
    }

    void loadInventory()
    return () => controller.abort()
  }, [search, statusFilter, typeFilter, refreshVersion])

  const hasFilters = Boolean(search.trim()) || statusFilter !== 'all' || typeFilter !== 'all'
  const connectionError = analyticsError || inventoryError
  const analyticsUnavailable = analyticsLoading || analyticsError !== null || analytics === null

  function updateForm(field: keyof DeviceForm, value: string) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  function clearFilters() {
    setSearch('')
    setStatusFilter('all')
    setTypeFilter('all')
  }

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    setSuccessMessage(null)

    const payload = {
      device_id: form.device_id.trim(),
      name: form.name.trim(),
      device_type: form.device_type,
      ip_address: form.ip_address.trim(),
    }
    if (!payload.device_id || !payload.name || !payload.device_type || !payload.ip_address) {
      setFormError('Complete all fields before submitting.')
      return
    }

    setSubmitting(true)
    try {
      const response = await fetch('/devices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (!response.ok) throw new Error(await readApiError(response))

      const created: unknown = await response.json()
      if (!isDevice(created)) throw new Error('The API returned an invalid device record')

      setForm(EMPTY_FORM)
      setAddFormOpen(false)
      setSuccessMessage(`${created.name} was added successfully.`)
      setRefreshVersion((version) => version + 1)
    } catch (requestError) {
      setFormError(
        requestError instanceof Error ? requestError.message : 'Could not register the device',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="NetPulse home">
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 32 32" fill="none">
              <path d="M4 17h6l3-9 6 17 3-8h6" />
            </svg>
          </span>
          <span className="brand-name">NetPulse</span>
        </a>
        <div className="topbar-meta">
          <span className={`connection-indicator${connectionError ? ' is-error' : ''}`} aria-hidden="true" />
          <span>
            {connectionError
              ? 'Connection issue'
              : inventoryLoading || analyticsLoading
                ? 'Connecting'
                : 'Live inventory'}
          </span>
        </div>
      </header>

      <main className="dashboard">
        <section className="page-heading" aria-labelledby="page-title">
          <div>
            <p className="eyebrow">NETWORK OPERATIONS</p>
            <h1 id="page-title">Device overview</h1>
            <p className="page-description">
              Monitor your network inventory and current device status.
            </p>
          </div>
          <div className="heading-actions">
            <button
              className="primary-button"
              type="button"
              aria-expanded={addFormOpen}
              aria-controls="add-device-form"
              onClick={() => {
                setAddFormOpen((open) => !open)
                setFormError(null)
                setSuccessMessage(null)
              }}
            >
              <span aria-hidden="true">＋</span> Add Device
            </button>
          </div>
        </section>

        {successMessage && (
          <p className="notice success-notice" role="status">{successMessage}</p>
        )}

        {addFormOpen && (
          <section className="add-device-panel" id="add-device-form" aria-labelledby="add-device-title">
            <div className="panel-heading">
              <div>
                <h2 id="add-device-title">Register a device</h2>
                <p>New devices are registered with an online status.</p>
              </div>
              <button
                type="button"
                className="icon-button"
                aria-label="Close device registration form"
                onClick={() => {
                  setAddFormOpen(false)
                  setFormError(null)
                }}
              >
                ×
              </button>
            </div>
            <form className="device-form" onSubmit={submitDevice}>
              <label>
                Device ID
                <input
                  name="device_id"
                  value={form.device_id}
                  onChange={(event) => updateForm('device_id', event.target.value)}
                  placeholder="RTR-106"
                  required
                />
              </label>
              <label>
                Device name
                <input
                  name="name"
                  value={form.name}
                  onChange={(event) => updateForm('name', event.target.value)}
                  placeholder="Chennai-Edge-Router"
                  required
                />
              </label>
              <label>
                Device type
                <select
                  name="device_type"
                  value={form.device_type}
                  onChange={(event) => updateForm('device_type', event.target.value)}
                  required
                >
                  <option value="" disabled>Select type</option>
                  <option value="router">Router</option>
                  <option value="switch">Switch</option>
                  <option value="server">Server</option>
                </select>
              </label>
              <label>
                IP address
                <input
                  name="ip_address"
                  value={form.ip_address}
                  onChange={(event) => updateForm('ip_address', event.target.value)}
                  placeholder="192.168.80.10"
                  inputMode="decimal"
                  required
                />
              </label>
              {formError && <p className="form-error" role="alert">{formError}</p>}
              <div className="form-actions">
                <button
                  className="primary-button"
                  type="submit"
                  disabled={submitting}
                >
                  {submitting ? 'Registering…' : 'Register device'}
                </button>
                <button
                  className="secondary-button"
                  type="button"
                  disabled={submitting}
                  onClick={() => {
                    setForm(EMPTY_FORM)
                    setFormError(null)
                    setAddFormOpen(false)
                  }}
                >
                  Cancel
                </button>
              </div>
            </form>
          </section>
        )}

        <section className="summary-grid" aria-label="Device summary" aria-busy={analyticsLoading}>
          <article className="summary-card total-card">
            <div className="summary-label">
              <span className="summary-icon total-icon" aria-hidden="true">▦</span>
              <h2>Total devices</h2>
            </div>
            <p className="summary-value">{analyticsUnavailable ? '—' : analytics.total_devices}</p>
            <p className="summary-caption">Devices in your inventory</p>
          </article>
          <article className="summary-card">
            <div className="summary-label">
              <span className="status-dot online-dot" aria-hidden="true" />
              <h2>Online</h2>
            </div>
            <p className="summary-value">{analyticsUnavailable ? '—' : analytics.online_devices}</p>
            <p className="summary-caption">Currently operational</p>
          </article>
          <article className="summary-card">
            <div className="summary-label">
              <span className="status-dot offline-dot" aria-hidden="true" />
              <h2>Offline</h2>
            </div>
            <p className="summary-value">{analyticsUnavailable ? '—' : analytics.offline_devices}</p>
            <p className="summary-caption">Needs attention</p>
          </article>
        </section>

        <section className="analytics-section" aria-labelledby="analytics-title">
          <div className="analytics-heading">
            <div>
              <p className="eyebrow">NETWORK HEALTH</p>
              <h2 id="analytics-title">Device and alert analytics</h2>
              <p>Live summaries from the current device and alert records.</p>
            </div>
          </div>

          {analyticsLoading && (
            <p className="state-message" role="status">Loading device and alert analytics…</p>
          )}
          {analyticsError && (
            <div className="state-message error-message" role="alert">
              <strong>Could not load analytics.</strong>
              <span>{analyticsError}. Check that the NetPulse API is running, then refresh.</span>
            </div>
          )}
          {!analyticsLoading && !analyticsError && analytics && (
            <div className="analytics-grid">
              <article className="analytics-panel device-analytics">
                <div className="analytics-panel-heading">
                  <h3>Device distribution</h3>
                  <span className="analytics-caption">Online and offline by type</span>
                </div>
                {analytics.total_devices === 0 ? (
                  <p className="analytics-empty">No devices are available to analyze.</p>
                ) : (
                  <>
                    <div className="chart-legend" aria-label="Chart legend">
                      <span><i className="legend-swatch online-swatch" aria-hidden="true" />Online</span>
                      <span><i className="legend-swatch offline-swatch" aria-hidden="true" />Offline</span>
                    </div>
                    <div className="distribution-list">
                      {analytics.device_type_counts.map((item) => {
                        const onlineWidth = item.total_count
                          ? (item.online_count / item.total_count) * 100
                          : 0
                        const offlineWidth = item.total_count
                          ? (item.offline_count / item.total_count) * 100
                          : 0
                        return (
                          <div className="distribution-row" key={item.device_type}>
                            <div className="distribution-label">
                              <span>{item.device_type}</span>
                              <span>
                                {item.online_count} online · {item.offline_count} offline
                              </span>
                            </div>
                            <div
                              className="stacked-bar"
                              role="img"
                              aria-label={`${item.device_type}: ${item.online_count} online and ${item.offline_count} offline`}
                            >
                              <span
                                className="stacked-bar-online"
                                style={{ width: `${onlineWidth}%` }}
                              />
                              <span
                                className="stacked-bar-offline"
                                style={{ width: `${offlineWidth}%` }}
                              />
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </>
                )}
              </article>

              <article className="analytics-panel alert-analytics">
                <div className="analytics-panel-heading">
                  <h3>Alert analytics</h3>
                  <span className="analytics-caption">Recorded alert events</span>
                </div>
                <div className="alert-metrics">
                  <div className="alert-metric">
                    <span>Total alerts</span>
                    <strong>{analytics.total_alerts}</strong>
                  </div>
                  <div className="alert-metric">
                    <span>Repeated-alert devices</span>
                    <strong>{analytics.repeated_alert_devices.length}</strong>
                  </div>
                </div>
                <div className="alert-detail-grid">
                  <section className="alert-detail" aria-labelledby="repeat-alerts-title">
                    <h4 id="repeat-alerts-title">Repeated alerts</h4>
                    {analytics.repeated_alert_devices.length === 0 ? (
                      <p className="analytics-empty">No devices have repeated alerts.</p>
                    ) : (
                      <div className="table-scroll">
                        <table>
                          <caption className="visually-hidden">Devices with multiple alerts</caption>
                          <thead>
                            <tr>
                              <th scope="col">Device</th>
                              <th scope="col">Alerts</th>
                            </tr>
                          </thead>
                          <tbody>
                            {analytics.repeated_alert_devices.map((item) => (
                              <tr key={item.device_id}>
                                <td>
                                  <span className="repeat-device-name">{item.device_name}</span>
                                  <span className="repeat-device-id">{item.device_id}</span>
                                </td>
                                <td><span className="alert-count">{item.alert_count}</span></td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </section>
                  <section className="alert-detail" aria-labelledby="latest-alerts-title">
                    <h4 id="latest-alerts-title">Latest alerts</h4>
                    {analytics.latest_alerts.length === 0 ? (
                      <p className="analytics-empty">No alerts have been recorded.</p>
                    ) : (
                      <ul className="latest-alert-list">
                        {analytics.latest_alerts.map((alert) => (
                          <li className="latest-alert-card" key={alert.id}>
                            <div className="latest-alert-meta">
                              <strong>{alert.device_name ?? alert.device_id}</strong>
                              <time dateTime={alert.timestamp}>
                                {new Date(alert.timestamp).toLocaleString()}
                              </time>
                            </div>
                            <p>{alert.message}</p>
                          </li>
                        ))}
                      </ul>
                    )}
                  </section>
                </div>
              </article>
            </div>
          )}
        </section>

        <section className="inventory-section" aria-labelledby="inventory-title">
          <div className="section-heading">
            <div>
              <h2 id="inventory-title">Device inventory</h2>
              <p>Search and filter registered network devices</p>
            </div>
            {!inventoryLoading && !inventoryError && (
              <span className="device-count">{devices.length} devices</span>
            )}
          </div>

          <div className="inventory-controls">
            <label className="search-control">
              <span>Search devices</span>
              <input
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Name, ID or IP address"
              />
            </label>
            <label>
              <span>Status</span>
              <select
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value as StatusFilter)}
              >
                <option value="all">All statuses</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label>
              <span>Device type</span>
              <select
                value={typeFilter}
                onChange={(event) => setTypeFilter(event.target.value as TypeFilter)}
              >
                <option value="all">All types</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            {hasFilters && (
              <button className="clear-filters" type="button" onClick={clearFilters}>
                Clear filters
              </button>
            )}
          </div>

          {inventoryLoading && (
            <p className="state-message" role="status">Loading device inventory…</p>
          )}
          {inventoryError && (
            <div className="state-message error-message" role="alert">
              <strong>Could not load device inventory.</strong>
              <span>{inventoryError}. Check that the NetPulse API is running, then refresh.</span>
            </div>
          )}
          {!inventoryLoading && !inventoryError && devices.length === 0 && (
            <p className="state-message" role="status">
              {hasFilters ? 'No devices match these filters. Try clearing filters.' : 'No devices have been registered yet.'}
            </p>
          )}
          {!inventoryLoading && !inventoryError && devices.length > 0 && (
            <div className="table-scroll">
              <table>
                <caption className="visually-hidden">Network device inventory</caption>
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
                      <td><span className="device-id">{device.device_id}</span></td>
                      <td className="device-name">{device.name}</td>
                      <td><span className="type-label">{device.device_type}</span></td>
                      <td><span className="ip-address">{device.ip_address}</span></td>
                      <td>
                        <span className={`status-badge ${device.status}`}>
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

        <footer className="page-footer">
          <span>NetPulse Network Monitoring</span>
          <span>Inventory is synced from your local API</span>
        </footer>
      </main>
    </div>
  )
}

export default App
