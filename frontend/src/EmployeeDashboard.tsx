import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { UserRound, CalendarDays, Wallet, FileCheck2, CalendarPlus, Bell, RefreshCw, ExternalLink } from 'lucide-react'

type Employee = {
  id: number; employee_id: string; full_name: string; email: string; phone: string
  department: string; designation: string; joining_date: string; status: string
}
type Attendance = { id: number; date: string; check_in: string; check_out: string; status: string; remarks: string }
type Payroll = { id: number; month: number; year: number; basic_salary: string; allowances: string; deductions: string; net_salary: string; status: string }
type Document = { id: number; document_type: string; document_name: string; document_file: string; issue_date: string; expiry_date: string; status: string; notes: string }
type Leave = { id: number; leave_type: string; start_date: string; end_date: string; total_days: number; reason: string; status: string; manager_remarks: string; created_at: string }
type PortalData = { employee: Employee; attendance: Attendance[]; payroll: Payroll[]; documents: Document[]; leaves: Leave[] }
type Section = 'Overview' | 'My Profile' | 'My Attendance' | 'My Payslips' | 'My Documents' | 'Leave' | 'Notifications'

const money = (value: string | number) => '₹' + Number(value || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const monthName = (month: number) => new Date(2000, month - 1, 1).toLocaleString('en-IN', { month: 'long' })

async function api(url: string, options: RequestInit = {}) {
  const token = sessionStorage.getItem('workguard_token') || ''
  const headers = new Headers(options.headers)
  headers.set('Authorization', `Token ${token}`)
  if (options.body && !(options.body instanceof FormData)) headers.set('Content-Type', 'application/json')
  const response = await fetch(url, { ...options, headers })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.detail || data.error || `Request failed (HTTP ${response.status})`)
  return data
}

export default function EmployeeDashboard() {
  const [data, setData] = useState<PortalData | null>(null)
  const [section, setSection] = useState<Section>('Overview')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [leaveForm, setLeaveForm] = useState({ leave_type: 'Casual', start_date: '', end_date: '', reason: '' })

  const refresh = useCallback(async () => {
    setLoading(true); setError('')
    try { setData(await api('/api/employee-portal/')) }
    catch (e) { setError(e instanceof Error ? e.message : 'Unable to load your workspace.') }
    finally { setLoading(false) }
  }, [])

  useEffect(() => { void refresh() }, [refresh])

  const notifications = useMemo(() => {
    if (!data) return [] as { title: string; body: string }[]
    const items: { title: string; body: string }[] = []
    const pending = data.leaves.filter(x => x.status === 'Pending').length
    const unpaid = data.payroll.filter(x => x.status === 'Pending').length
    const expiring = data.documents.filter(x => x.status === 'Expiring Soon' || x.status === 'Expired').length
    if (pending) items.push({ title: 'Leave request awaiting review', body: `${pending} of your leave request(s) are pending.` })
    if (unpaid) items.push({ title: 'Payslip update', body: `${unpaid} of your payslip record(s) are marked pending.` })
    if (expiring) items.push({ title: 'Document attention required', body: `${expiring} of your compliance document(s) are expiring or expired.` })
    if (!items.length) items.push({ title: 'All caught up', body: 'There are no personal alerts at the moment.' })
    return items
  }, [data])

  async function downloadPayslip(id: number, period: string) {
    try {
      const token = sessionStorage.getItem('workguard_token') || ''
      const response = await fetch(`/api/payroll/salary-slip/${id}/`, {
        headers: { Authorization: `Token ${token}` },
      })
      if (!response.ok) {
        const result = await response.json().catch(() => ({}))
        throw new Error(result.detail || result.error || `Unable to download payslip (HTTP ${response.status})`)
      }
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `WorkGuard-payslip-${period.replace(/\s+/g, '-')}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to download payslip.')
    }
  }

  async function submitLeave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!data) return
    setSaving(true); setMessage(''); setError('')
    try {
      await api('/api/leaves/create/', { method: 'POST', body: JSON.stringify({ employee_id: data.employee.id, ...leaveForm }) })
      setMessage('Your leave application has been submitted.')
      setLeaveForm({ leave_type: 'Casual', start_date: '', end_date: '', reason: '' })
      await refresh()
      setSection('Leave')
    } catch (e) { setError(e instanceof Error ? e.message : 'Unable to submit leave application.') }
    finally { setSaving(false) }
  }

  const sections: { name: Section; icon: typeof UserRound }[] = [
    { name: 'Overview', icon: CalendarDays }, { name: 'My Profile', icon: UserRound },
    { name: 'My Attendance', icon: CalendarDays }, { name: 'My Payslips', icon: Wallet },
    { name: 'My Documents', icon: FileCheck2 }, { name: 'Leave', icon: CalendarPlus },
    { name: 'Notifications', icon: Bell },
  ]

  if (loading && !data) return <div className="min-h-screen grid place-items-center bg-slate-50 text-slate-600">Loading your personal workspace…</div>
  if (!data) return <div className="min-h-screen grid place-items-center bg-slate-50 p-6"><div className="max-w-lg rounded-2xl bg-white p-8 shadow"><h1 className="text-xl font-bold">Your workspace could not be loaded</h1><p className="mt-2 text-sm text-red-600">{error}</p><button onClick={() => void refresh()} className="mt-5 rounded-lg bg-blue-600 px-4 py-2 text-white">Try again</button></div></div>

  const employee = data.employee
  const present = data.attendance.filter(x => x.status === 'Present').length
  const latestPayroll = data.payroll[0]

  return <div className="min-h-screen bg-slate-50 text-slate-800">
    <header className="sticky top-0 z-20 border-b bg-white">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6">
        <div><div className="text-xl font-bold text-slate-900">WorkGuard AI</div><div className="text-xs text-slate-500">Employee Workspace</div></div>
        <div className="flex items-center gap-3"><div className="hidden text-right sm:block"><div className="text-sm font-semibold">{employee.full_name}</div><div className="text-xs text-slate-500">Employee · {employee.employee_id}</div></div></div>
      </div>
    </header>
    <div className="mx-auto grid max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:grid-cols-[230px_1fr]">
      <aside className="h-fit rounded-2xl border bg-white p-3"><div className="px-3 py-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Personal workspace</div>{sections.map(item => { const Icon = item.icon; return <button key={item.name} onClick={() => { setSection(item.name); setMessage('') }} className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-medium ${section === item.name ? 'bg-blue-50 text-blue-700' : 'text-slate-600 hover:bg-slate-50'}`}><Icon size={18}/>{item.name}</button> })}<button onClick={() => void refresh()} className="mt-3 flex w-full items-center gap-2 rounded-xl px-3 py-3 text-sm text-slate-500 hover:bg-slate-50"><RefreshCw size={16}/> Refresh my data</button></aside>
      <main className="min-w-0">
        <div className="mb-6"><p className="text-sm text-slate-500">Welcome back</p><h1 className="mt-1 text-2xl font-bold text-slate-900">{section === 'Overview' ? `Hello, ${employee.full_name.split(' ')[0]}!` : section}</h1><p className="mt-1 text-sm text-slate-500">Your personal employee information and requests.</p></div>
        {error && <div className="mb-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}
        {message && <div className="mb-4 rounded-xl border border-green-200 bg-green-50 p-3 text-sm text-green-700">{message}</div>}
        {section === 'Overview' && <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[['Attendance records', data.attendance.length], ['Present days', present], ['Payslips', data.payroll.length], ['My leave requests', data.leaves.length]].map(([label, value]) => <div key={String(label)} className="rounded-2xl border bg-white p-5"><div className="text-sm text-slate-500">{label}</div><div className="mt-2 text-3xl font-bold">{value}</div></div>)}
          </div>
          <div className="mt-5 grid gap-5 xl:grid-cols-2"><section className="rounded-2xl border bg-white p-5"><h2 className="font-semibold">My profile</h2><div className="mt-4 space-y-2 text-sm"><p><span className="text-slate-500">Employee ID:</span> {employee.employee_id}</p><p><span className="text-slate-500">Department:</span> {employee.department}</p><p><span className="text-slate-500">Designation:</span> {employee.designation}</p><p><span className="text-slate-500">Status:</span> {employee.status}</p></div></section><section className="rounded-2xl border bg-white p-5"><h2 className="font-semibold">Latest payslip</h2>{latestPayroll ? <><div className="mt-4 text-2xl font-bold">{money(latestPayroll.net_salary)}</div><p className="mt-1 text-sm text-slate-500">{monthName(latestPayroll.month)} {latestPayroll.year} · {latestPayroll.status}</p><button onClick={() => setSection('My Payslips')} className="mt-4 text-sm font-semibold text-blue-700">View my payslips →</button></> : <p className="mt-4 text-sm text-slate-500">No payslips are available yet.</p>}</section></div>
        </>}
        {section === 'My Profile' && <section className="rounded-2xl border bg-white p-6"><h2 className="font-semibold">Personal information</h2><div className="mt-5 grid gap-5 sm:grid-cols-2">{[['Full name', employee.full_name], ['Employee ID', employee.employee_id], ['Email', employee.email], ['Phone', employee.phone], ['Department', employee.department], ['Designation', employee.designation], ['Joining date', employee.joining_date], ['Employment status', employee.status]].map(([k,v]) => <div key={k}><div className="text-xs font-medium uppercase text-slate-400">{k}</div><div className="mt-1 font-medium">{v || '—'}</div></div>)}</div></section>}
        {section === 'My Attendance' && <section className="overflow-hidden rounded-2xl border bg-white"><div className="border-b p-5 font-semibold">My attendance history</div><div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-slate-500"><tr>{['Date','Check in','Check out','Status','Remarks'].map(x => <th key={x} className="px-4 py-3">{x}</th>)}</tr></thead><tbody>{data.attendance.map(row => <tr key={row.id} className="border-t"><td className="px-4 py-3">{row.date}</td><td className="px-4 py-3">{row.check_in || '—'}</td><td className="px-4 py-3">{row.check_out || '—'}</td><td className="px-4 py-3">{row.status}</td><td className="px-4 py-3">{row.remarks || '—'}</td></tr>)}</tbody></table>{!data.attendance.length && <p className="p-6 text-sm text-slate-500">No attendance records found.</p>}</div></section>}
        {section === 'My Payslips' && <div className="space-y-3">{data.payroll.map(row => <div key={row.id} className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border bg-white p-5"><div><div className="font-semibold">{monthName(row.month)} {row.year}</div><div className="mt-1 text-sm text-slate-500">Basic {money(row.basic_salary)} · Allowances {money(row.allowances)} · Deductions {money(row.deductions)}</div><div className="mt-2 text-sm">Status: <span className="font-semibold">{row.status}</span></div></div><div className="text-right"><div className="text-xl font-bold">{money(row.net_salary)}</div><button type="button" onClick={() => void downloadPayslip(row.id, `${monthName(row.month)} ${row.year}`)} className="mt-2 inline-flex items-center gap-1 text-sm font-semibold text-blue-700">Download payslip <ExternalLink size={14}/></button></div></div>)}{!data.payroll.length && <div className="rounded-2xl border bg-white p-6 text-sm text-slate-500">No payslips are available yet.</div>}</div>}
        {section === 'My Documents' && <div className="space-y-3">{data.documents.map(doc => <div key={doc.id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border bg-white p-5"><div><div className="font-semibold">{doc.document_name}</div><div className="mt-1 text-sm text-slate-500">{doc.document_type} · Expiry: {doc.expiry_date || 'Not specified'}</div><div className="mt-1 text-sm">Status: {doc.status}</div></div>{doc.document_file && <a href={doc.document_file} target="_blank" rel="noreferrer" className="text-sm font-semibold text-blue-700">View document ↗</a>}</div>)}{!data.documents.length && <div className="rounded-2xl border bg-white p-6 text-sm text-slate-500">No compliance documents are available.</div>}</div>}
        {section === 'Leave' && <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]"><form onSubmit={submitLeave} className="h-fit space-y-4 rounded-2xl border bg-white p-5"><h2 className="font-semibold">Apply for leave</h2><label className="block text-sm">Leave type<select required value={leaveForm.leave_type} onChange={e => setLeaveForm({...leaveForm, leave_type:e.target.value})} className="mt-1 w-full rounded-lg border p-2.5"><option>Casual</option><option>Sick</option><option>Earned</option><option>Unpaid</option><option>Other</option></select></label><label className="block text-sm">Start date<input required type="date" value={leaveForm.start_date} onChange={e => setLeaveForm({...leaveForm, start_date:e.target.value})} className="mt-1 w-full rounded-lg border p-2.5"/></label><label className="block text-sm">End date<input required type="date" min={leaveForm.start_date || undefined} value={leaveForm.end_date} onChange={e => setLeaveForm({...leaveForm, end_date:e.target.value})} className="mt-1 w-full rounded-lg border p-2.5"/></label><label className="block text-sm">Reason<textarea required rows={3} value={leaveForm.reason} onChange={e => setLeaveForm({...leaveForm, reason:e.target.value})} className="mt-1 w-full rounded-lg border p-2.5"/></label><button disabled={saving} className="w-full rounded-lg bg-blue-600 px-4 py-2.5 font-semibold text-white disabled:opacity-50">{saving ? 'Submitting…' : 'Submit application'}</button></form><section className="rounded-2xl border bg-white p-5"><h2 className="font-semibold">My leave history</h2><div className="mt-4 space-y-3">{data.leaves.map(row => <div key={row.id} className="rounded-xl border p-4"><div className="flex justify-between gap-3"><div className="font-medium">{row.leave_type} · {row.total_days} day(s)</div><span className="text-sm font-semibold">{row.status}</span></div><div className="mt-1 text-sm text-slate-500">{row.start_date} to {row.end_date}</div><p className="mt-2 text-sm">{row.reason}</p>{row.manager_remarks && <p className="mt-2 text-sm text-slate-500">Manager: {row.manager_remarks}</p>}</div>)}{!data.leaves.length && <p className="text-sm text-slate-500">No leave requests yet.</p>}</div></section></div>}
        {section === 'Notifications' && <div className="space-y-3">{notifications.map((item,i) => <div key={i} className="flex gap-3 rounded-2xl border bg-white p-5"><Bell className="mt-1 text-blue-600" size={18}/><div><div className="font-semibold">{item.title}</div><p className="mt-1 text-sm text-slate-500">{item.body}</p></div></div>)}</div>}
      </main>
    </div>
  </div>
}
