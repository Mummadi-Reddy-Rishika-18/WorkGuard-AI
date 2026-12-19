
import {
  useCallback,
  useEffect,
  useState,
  type FormEvent,
} from 'react'

const API = import.meta.env.VITE_API_URL || '/api'

type Member = {
  id: number
  name: string
  email: string
  role: string
  active: boolean
  created_at: string
  module_permissions: string[]
}

type TeamRole = 'Owner' | 'Manager' | 'Employee'
type AuditEntry = { id:number; action:string; entity_type:string; entity_id:string; actor:string; created_at:string; details:Record<string, unknown> }

type AssignmentData = {
  managers: { id: number; name: string; email: string }[]
  employees: { id: number; employee_id: string; name: string; manager_id: number | null }[]
}

type TeamResponse = {
  current_role: TeamRole
  members: Member[]
}

export default function TeamManagement() {
  const [members, setMembers] = useState<Member[]>([])
  const [currentRole, setCurrentRole] = useState<TeamRole | ''>('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [temporaryPassword, setTemporaryPassword] = useState('')
  const [copyMessage, setCopyMessage] = useState('')
  const [assignmentData, setAssignmentData] = useState<AssignmentData>({ managers: [], employees: [] })
  const [assignmentError, setAssignmentError] = useState('')
  const [auditLogs, setAuditLogs] = useState<AuditEntry[]>([])
  const [auditError, setAuditError] = useState('')
  const [auditFilters, setAuditFilters] = useState({ action: '', entity_type: '', from: '', to: '' })

  const [form, setForm] = useState({
    name: '',
    email: '',
    role: 'Employee',
    employee_id: '',
  })

  const request = useCallback(
    async (method: string, body?: unknown) => {
      const token = sessionStorage.getItem('workguard_token') || ''

      const route = body && typeof body === 'object' && '__path' in body ? `${API}/auth/team/${(body as any).__path}/status/` : `${API}/auth/team/`
      const payload = body && typeof body === 'object' && '__path' in body ? { active: (body as any).active } : body
      const response = await fetch(route, {
        method,
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Token ${token}`,
        },
        body: payload ? JSON.stringify(payload) : undefined,
      })

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(
          data.detail ||
          data.error ||
          `Request failed (${response.status})`
        )
      }

      return data
    },
    []
  )

  const load = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const data: TeamResponse = await request('GET')

      setMembers(data.members || [])
      setCurrentRole(data.current_role || '')
    } catch (e) {
      setMembers([])
      setCurrentRole('')

      setError(
        e instanceof Error
          ? e.message
          : 'Unable to load team accounts.'
      )
    } finally {
      setLoading(false)
    }
  }, [request])

  useEffect(() => {
    void load()
  }, [load])


  const loadAssignments = useCallback(async () => {
    const token = sessionStorage.getItem('workguard_token') || ''
    const response = await fetch(`${API}/auth/team/assignments/`, {
      headers: { Authorization: `Token ${token}` },
    })
    const data = await response.json().catch(() => ({}))
    if (!response.ok) throw new Error(data.detail || 'Unable to load assignments.')
    setAssignmentData(data)
  }, [])

  useEffect(() => {
    if (currentRole === 'Owner') {
      void loadAssignments().catch(error => setAssignmentError(error instanceof Error ? error.message : 'Unable to load assignments.'))
    }
  }, [currentRole, loadAssignments])

  const loadAuditLogs = useCallback(async (filters = auditFilters) => {
    const token = sessionStorage.getItem('workguard_token') || ''
    const params = new URLSearchParams({ limit: '500' })
    Object.entries(filters).forEach(([key, value]) => { if (value.trim()) params.set(key, value.trim()) })
    const response = await fetch(`${API}/auth/audit-logs/?` + params.toString(), { headers: { Authorization: 'Token ' + token } })
    const data = await response.json().catch(() => ({}))
    if (!response.ok) throw new Error(data.detail || 'Unable to load audit logs.')
    setAuditLogs(data.logs || [])
  }, [auditFilters])

  useEffect(() => {
    if (currentRole === 'Owner') {
      void loadAuditLogs().catch(error => setAuditError(error instanceof Error ? error.message : 'Unable to load audit logs.'))
    }
  }, [currentRole, loadAuditLogs])

  async function assignManager(employeeId: number, managerId: string) {
    const token = sessionStorage.getItem('workguard_token') || ''
    setAssignmentError('')
    try {
      const response = await fetch(`${API}/auth/team/assignments/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Token ${token}` },
        body: JSON.stringify({ employee_id: employeeId, manager_id: managerId || null }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'Unable to assign employee.')
      await loadAssignments()
      setMessage(data.message || 'Assignment updated.')
    } catch (error) {
      setAssignmentError(error instanceof Error ? error.message : 'Unable to assign employee.')
    }
  }
  const isOwner = currentRole === 'Owner'
  const modulePermissionOptions = [
    { key: 'inventory.view', label: 'View inventory and stock' },
    { key: 'inventory.manage_products', label: 'Add products and edit product details' },
    { key: 'inventory.stock_update', label: 'Record stock movements' },
    { key: 'inventory.manage_suppliers', label: 'Manage suppliers' },
    { key: 'sales.view', label: 'View invoices and transactions' },
    { key: 'sales.create_invoice', label: 'Create invoices' },
    { key: 'sales.view_analytics', label: 'View sales analytics' },
    { key: 'sales.override_price', label: 'Override invoice prices' },
    { key: 'sales.refund', label: 'Refund invoices' },
  ]

  async function togglePermission(member: Member, permission: string, checked: boolean) {
    const permissions = new Set(member.module_permissions || [])
    if (checked) permissions.add(permission)
    else permissions.delete(permission)
    setError('')
    try {
      const token = sessionStorage.getItem('workguard_token') || ''
      const response = await fetch(`${API}/auth/team/` + member.id + '/permissions/', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', Authorization: 'Token ' + token },
        body: JSON.stringify({ permissions: Array.from(permissions) }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'Unable to update module permissions.')
      setMembers(previous => previous.map(item => item.id === member.id ? { ...item, module_permissions: data.permissions || [] } : item))
      setMessage('Permissions updated for ' + member.name + '.')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to update module permissions.')
    }
  }
  const isManager = currentRole === 'Manager'
  const canManageTeam = isOwner

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!canManageTeam) {
      setError('You do not have permission to create team accounts.')
      return
    }

    if (!isOwner) {
      setError('Only the Owner can create team accounts.')
      return
    }

    setSaving(true)
    setError('')
    setMessage('')
    setTemporaryPassword('')
    setCopyMessage('')

    try {
      const data = await request('POST', form)

      setMessage(data.message || 'Account created successfully.')
      setTemporaryPassword(data.temporary_password || '')

      setForm({
        name: '',
        email: '',
        role: 'Employee',
        employee_id: '',
      })

      await load()
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : 'Unable to create account.'
      )
    } finally {
      setSaving(false)
    }
  }

  async function setMemberPassword(member: Member) {
    const password = window.prompt('Set a temporary password for ' + member.name + '. They must change it after login.')
    if (password === null) return
    if (!password.trim()) { setError('Password cannot be empty.'); return }
    const confirmation = window.prompt('Re-enter the temporary password to confirm.')
    if (confirmation === null) return
    if (password !== confirmation) { setError('The passwords do not match.'); return }
    setError('')
    setMessage('')
    try {
      const token = sessionStorage.getItem('workguard_token') || ''
      const response = await fetch(`${API}/auth/team/${member.id}/set-password/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Token ${token}` },
        body: JSON.stringify({ password }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'Unable to set account password.')
      setMessage(data.message || 'Password set successfully.')
    } catch (e) { setError(e instanceof Error ? e.message : 'Unable to set account password.') }
  }
  async function copyPassword() {
    try {
      await navigator.clipboard.writeText(temporaryPassword)
      setCopyMessage('Password copied successfully.')
    } catch {
      setCopyMessage(
        'Copy failed. Please select and copy the password manually.'
      )
    }
  }

  return (
    <div className="space-y-6">

      {/* Page heading */}
      <div>
        <h2 className="text-xl font-bold text-gray-900">
          Team Management
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Create and view accounts in your company workspace.
        </p>

        {currentRole && (
          <p className="mt-2 text-sm text-blue-700">
            Logged in as: <strong>{currentRole}</strong>
          </p>
        )}
      </div>

      {/* Error message */}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Success message */}
      {message && (
        <div className="rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800">
          {message}
        </div>
      )}

      {/* Temporary password */}
      {temporaryPassword && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 p-4">
          <p className="text-sm font-semibold text-amber-900">
            Temporary password — copy it now
          </p>

          <code className="mt-2 block break-all text-base">
            {temporaryPassword}
          </code>

          <p className="mt-2 text-xs text-amber-800">
            This password is displayed only once.
            Share it securely with the new user.
          </p>

          <button
            type="button"
            onClick={() => void copyPassword()}
            className="mt-3 rounded-lg bg-amber-800 px-3 py-2 text-sm text-white"
          >
            Copy password
          </button>

          {copyMessage && (
            <p className="mt-2 text-xs text-amber-900">
              {copyMessage}
            </p>
          )}
        </div>
      )}

      {/* Create account form */}
      {canManageTeam && (        <form
          onSubmit={submit}
          className="grid gap-3 rounded-xl border bg-white p-5 md:grid-cols-2"
        >
          <div>
            <label className="mb-1 block text-sm font-medium">
              Full name
            </label>

            <input
              required
              value={form.name}
              onChange={e =>
                setForm({ ...form, name: e.target.value })
              }
              placeholder="Enter full name"
              className="w-full rounded-lg border p-2.5"
            />
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium">
              Email address
            </label>

            <input
              required
              type="email"
              value={form.email}
              onChange={e =>
                setForm({ ...form, email: e.target.value })
              }
              placeholder="Enter email address"
              className="w-full rounded-lg border p-2.5"
            />
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium">
              Role
            </label>

            <select
              value={form.role}
              onChange={e =>
                setForm({
                  ...form,
                  role: e.target.value,
                  employee_id: '',
                })
              }
              className="w-full rounded-lg border p-2.5"
            >
              <option value="Employee">
                Employee
              </option>

              {isOwner && <option value="Manager">Manager</option>}
            </select>

            {isManager && <p className="mt-1 text-xs text-gray-500">Managers can view team accounts but cannot create or disable accounts.</p>}
          </div>

          {form.role === 'Employee' && (
            <div>
              <label className="mb-1 block text-sm font-medium">
                Existing Employee ID
              </label>

              <input
                required
                value={form.employee_id}
                onChange={e =>
                  setForm({
                    ...form,
                    employee_id: e.target.value,
                  })
                }
                placeholder="e.g. WG001"
                className="w-full rounded-lg border p-2.5"
              />

              <p className="mt-1 text-xs text-gray-500">
                The email must match that employee's existing record.
              </p>
            </div>
          )}

          <div className="md:col-span-2">
            <button
              type="submit"
              disabled={saving || loading}
              className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
            >
              {saving ? 'Creating...' : 'Create account'}
            </button>
          </div>
        </form>
      )}


      {isOwner && (
        <section className="overflow-hidden rounded-xl border bg-white">
          <div className="border-b p-4">
            <h3 className="font-semibold">Manager assignments</h3>
            <p className="mt-1 text-sm text-gray-500">Assign each employee to a manager. Managers will only see employees assigned to them.</p>
          </div>
          {assignmentError && <p className="m-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{assignmentError}</p>}
          {assignmentData.employees.length === 0 ? (
            <p className="p-4 text-sm text-gray-500">No employee records available to assign.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-gray-50 text-gray-500"><tr><th className="p-3">Employee</th><th className="p-3">Employee ID</th><th className="p-3">Assigned manager</th></tr></thead>
                <tbody>
                  {assignmentData.employees.map(employee => (
                    <tr key={employee.id} className="border-t">
                      <td className="p-3 font-medium">{employee.name}</td>
                      <td className="p-3">{employee.employee_id}</td>
                      <td className="p-3">
                        <select className="w-full rounded-lg border p-2" value={employee.manager_id || ''} onChange={event => void assignManager(employee.id, event.target.value)}>
                          <option value="">Unassigned</option>
                          {assignmentData.managers.map(manager => <option key={manager.id} value={manager.id}>{manager.name} ({manager.email})</option>)}
                        </select>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {isOwner && (
        <section className="overflow-hidden rounded-xl border bg-white">
          <div className="flex items-center justify-between border-b p-4">
            <div><h3 className="font-semibold">Recent audit activity</h3><p className="mt-1 text-sm text-gray-500">Stock movements, invoices, price overrides, refunds and permission changes.</p></div>
            <button type="button" onClick={() => void loadAuditLogs().catch(error => setAuditError(error instanceof Error ? error.message : 'Unable to load audit logs.'))} className="rounded border px-3 py-1.5 text-sm">Refresh</button>
          </div>
          {auditError && <p className="m-4 rounded bg-red-50 p-3 text-sm text-red-700">{auditError}</p>}
          <div className="grid gap-3 border-b p-4 sm:grid-cols-2 lg:grid-cols-5"><label className="text-xs text-gray-500">Action contains<input className="mt-1 w-full rounded border p-2 text-sm" placeholder="e.g. REFUND" value={auditFilters.action} onChange={e=>setAuditFilters({...auditFilters,action:e.target.value})}/></label><label className="text-xs text-gray-500">Record type<input className="mt-1 w-full rounded border p-2 text-sm" placeholder="Sale, Product..." value={auditFilters.entity_type} onChange={e=>setAuditFilters({...auditFilters,entity_type:e.target.value})}/></label><label className="text-xs text-gray-500">From date<input type="date" className="mt-1 w-full rounded border p-2 text-sm" value={auditFilters.from} onChange={e=>setAuditFilters({...auditFilters,from:e.target.value})}/></label><label className="text-xs text-gray-500">To date<input type="date" className="mt-1 w-full rounded border p-2 text-sm" value={auditFilters.to} onChange={e=>setAuditFilters({...auditFilters,to:e.target.value})}/></label><div className="flex items-end gap-2"><button type="button" onClick={()=>void loadAuditLogs().catch(error=>setAuditError(error instanceof Error?error.message:'Unable to load audit logs.'))} className="rounded bg-blue-600 px-3 py-2 text-sm font-medium text-white">Apply filters</button><button type="button" onClick={()=>{const cleared={action:'',entity_type:'',from:'',to:''};setAuditFilters(cleared);void loadAuditLogs(cleared).catch(error=>setAuditError(error instanceof Error?error.message:'Unable to load audit logs.'))}} className="rounded border px-3 py-2 text-sm">Clear</button></div></div>
          {auditLogs.length === 0 ? <p className="p-5 text-sm text-gray-500">No audit activity recorded yet.</p> : <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-gray-50 text-gray-500"><tr><th className="p-3">Time</th><th className="p-3">User</th><th className="p-3">Action</th><th className="p-3">Record</th><th className="p-3">Details</th></tr></thead><tbody>{auditLogs.map(log => <tr key={log.id} className="border-t"><td className="whitespace-nowrap p-3">{new Date(log.created_at).toLocaleString('en-IN')}</td><td className="p-3">{log.actor}</td><td className="p-3 font-medium">{log.action.replaceAll('_',' ')}</td><td className="p-3">{log.entity_type} #{log.entity_id}</td><td className="max-w-sm p-3 text-xs text-gray-600">{JSON.stringify(log.details)}</td></tr>)}</tbody></table></div>}
        </section>
      )}

      {/* Company accounts */}
      <section className="overflow-hidden rounded-xl border bg-white">

        <div className="flex items-center justify-between border-b p-4">
          <h3 className="font-semibold">
            Company accounts
          </h3>

          <button
            type="button"
            onClick={() => void load()}
            disabled={loading}
            className="rounded-lg border px-3 py-1.5 text-sm disabled:opacity-50"
          >            {loading ? 'Loading...' : 'Refresh'}
          </button>
        </div>

        {loading ? (
          <p className="p-5 text-sm text-gray-500">
            Loading team...
          </p>
        ) : error && members.length === 0 ? (
          <p className="p-5 text-sm text-gray-500">
            Unable to load team accounts.
          </p>
        ) : members.length === 0 ? (
          <p className="p-5 text-sm text-gray-500">
            No team accounts found.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">

              <thead className="bg-gray-50 text-gray-500">
                <tr>
                  <th className="p-3">Name</th>
                  <th className="p-3">Email</th>
                  <th className="p-3">Role</th>
                  <th className="p-3">Status</th>
                  {isOwner && <th className="p-3">Module access</th>}
                  {isOwner && <th className="p-3">Account</th>}
                </tr>
              </thead>

              <tbody>
                {members.map(member => (
                  <tr key={member.id} className="border-t">

                    <td className="p-3 font-medium">
                      {member.name}
                    </td>

                    <td className="p-3">
                      {member.email}
                    </td>

                    <td className="p-3">
                      {member.role}
                    </td>

                    <td className="p-3">
                      <span
                        className={
                          member.active
                            ? 'text-green-600'
                            : 'text-red-600'
                        }
                      >
                        {member.active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    {isOwner && <td className="p-3 min-w-64"><details><summary className="cursor-pointer text-blue-700">{(member.module_permissions || []).length} permission(s) assigned</summary><div className="mt-2 space-y-2 rounded-lg border bg-gray-50 p-3">{modulePermissionOptions.map(option => <label key={option.key} className="flex items-start gap-2 text-xs"><input type="checkbox" checked={(member.module_permissions || []).includes(option.key)} onChange={event => void togglePermission(member, option.key, event.target.checked)} className="mt-0.5"/><span>{option.label}</span></label>)}</div></details></td>}
                    {isOwner && <td className="p-3"><div className="flex flex-wrap gap-2"><button type="button" onClick={() => void setMemberPassword(member)} className="rounded border border-blue-300 px-2 py-1 text-xs text-blue-700">Set password</button><button type="button" onClick={async () => { try { await request('POST', { active: !member.active, __path: member.id }); await load() } catch (e) { setError(e instanceof Error ? e.message : 'Unable to update account.') } }} className="rounded border px-2 py-1 text-xs">{member.active ? 'Disable' : 'Enable'}</button></div></td>}

                  </tr>
                ))}
              </tbody>

            </table>
          </div>
        )}
      </section>
    </div>
  )
}
