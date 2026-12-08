import { useEffect, useState, type FormEvent } from 'react'
import {
  Activity,
  CircleCheck,
  CircleX,
  Network,
  Plus,
  RefreshCw,
  Router,
  Search,
  Server,
  X,
} from 'lucide-react'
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

function apiErrorMessage(payload: unknown): string {
  if (typeof payload !== 'object' || payload === null || !('detail' in payload)) {
    return 'Unable to register this device.'
  }

  const detail = payload.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === 'object' && item !== null && 'msg' in item && typeof item.msg === 'string') {
          return item.msg
        }
        return null
      })
      .filter((message): message is string => message !== null)
    if (messages.length > 0) return messages.join(' ')
  }
  return 'Unable to register this device.'
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [visibleDevices, setVisibleDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)
  const [searchText, setSearchText] = useState('')
  const [statusFilter, setStatusFilter] = useState<'all' | DeviceStatus>('all')
  const [typeFilter, setTypeFilter] = useState<'all' | DeviceType>('all')
  const [isAddOpen, setIsAddOpen] = useState(false)
  const [formDeviceId, setFormDeviceId] = useState('')
  const [formName, setFormName] = useState('')
  const [formType, setFormType] = useState<DeviceType>('router')
  const [formIpAddress, setFormIpAddress] = useState('')
  const [formStatus, setFormStatus] = useState<DeviceStatus>('online')
  const [formError, setFormError] = useState<string | null>(null)
  const [formSuccess, setFormSuccess] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      try {
        const searchParams = new URLSearchParams()
        if (searchText.trim()) searchParams.set('search', searchText.trim())
        if (statusFilter !== 'all') searchParams.set('status', statusFilter)
        if (typeFilter !== 'all') searchParams.set('device_type', typeFilter)
        const query = searchParams.toString()
        const filteredUrl = query ? `/api/devices?${query}` : '/api/devices'

        const [allResponse, filteredResponse] = await Promise.all([
          fetch('/api/devices', {
            headers: { Accept: 'application/json' },
            signal: controller.signal,
          }),
          fetch(filteredUrl, {
            headers: { Accept: 'application/json' },
            signal: controller.signal,
          }),
        ])
        if (!allResponse.ok || !filteredResponse.ok) {
          throw new Error('The device service returned an error.')
        }

        const [allPayload, filteredPayload]: [unknown, unknown] = await Promise.all([
          allResponse.json(),
          filteredResponse.json(),
        ])
        if (
          !Array.isArray(allPayload) ||
          !allPayload.every(isDevice) ||
          !Array.isArray(filteredPayload) ||
          !filteredPayload.every(isDevice)
        ) {
          throw new Error('The device service returned an unexpected response.')
        }

        setDevices(allPayload)
        setVisibleDevices(filteredPayload)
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
  }, [reloadKey, searchText, statusFilter, typeFilter])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.length - onlineCount
  const hasFilters = searchText.length > 0 || statusFilter !== 'all' || typeFilter !== 'all'

  function retryLoad() {
    setError(null)
    setLoading(true)
    setReloadKey((key) => key + 1)
  }

  function clearFilters() {
    setLoading(true)
    setSearchText('')
    setStatusFilter('all')
    setTypeFilter('all')
  }

  function resetForm() {
    setFormDeviceId('')
    setFormName('')
    setFormType('router')
    setFormIpAddress('')
    setFormStatus('online')
    setFormError(null)
  }

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setFormError(null)
    setFormSuccess(null)

    try {
      const response = await fetch('/api/devices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({
          device_id: formDeviceId.trim(),
          name: formName.trim(),
          device_type: formType,
          ip_address: formIpAddress.trim(),
          status: formStatus,
        }),
      })
      if (!response.ok) {
        let payload: unknown = null
        try {
          payload = await response.json()
        } catch {
          payload = null
        }
        throw new Error(apiErrorMessage(payload))
      }

      const created: unknown = await response.json()
      const createdName = isDevice(created) ? created.name : formName.trim()
      setFormSuccess(`${createdName} added to inventory.`)
      setIsAddOpen(false)
      resetForm()
      setLoading(true)
      setReloadKey((key) => key + 1)
    } catch (submitError) {
      setFormError(
        submitError instanceof Error
          ? submitError.message
          : 'Unable to register this device. Check the API connection and try again.',
      )
    } finally {
      setSubmitting(false)
    }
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
        <div className="header-actions">
          <div className={`connection-state ${error ? 'connection-error' : ''}`} role="status">
            <span className="connection-dot" aria-hidden="true" />
            {loading ? 'Syncing' : error ? 'API unavailable' : 'Live inventory'}
          </div>
          <button type="button" className="add-button" onClick={() => { resetForm(); setIsAddOpen(true) }}>
            <Plus size={17} aria-hidden="true" />
            Add Device
          </button>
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

        {formSuccess && <p className="success-message" role="status">{formSuccess}</p>}

        <div className="filter-toolbar" aria-label="Device search and filters">
          <label className="search-control">
            <span className="sr-only">Search devices by name or IP address</span>
            <Search size={17} aria-hidden="true" />
            <input
              type="search"
              value={searchText}
              onChange={(event) => {
                setLoading(true)
                setSearchText(event.target.value)
              }}
              placeholder="Search name or IP address"
            />
          </label>
          <label className="filter-control">
            <span>Status</span>
            <select value={statusFilter} onChange={(event) => {
              setLoading(true)
              setStatusFilter(event.target.value as 'all' | DeviceStatus)
            }}>
              <option value="all">All statuses</option>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
            </select>
          </label>
          <label className="filter-control">
            <span>Device type</span>
            <select value={typeFilter} onChange={(event) => {
              setLoading(true)
              setTypeFilter(event.target.value as 'all' | DeviceType)
            }}>
              <option value="all">All types</option>
              <option value="router">Router</option>
              <option value="switch">Switch</option>
              <option value="server">Server</option>
            </select>
          </label>
          {hasFilters && (
            <button type="button" className="clear-filters" onClick={clearFilters}>
              Clear Filters
            </button>
          )}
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
        ) : visibleDevices.length === 0 ? (
          <div className="state-panel empty-panel" role="status">
            <Server size={21} aria-hidden="true" />
            <span>{hasFilters ? 'No devices match these filters.' : 'No devices registered.'}</span>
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
                {visibleDevices.map((device) => (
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

      {isAddOpen && (
        <div className="dialog-backdrop">
          <section className="device-dialog" role="dialog" aria-modal="true" aria-labelledby="add-device-title">
            <div className="dialog-heading">
              <div>
                <p className="eyebrow">Device registration</p>
                <h2 id="add-device-title">Add Device</h2>
              </div>
              <button
                type="button"
                className="icon-button"
                aria-label="Close add device form"
                onClick={() => { setIsAddOpen(false); setFormError(null) }}
              >
                <X size={19} aria-hidden="true" />
              </button>
            </div>

            <form className="device-form" onSubmit={submitDevice}>
              <label>
                <span>Device ID</span>
                <input autoFocus required value={formDeviceId} onChange={(event) => setFormDeviceId(event.target.value)} />
              </label>
              <label>
                <span>Name</span>
                <input required value={formName} onChange={(event) => setFormName(event.target.value)} />
              </label>
              <div className="form-row">
                <label>
                  <span>Device type</span>
                  <select value={formType} onChange={(event) => setFormType(event.target.value as DeviceType)}>
                    <option value="router">Router</option>
                    <option value="switch">Switch</option>
                    <option value="server">Server</option>
                  </select>
                </label>
                <label>
                  <span>Status</span>
                  <select value={formStatus} onChange={(event) => setFormStatus(event.target.value as DeviceStatus)}>
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                  </select>
                </label>
              </div>
              <label>
                <span>IP address</span>
                <input required inputMode="decimal" value={formIpAddress} onChange={(event) => setFormIpAddress(event.target.value)} />
              </label>

              {formError && <p className="form-error" role="alert">{formError}</p>}

              <div className="form-actions">
                <button type="button" className="cancel-button" onClick={() => { setIsAddOpen(false); setFormError(null) }}>
                  Cancel
                </button>
                <button type="submit" className="add-button" disabled={submitting}>
                  {submitting ? 'Adding…' : 'Add Device'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </main>
  )
}

export default App
