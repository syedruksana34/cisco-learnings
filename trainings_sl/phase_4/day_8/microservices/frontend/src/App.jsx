import { useEffect, useState } from 'react'

async function request(path, options) {
  let response
  try {
    response = await fetch(`/api${path}`, options)
  } catch {
    throw new Error('Unable to reach the gateway. Check that the services are running.')
  }
  if (!response.ok) {
    let detail
    try {
      detail = (await response.json()).detail
    } catch {
      // Some proxy errors do not return JSON.
    }
    throw new Error(typeof detail === 'string' ? detail : `Request failed (${response.status}).`)
  }
  return response.json()
}

function initials(name) {
  return name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase()
}

export default function App() {
  const [employees, setEmployees] = useState([])
  const [loading, setLoading] = useState(true)
  const [listError, setListError] = useState('')
  const [name, setName] = useState('')
  const [department, setDepartment] = useState('')
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState('')
  const [employeeId, setEmployeeId] = useState('')
  const [lookup, setLookup] = useState(null)
  const [lookupError, setLookupError] = useState('')
  const [searching, setSearching] = useState(false)

  async function loadEmployees() {
    setLoading(true)
    setListError('')
    try {
      const data = await request('/client/employees')
      setEmployees(data)
    } catch (error) {
      setListError(error.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadEmployees()
  }, [])

  async function addEmployee(event) {
    event.preventDefault()
    setFormError('')
    setSuccess('')
    const trimmedName = name.trim()
    const trimmedDepartment = department.trim()
    if (!trimmedName || !trimmedDepartment) {
      setFormError('Enter both a name and a department.')
      return
    }
    setSaving(true)
    try {
      const employee = await request('/database/employees', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: trimmedName, department: trimmedDepartment }),
      })
      setName('')
      setDepartment('')
      setSuccess(`${employee.name} was added successfully.`)
      await loadEmployees()
    } catch (error) {
      setFormError(error.message)
    } finally {
      setSaving(false)
    }
  }

  async function findEmployee(event) {
    event.preventDefault()
    setLookup(null)
    setLookupError('')
    if (!/^[1-9]\d*$/.test(employeeId)) {
      setLookupError('Enter a valid employee ID.')
      return
    }
    setSearching(true)
    try {
      setLookup(await request(`/client/employees/${employeeId}`))
    } catch (error) {
      setLookupError(error.message)
    } finally {
      setSearching(false)
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand"><span className="brand-mark">E</span><span>employee<span className="brand-light">hub</span></span></div>
        <span className="topbar-label"><span className="status-dot" /> MICROSERVICES DEMO</span>
      </header>

      <main className="container">
        <div className="intro">
          <div>
            <p className="eyebrow">YOUR WORKSPACE <span>/</span> PEOPLE</p>
            <h1>Employee directory</h1>
            <p className="subtitle">Manage your team, all in one place.</p>
          </div>
          <div className="architecture"><span className="architecture-icon">↗</span><span>POWERED BY<br /><strong>MICROSERVICES</strong></span></div>
        </div>

        <section className="overview" aria-label="Directory overview">
          <div className="overview-icon">✳</div>
          <div><p className="overview-label">YOUR ORGANIZATION</p><h2>People at a glance</h2><p>One directory, connected services.</p></div>
          <div className="overview-count"><strong>{loading ? '—' : listError ? '—' : employees.length}</strong><span>total employees</span></div>
        </section>

        <div className="layout">
          <section className="card directory-card">
            <div className="card-heading directory-heading">
              <div><p className="eyebrow">TEAM DIRECTORY</p><h2>All employees <span className="count-badge">{listError ? '—' : employees.length}</span></h2><p>People across your organization.</p></div>
              <button className="button button-secondary" onClick={loadEmployees} disabled={loading || saving} type="button"><span aria-hidden="true">↻</span> Refresh</button>
            </div>
            {listError && <p className="notice error" role="alert">{listError}</p>}
            {loading ? <p className="empty-state">Loading employees...</p> : !listError && employees.length === 0 ? (
              <div className="empty-state"><div className="empty-icon">◎</div><strong>No employees yet</strong><p>Add your first team member using the form.</p></div>
            ) : !listError && (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>EMPLOYEE</th><th>DEPARTMENT</th><th>EMPLOYEE ID</th></tr></thead>
                  <tbody>{employees.map((employee) => (
                    <tr key={employee.id}>
                      <td><div className="employee-name"><span className="avatar">{initials(employee.name)}</span><strong>{employee.name}</strong></div></td>
                      <td><span className="department-pill">{employee.department}</span></td>
                      <td className="employee-id">#{employee.id}</td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            )}
            <div className="card-footer"><span><span className="small-dot" /> FETCHED VIA CLIENT SERVICE</span><span>HTTPX + FASTAPI</span></div>
          </section>

          <aside className="side-column">
            <section className="card form-card">
              <div className="card-heading"><p className="eyebrow">GROW YOUR TEAM</p><h2>Add employee</h2><p>Create a new employee record.</p></div>
              <form onSubmit={addEmployee}>
                <label htmlFor="name">Full name</label>
                <input id="name" value={name} onChange={(event) => setName(event.target.value)} placeholder="e.g. Alex Morgan" maxLength={100} required />
                <label htmlFor="department">Department</label>
                <input id="department" value={department} onChange={(event) => setDepartment(event.target.value)} placeholder="e.g. Engineering" maxLength={100} required />
                {formError && <p className="notice error" role="alert">{formError}</p>}
                {success && <p className="notice success" role="status">{success}</p>}
                <button className="button button-primary full-width" type="submit" disabled={saving || loading}>{saving ? 'Adding...' : '+  Add employee'}</button>
              </form>
              <div className="form-note"><span>↳</span> SENT TO DATABASE SERVICE</div>
            </section>

            <section className="card lookup-card">
              <div className="card-heading"><p className="eyebrow">QUICK LOOKUP</p><h2>Find an employee</h2><p>Search for a team member by ID.</p></div>
              <form onSubmit={findEmployee}>
                <label htmlFor="employee-id">Employee ID</label>
                <div className="search-row"><input id="employee-id" type="text" inputMode="numeric" value={employeeId} onChange={(event) => setEmployeeId(event.target.value)} placeholder="Enter ID" required /><button className="button button-dark" type="submit" disabled={searching}>{searching ? 'Finding...' : 'Find'}</button></div>
              </form>
              {lookupError && <p className="notice error" role="alert">{lookupError}</p>}
              {lookup && <div className="lookup-result" role="status"><span className="avatar">{initials(lookup.name)}</span><div><strong>{lookup.name}</strong><p>{lookup.department} · #{lookup.id}</p></div></div>}
            </section>
          </aside>
        </div>
        <footer><span>EMPLOYEE HUB <span className="footer-divider">/</span> BUILT FOR CONNECTED TEAMS</span><span>FASTAPI <span className="footer-divider">·</span> HTTPX <span className="footer-divider">·</span> REACT</span></footer>
      </main>
    </div>
  )
}
