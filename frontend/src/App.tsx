
import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import {
  LayoutDashboard, Users, CalendarCheck, Wallet, FileCheck,
  Search, Bell, Menu, Plus, CheckCircle, Clock, AlertTriangle,
  X, Upload, ExternalLink, Pencil, Trash2, RefreshCw, Download,
  FileSpreadsheet, Bot, Send, Sparkles, BarChart3, Package, ShoppingCart, Briefcase
} from 'lucide-react'
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis,
  CartesianGrid, Tooltip, Legend, BarChart, Bar
} from 'recharts'
import { Workflow } from 'lucide-react'
import WorkflowBuilder from './WorkflowBuilder'
import TeamManagement from './TeamManagement'
interface Employee {
  id: number
  employee_id: string
  full_name: string
  email: string
  phone: string
  department: string
  designation: string
  joining_date: string
  monthly_salary: string
  status: string
}

interface AttendanceRecord {
  id: number
  employee_id: string
  employee_name: string
  date: string
  check_in: string
  check_out: string
  status: string
  remarks: string
}

interface PayrollRecord {
  id: number
  employee_id: string
  employee_name: string
  department: string
  month: number
  year: number
  basic_salary: string
  allowances: string
  deductions: string
  net_salary: string
  status: string
}

interface ComplianceDocument {
  id: number
  employee_id: string
  employee_name: string
  document_type: string
  document_name: string
  document_file: string
  issue_date: string
  expiry_date: string
  status: string
  notes: string
}
interface LeaveRequest {
  id: number
  employee_id: string
  employee_name: string
  leave_type: string
  start_date: string
  end_date: string
  total_days: number
  reason: string
  status: string
  manager_remarks: string
  created_at: string
}
interface NotificationItem {
  id: string
  title: string
  message: string
  page: Page
  level: 'danger' | 'warning' | 'info'
  savedAt?: string
}

interface AttendanceTrend {
  month: string
  present: number
  absent: number
  total: number
}

interface PayrollTrend {
  month: string
  paid_amount: number
  pending_amount: number
  total_amount: number
}

interface MonthlyAnalyticsData {
  attendance_trends: AttendanceTrend[]
  payroll_trends: PayrollTrend[]
}

interface InventoryProduct { id: number; name: string; sku: string; description: string; quantity: number; unit_price: string; reorder_level: number; low_stock: boolean }
interface SaleRecord { id: number; product: number; product_name: string; sku: string; quantity: number; unit_price: string; total_amount: string; customer_name: string; notes: string; sale_date: string }
interface ProjectRecord { id: number; name: string; description: string; status: string; start_date: string | null; due_date: string | null; budget: string; owner_name: string | null }

interface DashboardData {
  employees: { total: number; active: number }
  attendance: { present_today: number; absent_today: number }
  payroll: { total_records: number; pending: number; paid: number }
  compliance: { valid: number; expiring_soon: number; expired: number }
}

interface RiskItem {
  id: number
  category: string
  employee_id: string
  employee_name: string
  severity: 'High' | 'Medium' | 'Low'
  title: string
  description: string
  recommendation: string
}

interface RiskDetectionData {
  total_risks: number
  high: number
  medium: number
  low: number
}

type Page =
  | 'Dashboard'
  | 'HR Analytics'
  | 'Employees'
  | 'Attendance'
  | 'Leave'
  | 'Payroll'
  | 'Compliance'
  | 'Notification History'
  | 'Reports'
  | 'Record-Risk Detection'
  | 'AI Workforce Assistant'
  | 'Workflow Builder'
  | 'Team Management'
  | 'Workspace Settings'
  | 'Inventory'
  | 'Sales'
  | 'Projects'
  | 'Employee Portal'
const API = '/api'
async function apiFetch(
  url: RequestInfo | URL,
  options: RequestInit = {}
): Promise<Response> {
  const token = sessionStorage.getItem('workguard_token')

  const headers = new Headers(options.headers)

  if (token) {
    headers.set('Authorization', `Token ${token}`)
  }

  return fetch(url, {
    ...options,
    headers,
  })
}

const initialEmployeeForm = {
  employee_id: '',
  full_name: '',
  email: '',
  phone: '',
  department: '',
  designation: '',
  joining_date: '',
  monthly_salary: '',
  status: 'Active',
}

const initialAttendanceForm = {
  employee_id: '',
  date: new Date().toISOString().slice(0, 10),
  check_in: '',
  check_out: '',
  status: 'Present',
  remarks: '',
}


const initialLeaveForm = {
  employee_id: '',
  leave_type: 'Casual',
  start_date: '',
  end_date: '',
  reason: '',
}
const initialComplianceForm = {
  employee_id: '',
  document_type: 'Employment Agreement',
  document_name: '',
  issue_date: '',
  expiry_date: '',
  notes: '',
  document_file: null as File | null,
}

const initialPayrollForm = {
  employee_id: '',
  month: String(new Date().getMonth() + 1),
  year: String(new Date().getFullYear()),
  basic_salary: '',
  allowances: '0',
  deductions: '0',
}

const money = (value: string | number) =>
  '₹' + Number(value || 0).toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })

async function readResponse(response: Response) {
  const text = await response.text()
  if (!text) return {}

  try {
    return JSON.parse(text)
  } catch {
    return { error: text }
  }
}


function Modal({ title, onClose, children }: {
  title: string
  onClose: () => void
  children: ReactNode
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-2xl bg-white shadow-xl">
        <div className="sticky top-0 flex items-center justify-between border-b bg-white px-6 py-4">
          <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-gray-500 hover:bg-gray-100"
          >
            <X size={20} />
          </button>
        </div>
        <div className="p-6">{children}</div>
      </div>
    </div>
  )
}

function App() {
  const [page, setPage] = useState<Page>('Dashboard')
  const [userRole, setUserRole] = useState<'Admin' | 'HR Manager' | 'Employee' | ''>('')
  const [currentUser, setCurrentUser] = useState<any>(null)
  const [workspaceName, setWorkspaceName] = useState('')
  const [businessType, setBusinessType] = useState('general')
  const [enabledModules, setEnabledModules] = useState<string[]>(['hr'])
  const [workspaceMessage, setWorkspaceMessage] = useState('')
  const [workspaceError, setWorkspaceError] = useState('')
  const [canAccessTeamManagement, setCanAccessTeamManagement] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [saving, setSaving] = useState(false)
  const [editSaving, setEditSaving] = useState(false)
  const [assistantQuestion, setAssistantQuestion] = useState('')
  const [assistantAnswer, setAssistantAnswer] = useState('')
  const [assistantLoading, setAssistantLoading] = useState(false)

  const [riskItems, setRiskItems] = useState<RiskItem[]>([])
  const [riskSummary, setRiskSummary] = useState<RiskDetectionData>({
    total_risks: 0,
    high: 0,
    medium: 0,
    low: 0,
  })
  const [riskLoading, setRiskLoading] = useState(false)
  const [riskError, setRiskError] = useState('')

  const [dashboard, setDashboard] = useState<DashboardData | null>(null)
  const [monthlyAnalytics, setMonthlyAnalytics] = useState<MonthlyAnalyticsData>({
    attendance_trends: [],
    payroll_trends: [],
  })
  const [employees, setEmployees] = useState<Employee[]>([])
  const [attendance, setAttendance] = useState<AttendanceRecord[]>([])
  const [leaves, setLeaves] = useState<LeaveRequest[]>([])
  const [showLeaveModal, setShowLeaveModal] = useState(false)
  const [leaveForm, setLeaveForm] = useState(initialLeaveForm)
  const [payroll, setPayroll] = useState<PayrollRecord[]>([])
  const [documents, setDocuments] = useState<ComplianceDocument[]>([])
  const [products, setProducts] = useState<InventoryProduct[]>([])
  const [salesRecords, setSalesRecords] = useState<SaleRecord[]>([])
  const [projects, setProjects] = useState<ProjectRecord[]>([])
  const [moduleMessage, setModuleMessage] = useState('')
  const [moduleError, setModuleError] = useState('')
  const [productForm, setProductForm] = useState({ name: '', sku: '', description: '', quantity: '0', unit_price: '0', reorder_level: '5' })
  const [saleForm, setSaleForm] = useState({ product_id: '', quantity: '1', unit_price: '', customer_name: '', sale_date: new Date().toISOString().slice(0, 10), notes: '' })
  const [projectForm, setProjectForm] = useState({ name: '', description: '', status: 'Planning', start_date: '', due_date: '', budget: '0' })
  const [showNotifications, setShowNotifications] = useState(false)
  const [notificationHistory, setNotificationHistory] = useState<NotificationItem[]>(() => {
    try {
      const saved = localStorage.getItem('workguard_notification_history')
      return saved ? JSON.parse(saved) as NotificationItem[] : []
    } catch {
      return []
    }
  })
  const [readNotificationIds, setReadNotificationIds] = useState<string[]>(() => {
    try {
      const saved = localStorage.getItem('workguard_read_notifications')
      return saved ? JSON.parse(saved) as string[] : []
    } catch {
      return []
    }
  })

  const [employeeSearch, setEmployeeSearch] = useState('')
  const [departmentFilter, setDepartmentFilter] = useState('All')
  const [employeeStatusFilter, setEmployeeStatusFilter] = useState('All')
  const [complianceSearch, setComplianceSearch] = useState('')
  const [notificationStatusFilter, setNotificationStatusFilter] = useState<'All' | 'Unread' | 'Read'>('All')
  const [notificationCategoryFilter, setNotificationCategoryFilter] = useState<'All' | 'Attendance' | 'Leave' | 'Payroll' | 'Compliance'>('All')
  const [notificationSearch, setNotificationSearch] = useState('')

  const [showEmployeeModal, setShowEmployeeModal] = useState(false)
  const [showAttendanceModal, setShowAttendanceModal] = useState(false)
  const [showComplianceModal, setShowComplianceModal] = useState(false)
  const [showPayrollModal, setShowPayrollModal] = useState(false)

  const [employeeForm, setEmployeeForm] = useState(initialEmployeeForm)
  const [attendanceForm, setAttendanceForm] = useState(initialAttendanceForm)
  const [editAttendanceForm, setEditAttendanceForm] = useState(initialAttendanceForm)
  const [complianceForm, setComplianceForm] = useState(initialComplianceForm)
  const [payrollForm, setPayrollForm] = useState(initialPayrollForm)

  const [editingEmployee, setEditingEmployee] = useState<Employee | null>(null)
  const [editingAttendance, setEditingAttendance] = useState<AttendanceRecord | null>(null)
  const [editingDocument, setEditingDocument] = useState<ComplianceDocument | null>(null)
  const [editingPayroll, setEditingPayroll] = useState<PayrollRecord | null>(null)
  const [editComplianceForm, setEditComplianceForm] = useState(initialComplianceForm)

  async function loadData() {
    setLoading(true)
    setLoadError('')
    try {
      const identityResponse = await apiFetch(`${API}/me/`)
      const identity = await readResponse(identityResponse)
      if (!identityResponse.ok) throw new Error(identity.detail || 'Unable to load account details.')

      const role = identity.role as 'Admin' | 'HR Manager' | 'Employee'
      setUserRole(role)
      setCurrentUser(identity)
      setWorkspaceName(identity.company?.name || '')
      setBusinessType(identity.company?.business_type || 'general')
      setEnabledModules(identity.company?.enabled_modules || ['hr'])
      setCanAccessTeamManagement(role === 'Admin' || role === 'HR Manager')

      const endpoints: Record<string, string> = role === 'Employee'
        ? {
            attendance: `${API}/attendance/`,
            payroll: `${API}/payroll/my/`,
            compliance: `${API}/compliance/`,
            leaves: `${API}/leaves/`,
          }
        : {
            dashboard: `${API}/dashboard/stats/`,
            analytics: `${API}/dashboard/analytics/`,
            employees: `${API}/employees/`,
            attendance: `${API}/attendance/`,
            payroll: `${API}/payroll/`,
            compliance: `${API}/compliance/`,
            leaves: `${API}/leaves/`,
            ...(identity.company?.enabled_modules?.includes('inventory') ? { inventory: `${API}/inventory/` } : {}),
            ...(identity.company?.enabled_modules?.includes('sales') ? { sales: `${API}/sales/` } : {}),
            ...(identity.company?.enabled_modules?.includes('projects') ? { projects: `${API}/projects/` } : {}),
          }

      const results = await Promise.all(Object.entries(endpoints).map(async ([key, url]) => {
        try {
          const response = await apiFetch(url)
          const data = await readResponse(response)
          if (!response.ok) throw new Error(data.detail || data.error || `HTTP ${response.status}`)
          return { key, data, error: null as string | null }
        } catch (error) {
          return { key, data: null, error: error instanceof Error ? error.message : String(error) }
        }
      }))
      const getData = (key: string): any => results.find(item => item.key === key)?.data
      if (role === 'Employee') {
        const ownEmployee = identity.employee
        if (ownEmployee) setEmployees([ownEmployee])
        setPage('Employee Portal')
      } else {
        const employeesData = getData('employees')
        if (employeesData) setEmployees(employeesData.employees || [])

        const dashboardData = getData('dashboard')
        const analyticsData = getData('analytics')
        if (dashboardData) setDashboard(dashboardData)
        if (analyticsData) setMonthlyAnalytics({ attendance_trends: analyticsData.attendance_trends || [], payroll_trends: analyticsData.payroll_trends || [] })
      }
      const attendanceData = getData('attendance')
      const payrollData = getData('payroll')
      const complianceData = getData('compliance')
      const leaveData = getData('leaves')
      if (attendanceData) setAttendance(attendanceData.attendance || [])
      if (payrollData) setPayroll(payrollData.payroll || [])
      if (complianceData) setDocuments(complianceData.documents || [])
      if (leaveData) setLeaves(leaveData.leaves || [])
      const inventoryData = getData('inventory')
      const salesData = getData('sales')
      const projectsData = getData('projects')
      if (inventoryData) setProducts(inventoryData.products || [])
      if (salesData) setSalesRecords(salesData.sales || [])
      if (projectsData) setProjects(projectsData.projects || [])
      if (role === 'Employee' && identity.employee?.id) {
        setLeaveForm(previous => ({ ...previous, employee_id: String(identity.employee.id) }))
      }
      const failures = results.filter(item => item.error)
      if (failures.length) console.error('WorkGuard AI data-loading errors:', failures)
    } catch (error) {
      console.error('WorkGuard AI data-loading error:', error)
      setLoadError(error instanceof Error ? error.message : 'WorkGuard AI could not load your account.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadData()
  }, [])

  useEffect(() => {
    if (userRole === 'Employee' && page !== 'Employee Portal') setPage('Employee Portal')
    if (userRole && userRole !== 'Employee' && page === 'Employee Portal') setPage('Dashboard')
  }, [userRole, page])

  async function saveWorkspaceSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setWorkspaceMessage('')
    setWorkspaceError('')
    setSaving(true)
    try {
      const response = await apiFetch(`${API}/auth/workspace/`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: workspaceName,
          business_type: businessType,
          enabled_modules: enabledModules,
        }),
      })
      const result = await readResponse(response)
      if (!response.ok) throw new Error(result.detail || 'Unable to save workspace settings.')
      setCurrentUser((current: any) => ({ ...current, company: result.company }))
      setEnabledModules(result.company.enabled_modules || ['hr'])
      setWorkspaceMessage('Workspace settings saved successfully.')
    } catch (error) {
      setWorkspaceError(error instanceof Error ? error.message : 'Unable to save workspace settings.')
    } finally {
      setSaving(false)
    }
  }

  async function runRiskDetection() {
    setRiskLoading(true)
    setRiskError('')

    try {
      const response = await apiFetch(`${API}/reports/risk-detection/`)
      const result = await readResponse(response)

      if (!response.ok || result.success === false) {
        throw new Error(result.error || 'Unable to run record-risk detection.')
      }

      setRiskItems(result.risks || [])
      setRiskSummary(result.summary || {
        total_risks: 0,
        high: 0,
        medium: 0,
        low: 0,
      })
    } catch (error) {
      setRiskError(
        error instanceof Error
          ? error.message
          : 'Unable to load risk detection results.'
      )
    } finally {
      setRiskLoading(false)
    }
  }

  useEffect(() => {
    if (page === 'Record-Risk Detection') {
      runRiskDetection()
    }
  }, [page])

  async function handleAssistantSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const question = assistantQuestion.trim()
    if (!question || assistantLoading) return

    setAssistantLoading(true)
    setAssistantAnswer('')

    try {
      const response = await apiFetch(`${API}/dashboard/assistant/ask/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      })
      const result = await readResponse(response)
      if (!response.ok || result.success === false) {
        throw new Error(result.error || 'Unable to get an answer. Please try again.')
      }
      setAssistantAnswer(result.answer || 'I could not find an answer for that question.')
    } catch (error) {
      setAssistantAnswer(error instanceof Error ? error.message : 'Something went wrong. Please try again.')
    } finally {
      setAssistantLoading(false)
    }
  }

  useEffect(() => {
    try {
      localStorage.setItem(
        'workguard_read_notifications',
        JSON.stringify(readNotificationIds)
      )
    } catch (error) {
      console.warn('Unable to save notification read status:', error)
    }
  }, [readNotificationIds])

  // EMPLOYEE FUNCTIONS

  async function handleEmployeeSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)

    try {
      const isEditing = editingEmployee !== null

      const response = await apiFetch(
        isEditing
          ? `${API}/employees/update/${editingEmployee.id}/`
          : `${API}/employees/create/`,
        {
          method: isEditing ? 'PUT' : 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(employeeForm),
        }
      )

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to save employee')
      }

      alert(isEditing ? 'Employee updated successfully!' : 'Employee added successfully!')

      setShowEmployeeModal(false)
      setEditingEmployee(null)
      setEmployeeForm(initialEmployeeForm)

      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    } finally {
      setSaving(false)
    }
  }

  function openEditEmployee(employee: Employee) {
    setEditingEmployee(employee)

    setEmployeeForm({
      employee_id: employee.employee_id,
      full_name: employee.full_name,
      email: employee.email,
      phone: employee.phone,
      department: employee.department,
      designation: employee.designation,
      joining_date: employee.joining_date,
      monthly_salary: employee.monthly_salary,
      status: employee.status,
    })

    setShowEmployeeModal(true)
  }

  async function handleDeleteEmployee(employee: Employee) {
    if (!window.confirm(
      `Permanently delete ${employee.full_name}? Related records may also be deleted.`
    )) return

    try {
      const response = await apiFetch(`${API}/employees/delete/${employee.id}/`, {
        method: 'DELETE',
      })

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to delete employee')
      }

      alert('Employee deleted successfully!')
      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    }
  }

  // ATTENDANCE FUNCTIONS

  async function handleAttendanceSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const selectedEmployee = employees.find(
      employee => String(employee.id) === attendanceForm.employee_id
    )

    if (!selectedEmployee || selectedEmployee.status !== 'Active') {
      alert('Please select an active employee.')
      return
    }

    setSaving(true)

    try {
      const response = await apiFetch(`${API}/attendance/create/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...attendanceForm,
          employee_id: Number(attendanceForm.employee_id),
        }),
      })

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to save attendance')
      }

      alert('Attendance marked successfully!')
      setShowAttendanceModal(false)
      setAttendanceForm(initialAttendanceForm)
      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    } finally {
      setSaving(false)
    }
  }

  function openEditAttendance(record: AttendanceRecord) {
    const employee = employees.find(
      item => item.employee_id === record.employee_id
    )

    setEditingAttendance(record)
    setEditAttendanceForm({
      employee_id: employee ? String(employee.id) : '',
      date: record.date,
      check_in: record.check_in || '',
      check_out: record.check_out || '',
      status: record.status,
      remarks: record.remarks || '',
    })
  }

  async function handleEditAttendance(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!editingAttendance) return

    const selectedEmployee = employees.find(
      employee => String(employee.id) === editAttendanceForm.employee_id
    )

    if (!selectedEmployee) {
      alert('Please select a valid employee.')
      return
    }

    // Allow an existing inactive employee's record to be edited,
    // but do not allow changing the record to another inactive employee.
    if (
      selectedEmployee.status !== 'Active' &&
      selectedEmployee.employee_id !== editingAttendance.employee_id
    ) {
      alert('Please select an active employee.')
      return
    }

    setEditSaving(true)

    try {
      const response = await apiFetch(
        `${API}/attendance/update/${editingAttendance.id}/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            ...editAttendanceForm,
            employee_id: Number(editAttendanceForm.employee_id),
          }),
        }
      )

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to update attendance')
      }

      alert('Attendance updated successfully!')
      setEditingAttendance(null)
      setEditAttendanceForm(initialAttendanceForm)
      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    } finally {
      setEditSaving(false)
    }
  }

  async function handleAttendanceDelete(record: AttendanceRecord) {
    const confirmed = window.confirm(
      `Are you sure you want to delete ${record.employee_name}'s attendance record for ${record.date}?`
    )

    if (!confirmed) return

    try {
      const response = await apiFetch(`${API}/attendance/delete/${record.id}/`, {
        method: 'POST',
      })

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to delete attendance record')
      }

      alert('Attendance record deleted successfully!')
      await loadData()
    } catch (error) {
      console.error('Delete attendance error:', error)
      alert(error instanceof Error ? error.message : 'Something went wrong')
    }
  }

  // LEAVE MANAGEMENT FUNCTIONS

async function handleLeaveSubmit(event: FormEvent<HTMLFormElement>) {
  event.preventDefault()

  if (!leaveForm.employee_id || !Number.isInteger(Number(leaveForm.employee_id))) {
    alert('Please select an employee.')
    return
  }

  if (!leaveForm.start_date || !leaveForm.end_date) {
    alert('Please select both leave dates.')
    return
  }

  if (leaveForm.end_date < leaveForm.start_date) {
    alert('End date cannot be before start date.')
    return
  }

  setSaving(true)

  try {
    const response = await apiFetch(`${API}/leaves/create/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ...leaveForm,
        employee_id: Number(leaveForm.employee_id),
      }),
    })

    const result = await readResponse(response)

    if (!response.ok) {
      throw new Error(result.error || 'Unable to submit leave request')
    }

    alert('Leave request submitted successfully!')

    setShowLeaveModal(false)
    setLeaveForm(initialLeaveForm)

    await loadData()
  } catch (error) {
    alert(error instanceof Error ? error.message : 'Something went wrong')
  } finally {
    setSaving(false)
  }
}

async function handleLeaveStatus(leave: LeaveRequest, status: string) {
  const confirmed = window.confirm(
    `Are you sure you want to ${status.toLowerCase()} this leave request?`
  )

  if (!confirmed) return

  try {
    const response = await apiFetch(`${API}/leaves/status/${leave.id}/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    })

    const result = await readResponse(response)

    if (!response.ok) {
      throw new Error(result.error || 'Unable to update leave status')
    }

    alert(`Leave request ${status.toLowerCase()} successfully!`)
    await loadData()
  } catch (error) {
    alert(error instanceof Error ? error.message : 'Something went wrong')
  }
}

async function handleLeaveDelete(leave: LeaveRequest) {
  if (!window.confirm('Are you sure you want to delete this leave request?')) {
    return
  }

  try {
    const response = await apiFetch(`${API}/leaves/delete/${leave.id}/`, {
      method: 'DELETE',
    })

    const result = await readResponse(response)

    if (!response.ok) {
      throw new Error(result.error || 'Unable to delete leave request')
    }

    alert('Leave request deleted successfully!')
    await loadData()
  } catch (error) {
    alert(error instanceof Error ? error.message : 'Something went wrong')
  }
}
  // PAYROLL FUNCTIONS

  async function handlePayrollSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)

    try {
      const isEditing = editingPayroll !== null

      if (isEditing && editingPayroll.status === 'Paid') {
        throw new Error('Paid payroll records cannot be edited.')
      }

      const payload = {
        employee_id: payrollForm.employee_id,
        month: Number(payrollForm.month),
        year: Number(payrollForm.year),
        basic_salary: payrollForm.basic_salary,
        allowances: payrollForm.allowances || '0',
        deductions: payrollForm.deductions || '0',
      }

      const response = await apiFetch(
        isEditing
          ? `${API}/payroll/update/${editingPayroll.id}/`
          : `${API}/payroll/create/`,
        {
          method: isEditing ? 'PUT' : 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        }
      )

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to save payroll')
      }

      alert(isEditing
        ? 'Payroll updated successfully!'
        : 'Payroll record created successfully!'
      )

      setShowPayrollModal(false)
      setEditingPayroll(null)
      setPayrollForm(initialPayrollForm)

      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    } finally {
      setSaving(false)
    }
  }

  function openEditPayroll(record: PayrollRecord) {
    if (record.status === 'Paid') {
      alert('Paid payroll records cannot be edited.')
      return
    }

    setEditingPayroll(record)

    setPayrollForm({
      employee_id: record.employee_id,
      month: String(record.month),
      year: String(record.year),
      basic_salary: record.basic_salary,
      allowances: record.allowances,
      deductions: record.deductions,
    })

    setShowPayrollModal(true)
  }

  async function handleMarkPaid(record: PayrollRecord) {
    if (record.status === 'Paid') {
      alert('This payroll record is already marked as Paid.')
      return
    }

    if (!window.confirm(
      `Mark ${record.employee_name}'s ${record.month}/${record.year} payroll as Paid?`
    )) return

    try {
      const response = await apiFetch(`${API}/payroll/mark-paid/${record.id}/`, {
        method: 'POST',
      })

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to mark payroll as paid')
      }

      alert('Payroll marked as Paid successfully!')
      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    }
  }

  async function handleDeletePayroll(record: PayrollRecord) {
    if (!window.confirm(
      `Permanently delete ${record.employee_name}'s payroll for ${record.month}/${record.year}?`
    )) return

    try {
      const response = await apiFetch(`${API}/payroll/delete/${record.id}/`, {
        method: 'DELETE',
      })

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to delete payroll')
      }

      alert('Payroll deleted successfully!')
      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    }
  }

  async function downloadAuthenticatedFile(url: string, filename: string) {
    try {
      const response = await apiFetch(url)

      if (!response.ok) {
        const result = await readResponse(response)
        throw new Error(
          result.error || result.detail || `Download failed (HTTP ${response.status}).`
        )
      }

      const blob = await response.blob()
      const objectUrl = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = objectUrl
      link.download = filename
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(objectUrl)
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Unable to download the file.')
    }
  }

  function downloadSalarySlip(record: PayrollRecord) {
    void downloadAuthenticatedFile(
      `${API}/payroll/salary-slip/${record.id}/`,
      `salary_slip_${record.employee_id}_${record.month}_${record.year}.pdf`
    )
  }

  function downloadReport(reportType: string, format: 'pdf' | 'excel') {
    void downloadAuthenticatedFile(
      `${API}/reports/${reportType}/${format}/`,
      `${reportType}_report.${format === 'pdf' ? 'pdf' : 'xlsx'}`
    )
  }

  function downloadAnalyticsExcel() {
    const rows: (string | number)[][] = [
      ['WorkGuard AI - Monthly HR Analytics'],
      ['Six-month attendance and payroll summary'],
      [],
      ['Month', 'Present', 'Absent', 'Attendance Records', 'Paid Payroll (INR)', 'Pending Payroll (INR)', 'Total Payroll (INR)'],
    ]

    monthlyAnalytics.attendance_trends.forEach(item => {
      const payrollItem = monthlyAnalytics.payroll_trends.find(
        record => record.month === item.month
      )
      const monthLabel = new Date(`${item.month}-01T00:00:00`).toLocaleDateString(
        'en-IN',
        { month: 'long', year: 'numeric' }
      )
      rows.push([
        monthLabel,
        item.present,
        item.absent,
        item.total,
        payrollItem?.paid_amount || 0,
        payrollItem?.pending_amount || 0,
        payrollItem?.total_amount || 0,
      ])
    })

    const csv = rows.map(row => row.map(value => {
      const text = String(value ?? '')
      return `"${text.replace(/"/g, '""')}"`
    }).join(',')).join('\r\n')

    const blob = new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'workguard_hr_analytics.csv'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
  }

  function downloadAnalyticsPDF() {
    const printWindow = window.open('', '_blank')
    if (!printWindow) {
      alert('Please allow pop-ups for WorkGuard AI to create the PDF report.')
      return
    }

    const attendanceTotal = monthlyAnalytics.attendance_trends.reduce(
      (sum, item) => sum + item.total, 0
    )
    const presentTotal = monthlyAnalytics.attendance_trends.reduce(
      (sum, item) => sum + item.present, 0
    )
    const paidTotal = monthlyAnalytics.payroll_trends.reduce(
      (sum, item) => sum + item.paid_amount, 0
    )
    const pendingTotal = monthlyAnalytics.payroll_trends.reduce(
      (sum, item) => sum + item.pending_amount, 0
    )
    const formatMoney = (value: number) => `₹${value.toLocaleString('en-IN', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`
    const monthRows = monthlyAnalytics.attendance_trends.map(item => {
      const payrollItem = monthlyAnalytics.payroll_trends.find(
        record => record.month === item.month
      )
      const monthLabel = new Date(`${item.month}-01T00:00:00`).toLocaleDateString(
        'en-IN',
        { month: 'long', year: 'numeric' }
      )
      return `<tr><td>${monthLabel}</td><td>${item.present}</td><td>${item.absent}</td><td>${item.total}</td><td>${formatMoney(payrollItem?.paid_amount || 0)}</td><td>${formatMoney(payrollItem?.pending_amount || 0)}</td><td>${formatMoney(payrollItem?.total_amount || 0)}</td></tr>`
    }).join('')

    printWindow.document.write(`<!doctype html>
      <html><head><title>WorkGuard AI - HR Analytics</title>
      <style>
        body{font-family:Arial,sans-serif;color:#172033;padding:28px;font-size:12px}
        h1{font-size:22px;margin:0 0 6px} .sub{color:#64748b;margin:0 0 22px}
        .summary{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:18px 0 24px}
        .metric{border:1px solid #dbe2ea;border-radius:8px;padding:12px}
        .metric span{display:block;color:#64748b;font-size:11px;margin-bottom:7px}
        .metric strong{font-size:16px}
        h2{font-size:16px;margin:22px 0 10px}
        table{width:100%;border-collapse:collapse;font-size:10px}
        th,td{border:1px solid #dbe2ea;padding:8px;text-align:right}
        th:first-child,td:first-child{text-align:left}
        th{background:#f1f5f9}
        .note{color:#64748b;font-size:10px;margin-top:12px}
        .actions{margin-bottom:18px}
        button{padding:9px 14px;background:#1d4ed8;color:white;border:0;border-radius:6px;cursor:pointer}
        @media print{body{padding:0}.actions{display:none}.summary{grid-template-columns:repeat(4,1fr)}}
      </style></head><body>
      <div class="actions"><button onclick="window.print()">Print / Save as PDF</button></div>
      <h1>WorkGuard AI - Monthly HR Analytics</h1>
      <p class="sub">Six-month attendance and payroll summary . Generated ${new Date().toLocaleString('en-IN')}</p>
      <div class="summary">
        <div class="metric"><span>Attendance Records</span><strong>${attendanceTotal}</strong></div>
        <div class="metric"><span>Present Records</span><strong>${presentTotal}</strong></div>
        <div class="metric"><span>Paid Payroll</span><strong>${formatMoney(paidTotal)}</strong></div>
        <div class="metric"><span>Pending Payroll</span><strong>${formatMoney(pendingTotal)}</strong></div>
      </div>
      <h2>Six-Month Analytics Details</h2>
      <table><thead><tr><th>Month</th><th>Present</th><th>Absent</th><th>Attendance Records</th><th>Paid Payroll</th><th>Pending Payroll</th><th>Total Payroll</th></tr></thead>
      <tbody>${monthRows || '<tr><td colspan="7">No analytics data available</td></tr>'}</tbody></table>
      <p class="note">Attendance figures count recorded entries, not scheduled working days. Payroll amounts reflect records marked Paid or Pending in WorkGuard AI.</p>
      </body></html>`)
    printWindow.document.close()
  }

  // COMPLIANCE FUNCTIONS

  async function handleComplianceSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)

    try {
      const formData = new FormData()

      formData.append('employee_id', complianceForm.employee_id)
      formData.append('document_type', complianceForm.document_type)
      formData.append('document_name', complianceForm.document_name)
      formData.append('issue_date', complianceForm.issue_date)
      formData.append('expiry_date', complianceForm.expiry_date)
      formData.append('notes', complianceForm.notes)

      if (complianceForm.document_file) {
        formData.append('document_file', complianceForm.document_file)
      }

      const response = await apiFetch(`${API}/compliance/create/`, {
        method: 'POST',
        body: formData,
      })

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to upload document')
      }

      alert('Document uploaded successfully!')

      setShowComplianceModal(false)
      setComplianceForm(initialComplianceForm)

      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    } finally {
      setSaving(false)
    }
  }

  function openEditDocument(document: ComplianceDocument) {
    setEditingDocument(document)

    setEditComplianceForm({
      employee_id: document.employee_id,
      document_type: document.document_type,
      document_name: document.document_name,
      issue_date: document.issue_date || '',
      expiry_date: document.expiry_date || '',
      notes: document.notes || '',
      document_file: null,
    })
  }

  async function handleEditCompliance(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!editingDocument) return

    setEditSaving(true)

    try {
      const formData = new FormData()

      formData.append('employee_id', editComplianceForm.employee_id)
      formData.append('document_type', editComplianceForm.document_type)
      formData.append('document_name', editComplianceForm.document_name)
      formData.append('issue_date', editComplianceForm.issue_date)
      formData.append('expiry_date', editComplianceForm.expiry_date)
      formData.append('notes', editComplianceForm.notes)

      if (editComplianceForm.document_file) {
        formData.append('document_file', editComplianceForm.document_file)
      }

      const response = await apiFetch(
        `${API}/compliance/update/${editingDocument.id}/`,
        {
          method: 'POST',
          body: formData,
        }
      )

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to update document')
      }

      alert('Document updated successfully!')
      setEditingDocument(null)

      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    } finally {
      setEditSaving(false)
    }
  }

  async function handleDeleteCompliance(documentId: number) {
    if (!window.confirm('Permanently delete this document?')) return

    try {
      const response = await apiFetch(
        `${API}/compliance/delete/${documentId}/`,
        { method: 'DELETE' }
      )

      const result = await readResponse(response)

      if (!response.ok) {
        throw new Error(result.error || 'Unable to delete document')
      }

      alert('Document deleted successfully!')
      await loadData()
    } catch (error) {
      alert(error instanceof Error ? error.message : 'Something went wrong')
    }
  }

  async function submitModuleRequest(url: string, method: string, payload?: unknown) {
    setModuleMessage('')
    setModuleError('')
    try {
      const response = await apiFetch(url, { method, headers: { 'Content-Type': 'application/json' }, ...(payload === undefined ? {} : { body: JSON.stringify(payload) }) })
      const result = await readResponse(response)
      if (!response.ok) throw new Error(result.detail || result.message || 'The request could not be completed.')
      setModuleMessage(result.message || 'Saved successfully.')
      await loadData()
      return true
    } catch (error) {
      setModuleError(error instanceof Error ? error.message : 'The request could not be completed.')
      return false
    }
  }

  async function handleProductSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const ok = await submitModuleRequest(`${API}/inventory/`, 'POST', { ...productForm, quantity: Number(productForm.quantity), unit_price: productForm.unit_price, reorder_level: Number(productForm.reorder_level) })
    if (ok) setProductForm({ name: '', sku: '', description: '', quantity: '0', unit_price: '0', reorder_level: '5' })
  }

  async function handleSaleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const ok = await submitModuleRequest(`${API}/sales/`, 'POST', { ...saleForm, product_id: Number(saleForm.product_id), quantity: Number(saleForm.quantity) })
    if (ok) setSaleForm({ product_id: '', quantity: '1', unit_price: '', customer_name: '', sale_date: new Date().toISOString().slice(0, 10), notes: '' })
  }

  async function handleProjectSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const ok = await submitModuleRequest(`${API}/projects/`, 'POST', { ...projectForm, start_date: projectForm.start_date || null, due_date: projectForm.due_date || null })
    if (ok) setProjectForm({ name: '', description: '', status: 'Planning', start_date: '', due_date: '', budget: '0' })
  }

  // FILTERS AND CALCULATIONS

  const filteredEmployees = employees.filter(employee => {
    const searchMatch = [
      employee.full_name,
      employee.employee_id,
      employee.department,
      employee.designation,
      employee.email,
    ].some(value =>
      (value || '').toLowerCase().includes(employeeSearch.toLowerCase())
    )

    const departmentMatch =
      departmentFilter === 'All' || employee.department === departmentFilter

    const statusMatch =
      employeeStatusFilter === 'All' || employee.status === employeeStatusFilter

    return searchMatch && departmentMatch && statusMatch
  })

  const filteredDocuments = documents.filter(document =>
    [
      document.employee_name,
      document.employee_id,
      document.document_name,
      document.document_type,
      document.status,
    ].some(value =>
      (value || '').toLowerCase().includes(complianceSearch.toLowerCase())
    )
  )

  const today = new Date().toISOString().slice(0, 10)
  const todayAttendance = attendance.filter(record => record.date === today)

  const todayPresent = todayAttendance.filter(
    record => record.status === 'Present'
  ).length

  const todayAbsent = todayAttendance.filter(
    record => record.status === 'Absent'
  ).length

  const attendanceTotal = todayPresent + todayAbsent

  const attendancePercentage = attendanceTotal > 0
    ? Math.round((todayPresent / attendanceTotal) * 100)
    : 0

  const currentMonth = new Date().getMonth() + 1
  const currentYear = new Date().getFullYear()

  const monthlyPayroll = payroll.filter(record =>
    record.month === currentMonth && record.year === currentYear
  )

  const monthlyExpenditure = monthlyPayroll.reduce(
    (total, record) => total + Number(record.net_salary || 0),
    0
  )

  const paidPayroll = payroll.filter(record => record.status === 'Paid')
  const pendingPayroll = payroll.filter(record => record.status === 'Pending')

  const paidAmount = paidPayroll.reduce(
    (total, record) => total + Number(record.net_salary || 0),
    0
  )

  const pendingAmount = pendingPayroll.reduce(
    (total, record) => total + Number(record.net_salary || 0),
    0
  )

  const payrollTotal = paidAmount + pendingAmount

  const paidPercentage = payrollTotal > 0
    ? (paidAmount / payrollTotal) * 100
    : 0

  const pendingPercentage = payrollTotal > 0
    ? (pendingAmount / payrollTotal) * 100
    : 0

  const recentAttendance = [...attendance]
    .sort((a, b) => b.date.localeCompare(a.date))
    .slice(0, 5)

  const departments = [
    ...new Set(employees.map(employee => employee.department).filter(Boolean))
  ]

  const activeEmployees = employees.filter(
    employee => employee.status === 'Active'
  )

  // Use local calendar dates for notification expiry checks.
  // Comparing YYYY-MM-DD strings avoids timezone shifts from parsing date-only values.
  const notificationToday = [
    new Date().getFullYear(),
    String(new Date().getMonth() + 1).padStart(2, '0'),
    String(new Date().getDate()).padStart(2, '0'),
  ].join('-')

  function getDocumentExpiryStatus(document: ComplianceDocument): 'Expired' | 'Expiring Soon' | null {
    if (!document.expiry_date) return null

    const expiryDate = document.expiry_date.slice(0, 10)

    if (expiryDate < notificationToday) {
      return 'Expired'
    }

    const todayDate = new Date(
      Number(notificationToday.slice(0, 4)),
      Number(notificationToday.slice(5, 7)) - 1,
      Number(notificationToday.slice(8, 10))
    )
    const expiry = new Date(
      Number(expiryDate.slice(0, 4)),
      Number(expiryDate.slice(5, 7)) - 1,
      Number(expiryDate.slice(8, 10))
    )
    const daysUntilExpiry = Math.round(
      (expiry.getTime() - todayDate.getTime()) / (1000 * 60 * 60 * 24)
    )

    return daysUntilExpiry <= 30 ? 'Expiring Soon' : null
  }

  // Notifications are generated from live workforce records; read status is saved locally.
  // Expiry alerts are recalculated from expiry_date so stale backend status cannot
  // label an already-expired document as "expiring soon".
  const notificationItems: NotificationItem[] = [
    ...todayAttendance
      .filter(record => record.status === 'Absent')
      .map(record => ({
        id: `attendance-absent-${record.id}`,
        title: 'Employee marked absent',
        message: `${record.employee_name} was marked absent today.`,
        page: 'Attendance' as Page,
        level: 'danger' as const,
      })),
    ...leaves
      .filter(leave => leave.status === 'Pending')
      .map(leave => ({
        id: `leave-pending-${leave.id}`,
        title: 'Leave request needs review',
        message: `${leave.employee_name} . ${leave.leave_type} leave (${leave.start_date} to ${leave.end_date}).`,
        page: 'Leave' as Page,
        level: 'warning' as const,
      })),
    ...pendingPayroll.map(record => ({
      id: `payroll-pending-${record.id}`,
      title: 'Payroll payment pending',
      message: `${record.employee_name} . ${new Date(record.year, record.month - 1).toLocaleString('en-IN', { month: 'long', year: 'numeric' })} . ${money(record.net_salary)}.`,
      page: 'Payroll' as Page,
      level: 'warning' as const,
    })),
    ...documents
      .map(document => ({
        document,
        expiryStatus: getDocumentExpiryStatus(document),
      }))
      .filter(item => item.expiryStatus !== null)
      .map(({ document, expiryStatus }) => ({
        id: `compliance-${document.id}`,
        title: expiryStatus === 'Expired' ? 'Document has expired' : 'Document expiring soon',
        message: `${document.employee_name} . ${document.document_name}${document.expiry_date ? ` . Expiry: ${document.expiry_date}` : ''}.`,
        page: 'Compliance' as Page,
        level: expiryStatus === 'Expired' ? 'danger' as const : 'warning' as const,
      })),
  ]

  const unreadNotificationCount = notificationItems.filter(
    item => !readNotificationIds.includes(item.id)
  ).length

  // Keep a durable snapshot of every alert so it remains visible in history
  // even after the underlying record is resolved or removed.
  useEffect(() => {
    if (notificationItems.length === 0) return

    setNotificationHistory(current => {
      const existing = new Map<string, NotificationItem>(current.map(item => [item.id, item]))
      const now = new Date().toISOString()
      for (const item of notificationItems) {
        const previous = existing.get(item.id)
        existing.set(item.id, { ...item, savedAt: previous?.savedAt || now })
      }
      const next = Array.from(existing.values())
      if (JSON.stringify(next) !== JSON.stringify(current)) {
        try {
          localStorage.setItem('workguard_notification_history', JSON.stringify(next))
        } catch (error) {
          console.warn('Unable to save notification history:', error)
        }
        return next
      }
      return current
    })
  }, [notificationItems])

  useEffect(() => {
    try {
      localStorage.setItem('workguard_notification_history', JSON.stringify(notificationHistory))
    } catch (error) {
      console.warn('Unable to save notification history:', error)
    }
  }, [notificationHistory])

  const sortedNotificationHistory = [...notificationHistory].sort(
    (a, b) => (b.savedAt || '').localeCompare(a.savedAt || '')
  )

  const filteredNotificationHistory = sortedNotificationHistory.filter(notification => {
    const isRead = readNotificationIds.includes(notification.id)
    const statusMatch =
      notificationStatusFilter === 'All' ||
      (notificationStatusFilter === 'Read' && isRead) ||
      (notificationStatusFilter === 'Unread' && !isRead)
    const categoryMatch =
      notificationCategoryFilter === 'All' ||
      notification.page === notificationCategoryFilter
    const searchText = `${notification.title} ${notification.message}`.toLowerCase()
    const searchMatch = searchText.includes(notificationSearch.trim().toLowerCase())
    return statusMatch && categoryMatch && searchMatch
  })

  function markAllHistoryRead() {
    setReadNotificationIds(current => [
      ...new Set([...current, ...notificationHistory.map(item => item.id)])
    ])
  }

  function markNotificationRead(notificationId: string) {
    setReadNotificationIds(current =>
      current.includes(notificationId) ? current : [...current, notificationId]
    )
  }

  function markAllNotificationsRead() {
    setReadNotificationIds(current => [
      ...new Set([...current, ...notificationItems.map(item => item.id)])
    ])
  }

  function openNotification(notification: NotificationItem) {
    markNotificationRead(notification.id)
    setPage(notification.page)
    setShowNotifications(false)
  }

  const navigation: { name: Page; icon: typeof LayoutDashboard }[] = [
    { name: 'Dashboard', icon: LayoutDashboard },
    { name: 'HR Analytics', icon: BarChart3 },
    { name: 'Employees', icon: Users },
    { name: 'Attendance', icon: CalendarCheck },
    { name: 'Leave', icon: CalendarCheck },
    { name: 'Payroll', icon: Wallet },
    { name: 'Compliance', icon: FileCheck },
    { name: 'Notification History', icon: Bell },
    { name: 'Reports', icon: FileSpreadsheet },
    { name: 'Record-Risk Detection', icon: AlertTriangle },
    { name: 'AI Workforce Assistant', icon: Bot },
    { name: 'Workflow Builder', icon: Workflow },
    { name: 'Team Management', icon: Users },
    ...(enabledModules.includes('inventory') ? [{ name: 'Inventory' as Page, icon: Package }] : []),
    ...(enabledModules.includes('sales') ? [{ name: 'Sales' as Page, icon: ShoppingCart }] : []),
    ...(enabledModules.includes('projects') ? [{ name: 'Projects' as Page, icon: Briefcase }] : []),
    { name: 'Workspace Settings', icon: FileCheck },
    { name: 'Employee Portal', icon: LayoutDashboard },
  ]

  const cardStyle = 'bg-white rounded-xl border border-gray-200 p-5 shadow-sm'

  const inputStyle =
    'w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100'

  const primaryButton =
    'inline-flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50'

  const secondaryButton =
    'inline-flex items-center justify-center gap-2 rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-50'

  function statusClass(status: string) {
    if (['Active', 'Present', 'Paid', 'Valid'].includes(status)) {
      return 'bg-green-100 text-green-700'
    }

    if (['Expiring Soon', 'Pending', 'Half Day', 'On Leave', 'Leave'].includes(status)) {
      return 'bg-yellow-100 text-yellow-700'
    }

    if (['Expired', 'Absent', 'Inactive'].includes(status)) {
      return 'bg-red-100 text-red-700'
    }

    return 'bg-gray-100 text-gray-700'
  }

  function Status({ value }: { value: string }) {
    return (
      <span className={`rounded-full px-3 py-1 text-xs font-semibold ${statusClass(value)}`}>
        {value}
      </span>
    )
  }

  function SummaryCard({ title, value, subtitle, icon: Icon, color }: {
    title: string
    value: string | number
    subtitle: string
    icon: typeof Users
    color: string
  }) {
    return (
      <div className={cardStyle}>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-gray-500">{title}</p>
            <h3 className="mt-2 text-2xl font-bold text-gray-900">{value}</h3>
            <p className="mt-1 text-xs text-gray-500">{subtitle}</p>
          </div>
          <div className={`rounded-xl p-3 ${color}`}>
            <Icon size={23} />
          </div>
        </div>
      </div>
    )
  }

  // Do not render company navigation or dashboard content until the role is known.
  if (!userRole) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gray-50 p-6">
        <div className="w-full max-w-md rounded-2xl border border-gray-200 bg-white p-8 text-center shadow-sm">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-blue-600 text-white">
            <CheckCircle size={26} />
          </div>
          <h1 className="text-xl font-bold text-gray-900">WorkGuard AI</h1>
          {loading ? (
            <p className="mt-3 text-sm text-gray-500">Verifying your account and loading your workspaceâ€¦</p>
          ) : (
            <>
              <p className="mt-3 text-sm text-red-600">{loadError || 'Your account workspace could not be loaded.'}</p>
              <button type="button" onClick={() => void loadData()} className="mt-5 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700">Try again</button>
            </>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 text-gray-800">
      <div className="flex min-h-screen">

        {/* SIDEBAR */}
        <aside className={`fixed inset-y-0 left-0 z-40 w-64 transform bg-white shadow-sm transition-transform lg:static lg:translate-x-0 ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}`}>
          <div className="flex h-20 items-center gap-3 border-b px-6">
            <div className="rounded-xl bg-blue-600 p-2 text-white">
              <CheckCircle size={24} />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">WorkGuard AI</h1>
              <p className="text-xs text-gray-500">Workforce Management</p>
            </div>
          </div>

          <div className="px-4 py-6">
            <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-gray-400">
              Workspace
            </p>

            <nav className="space-y-1">
              {navigation.filter(item => {
                if (userRole === 'Employee') return item.name === 'Employee Portal'
                if (item.name === 'Employee Portal') return false
                if (item.name === 'Team Management' && !canAccessTeamManagement) return false
                if (item.name === 'Workspace Settings' && userRole !== 'Admin') return false
                if (userRole === 'HR Manager' && ['AI Workforce Assistant', 'Workflow Builder', 'Record-Risk Detection'].includes(item.name)) return false
                return true
              }).map(item => {
                const Icon = item.icon

                return (
                  <button
                    key={item.name}
                    onClick={() => {
                      setPage(item.name)
                      setSidebarOpen(false)
                    }}
                    className={`flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition ${page === item.name ? 'bg-blue-50 text-blue-700' : 'text-gray-600 hover:bg-gray-100'}`}
                  >
                    <Icon size={19} />
                    {item.name}
                  </button>
                )
              })}
            </nav>
          </div>

          <div className="absolute bottom-0 w-full border-t p-5">
            <p className="text-xs text-gray-500">WorkGuard AI</p>
            <p className="mt-1 text-sm font-medium text-gray-700">
              Workforce Workspace
            </p>
          </div>
        </aside>

        {/* MAIN CONTENT */}
        <main className="min-w-0 flex-1">
          <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b bg-white px-5 md:px-8">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setSidebarOpen(!sidebarOpen)}
                className="rounded-lg p-2 hover:bg-gray-100 lg:hidden"
              >
                <Menu size={22} />
              </button>

              <div>
                <h2 className="text-xl font-bold text-gray-900">{page}</h2>
                <p className="hidden text-xs text-gray-500 sm:block">
                  Manage your organization in one place
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={loadData}
                disabled={loading}
                className="rounded-lg p-2 text-gray-500 hover:bg-gray-100"
                title="Refresh data"
              >
                <RefreshCw
                  size={19}
                  className={loading ? 'animate-spin' : ''}
                />
              </button>

              <div className="relative">
                <button
                  type="button"
                  onClick={() => setShowNotifications(current => !current)}
                  className="relative rounded-lg p-2 text-gray-500 hover:bg-gray-100"
                  title="Notifications"
                  aria-label={`Notifications${unreadNotificationCount ? `, ${unreadNotificationCount} unread` : ''}`}
                >
                  <Bell size={20} />
                  {unreadNotificationCount > 0 && (
                    <span className="absolute -right-0.5 -top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white">
                      {unreadNotificationCount > 9 ? '9+' : unreadNotificationCount}
                    </span>
                  )}
                </button>

                {showNotifications && (
                  <div className="absolute right-0 top-12 z-50 w-[min(24rem,calc(100vw-2rem))] overflow-hidden rounded-xl border border-gray-200 bg-white shadow-xl">
                    <div className="flex items-center justify-between border-b px-4 py-3">
                      <div>
                        <h3 className="font-semibold text-gray-900">Notifications</h3>
                        <p className="text-xs text-gray-500">
                          {unreadNotificationCount} unread . {notificationItems.length} total
                        </p>
                      </div>
                      {unreadNotificationCount > 0 && (
                        <button
                          type="button"
                          onClick={markAllNotificationsRead}
                          className="text-xs font-semibold text-blue-600 hover:underline"
                        >
                          Mark all read
                        </button>
                      )}
                    </div>

                    <div className="max-h-96 overflow-y-auto">
                      {notificationItems.length === 0 ? (
                        <div className="px-5 py-10 text-center">
                          <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-green-50 text-green-600">
                            <CheckCircle size={22} />
                          </div>
                          <p className="text-sm font-semibold text-gray-800">You're all caught up</p>
                          <p className="mt-1 text-xs text-gray-500">No attendance, leave, payroll or compliance alerts right now.</p>
                        </div>
                      ) : (
                        notificationItems.map(notification => {
                          const isRead = readNotificationIds.includes(notification.id)
                          const tone = notification.level === 'danger'
                            ? 'border-l-red-500'
                            : notification.level === 'warning'
                              ? 'border-l-amber-500'
                              : 'border-l-blue-500'

                          return (
                            <button
                              type="button"
                              key={notification.id}
                              onClick={() => openNotification(notification)}
                              className={`flex w-full items-start gap-3 border-b border-l-4 px-4 py-3 text-left transition hover:bg-gray-50 ${tone} ${isRead ? 'bg-white' : 'bg-blue-50/50'}`}
                            >
                              <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${isRead ? 'bg-gray-300' : 'bg-blue-600'}`} />
                              <span className="min-w-0 flex-1">
                                <span className={`block text-sm ${isRead ? 'font-medium text-gray-700' : 'font-semibold text-gray-900'}`}>
                                  {notification.title}
                                </span>
                                <span className="mt-1 block text-xs leading-5 text-gray-500">
                                  {notification.message}
                                </span>
                                <span className="mt-1 block text-[11px] font-semibold text-blue-600">
                                  Open {notification.page}
                                </span>
                              </span>
                            </button>
                          )
                        })
                      )}
                    </div>
                  </div>
                )}
              </div>

              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-100 text-sm font-bold text-blue-700">
                A
              </div>
            </div>
          </header>

          <div className="p-5 md:p-8">

            {/* EMPLOYEE SELF-SERVICE PORTAL */}
            {page === 'Employee Portal' && userRole === 'Employee' && (
              <div className="space-y-6">
                <div>
                  <h1 className="text-2xl font-bold text-gray-900">Welcome, {currentUser?.employee?.full_name || currentUser?.user?.name || 'Employee'}</h1>
                  <p className="mt-1 text-sm text-gray-500">Your personal WorkGuard workspace.</p>
                </div>
                <section className={`${cardStyle} grid gap-4 md:grid-cols-2`}>
                  <div><p className="text-xs uppercase tracking-wide text-gray-500">Employee ID</p><p className="mt-1 font-semibold">{currentUser?.employee?.employee_id || '-'}</p></div>
                  <div><p className="text-xs uppercase tracking-wide text-gray-500">Department</p><p className="mt-1 font-semibold">{currentUser?.employee?.department || '-'}</p></div>
                  <div><p className="text-xs uppercase tracking-wide text-gray-500">Designation</p><p className="mt-1 font-semibold">{currentUser?.employee?.designation || '-'}</p></div>
                  <div><p className="text-xs uppercase tracking-wide text-gray-500">Email</p><p className="mt-1 font-semibold">{currentUser?.employee?.email || currentUser?.user?.email || '-'}</p></div>
                  <div><p className="text-xs uppercase tracking-wide text-gray-500">Joining Date</p><p className="mt-1 font-semibold">{currentUser?.employee?.joining_date || '-'}</p></div>
                  <div><p className="text-xs uppercase tracking-wide text-gray-500">Employment Status</p><div className="mt-1"><Status value={currentUser?.employee?.status || 'Active'} /></div></div>
                </section>
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <SummaryCard title="Attendance Records" value={attendance.length} subtitle="Your attendance history" icon={CalendarCheck} color="bg-blue-100 text-blue-700" />
                  <SummaryCard title="Payslips" value={payroll.length} subtitle="Your payroll records" icon={Wallet} color="bg-green-100 text-green-700" />
                  <SummaryCard title="My Documents" value={documents.length} subtitle="Your compliance documents" icon={FileCheck} color="bg-purple-100 text-purple-700" />
                  <SummaryCard title="Leave Requests" value={leaves.length} subtitle="Your submitted requests" icon={Clock} color="bg-yellow-100 text-yellow-700" />
                </div>
                <section className={cardStyle}>
                  <div className="mb-4 flex items-center justify-between"><h2 className="font-semibold">My Leave Requests</h2><button className={primaryButton} onClick={() => { setLeaveForm({ ...initialLeaveForm, employee_id: String(currentUser?.employee?.id || employees[0]?.id || '') }); setShowLeaveModal(true) }}><Plus size={16}/> Apply for Leave</button></div>
                  <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="border-b bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="p-3">Type</th><th className="p-3">From</th><th className="p-3">To</th><th className="p-3">Days</th><th className="p-3">Status</th></tr></thead><tbody className="divide-y">{leaves.map(item => <tr key={item.id}><td className="p-3">{item.leave_type}</td><td className="p-3">{item.start_date}</td><td className="p-3">{item.end_date}</td><td className="p-3">{item.total_days}</td><td className="p-3"><Status value={item.status}/></td></tr>)}{leaves.length === 0 && <tr><td colSpan={5} className="p-6 text-center text-gray-500">No leave requests yet.</td></tr>}</tbody></table></div>
                </section>
                <section className={cardStyle}>
                  <h2 className="mb-4 font-semibold">My Attendance</h2>
                  <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="border-b bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="p-3">Date</th><th className="p-3">Check In</th><th className="p-3">Check Out</th><th className="p-3">Status</th></tr></thead><tbody className="divide-y">{attendance.map(item => <tr key={item.id}><td className="p-3">{item.date}</td><td className="p-3">{item.check_in || '-'}</td><td className="p-3">{item.check_out || '-'}</td><td className="p-3"><Status value={item.status}/></td></tr>)}{attendance.length === 0 && <tr><td colSpan={4} className="p-6 text-center text-gray-500">No attendance records yet.</td></tr>}</tbody></table></div>
                </section>
                <section className={cardStyle}>
                  <h2 className="mb-4 font-semibold">My Payslips</h2>
                  <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="border-b bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="p-3">Period</th><th className="p-3">Net Salary</th><th className="p-3">Status</th><th className="p-3">Payslip</th></tr></thead><tbody className="divide-y">{payroll.map(item => <tr key={item.id}><td className="p-3">{item.month}/{item.year}</td><td className="p-3">{money(item.net_salary)}</td><td className="p-3"><Status value={item.status}/></td><td className="p-3"><button type="button" onClick={() => downloadSalarySlip(item)} className="inline-flex items-center gap-2 text-sm font-semibold text-blue-600 hover:text-blue-800"><Download size={15}/> Download</button></td></tr>)}{payroll.length === 0 && <tr><td colSpan={4} className="p-6 text-center text-gray-500">No payslips available yet.</td></tr>}</tbody></table></div>
                </section>
                <section className={cardStyle}>
                  <h2 className="mb-4 font-semibold">My Compliance Documents</h2>
                  <div className="space-y-3">{documents.map(doc => <div key={doc.id} className="flex flex-wrap items-center justify-between gap-3 border-b pb-3"><div><p className="font-medium">{doc.document_name || doc.document_type}</p><p className="text-xs text-gray-500">{doc.document_type} . Expires {doc.expiry_date || 'Not specified'}</p></div><Status value={doc.status}/></div>)}{documents.length === 0 && <p className="text-sm text-gray-500">No documents available.</p>}</div>
                </section>
              </div>
            )}

            {page === 'Inventory' && (
              <div className="space-y-6">
                <div><h1 className="text-2xl font-bold text-gray-900">Inventory</h1><p className="mt-1 text-sm text-gray-500">Manage products, stock quantities and reorder levels.</p></div>
                {moduleMessage && <p className="rounded-lg bg-green-50 p-3 text-sm text-green-700">{moduleMessage}</p>}
                {moduleError && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{moduleError}</p>}
                <form onSubmit={handleProductSubmit} className={`${cardStyle} grid gap-3 md:grid-cols-3`}>
                  <input required className={inputStyle} placeholder="Product name" value={productForm.name} onChange={e => setProductForm(v => ({ ...v, name: e.target.value }))}/>
                  <input required className={inputStyle} placeholder="SKU" value={productForm.sku} onChange={e => setProductForm(v => ({ ...v, sku: e.target.value }))}/>
                  <input className={inputStyle} placeholder="Description" value={productForm.description} onChange={e => setProductForm(v => ({ ...v, description: e.target.value }))}/>
                  <input required type="number" min="0" className={inputStyle} placeholder="Quantity" value={productForm.quantity} onChange={e => setProductForm(v => ({ ...v, quantity: e.target.value }))}/>
                  <input required type="number" min="0" step="0.01" className={inputStyle} placeholder="Unit price (₹)" value={productForm.unit_price} onChange={e => setProductForm(v => ({ ...v, unit_price: e.target.value }))}/>
                  <input required type="number" min="0" className={inputStyle} placeholder="Reorder level" value={productForm.reorder_level} onChange={e => setProductForm(v => ({ ...v, reorder_level: e.target.value }))}/>
                  <div className="md:col-span-3"><button className={primaryButton}><Plus size={16}/> Add Product</button></div>
                </form>
                <section className={cardStyle}><div className="mb-4 flex justify-between"><h2 className="font-semibold">Product Stock</h2><span className="text-sm text-gray-500">{products.length} products</span></div><div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="border-b bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="p-3">Product</th><th className="p-3">SKU</th><th className="p-3">Quantity</th><th className="p-3">Unit Price</th><th className="p-3">Stock Status</th><th className="p-3">Adjust</th></tr></thead><tbody className="divide-y">{products.map(p => <tr key={p.id}><td className="p-3 font-medium">{p.name}</td><td className="p-3">{p.sku}</td><td className="p-3">{p.quantity}</td><td className="p-3">{money(p.unit_price)}</td><td className="p-3"><Status value={p.low_stock ? 'Low Stock' : 'In Stock'}/></td><td className="p-3"><button className="text-blue-600" onClick={async () => { const raw = window.prompt('Enter stock adjustment (e.g. 5 or -2):'); if (raw === null) return; const change = Number(raw); if (!Number.isInteger(change) || change === 0) { alert('Enter a non-zero whole number.'); return }; await submitModuleRequest(`${API}/inventory/${p.id}/adjust-stock/`, 'POST', { change }) }}>Adjust</button></td></tr>)}{products.length === 0 && <tr><td colSpan={6} className="p-6 text-center text-gray-500">No products added yet.</td></tr>}</tbody></table></div></section>
              </div>
            )}

            {page === 'Sales' && (
              <div className="space-y-6">
                <div><h1 className="text-2xl font-bold text-gray-900">Sales</h1><p className="mt-1 text-sm text-gray-500">Record sales and automatically deduct sold quantities from inventory.</p></div>
                {moduleMessage && <p className="rounded-lg bg-green-50 p-3 text-sm text-green-700">{moduleMessage}</p>}{moduleError && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{moduleError}</p>}
                <form onSubmit={handleSaleSubmit} className={`${cardStyle} grid gap-3 md:grid-cols-3`}>
                  <select required className={inputStyle} value={saleForm.product_id} onChange={e => { const p = products.find(item => String(item.id) === e.target.value); setSaleForm(v => ({ ...v, product_id: e.target.value, unit_price: p?.unit_price || '' })) }}><option value="">Select product</option>{products.map(p => <option key={p.id} value={p.id}>{p.name} — {p.quantity} in stock</option>)}</select>
                  <input required type="number" min="1" className={inputStyle} placeholder="Quantity" value={saleForm.quantity} onChange={e => setSaleForm(v => ({ ...v, quantity: e.target.value }))}/>
                  <input required type="number" min="0" step="0.01" className={inputStyle} placeholder="Unit price" value={saleForm.unit_price} onChange={e => setSaleForm(v => ({ ...v, unit_price: e.target.value }))}/>
                  <input className={inputStyle} placeholder="Customer name" value={saleForm.customer_name} onChange={e => setSaleForm(v => ({ ...v, customer_name: e.target.value }))}/>
                  <input required type="date" className={inputStyle} value={saleForm.sale_date} onChange={e => setSaleForm(v => ({ ...v, sale_date: e.target.value }))}/>
                  <input className={inputStyle} placeholder="Notes" value={saleForm.notes} onChange={e => setSaleForm(v => ({ ...v, notes: e.target.value }))}/>
                  <div className="md:col-span-3"><button disabled={!products.length} className={primaryButton}><Plus size={16}/> Record Sale</button></div>
                </form>
                <section className={cardStyle}><h2 className="mb-4 font-semibold">Sales Records</h2><div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="border-b bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="p-3">Date</th><th className="p-3">Product</th><th className="p-3">Customer</th><th className="p-3">Qty</th><th className="p-3">Total</th></tr></thead><tbody className="divide-y">{salesRecords.map(s => <tr key={s.id}><td className="p-3">{s.sale_date}</td><td className="p-3">{s.product_name}</td><td className="p-3">{s.customer_name || '-'}</td><td className="p-3">{s.quantity}</td><td className="p-3 font-medium">{money(s.total_amount)}</td></tr>)}{salesRecords.length === 0 && <tr><td colSpan={5} className="p-6 text-center text-gray-500">No sales recorded yet.</td></tr>}</tbody></table></div></section>
              </div>
            )}

            {page === 'Projects' && (
              <div className="space-y-6">
                <div><h1 className="text-2xl font-bold text-gray-900">Projects</h1><p className="mt-1 text-sm text-gray-500">Plan projects, track status, dates and budgets.</p></div>
                {moduleMessage && <p className="rounded-lg bg-green-50 p-3 text-sm text-green-700">{moduleMessage}</p>}{moduleError && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{moduleError}</p>}
                <form onSubmit={handleProjectSubmit} className={`${cardStyle} grid gap-3 md:grid-cols-2`}>
                  <input required className={inputStyle} placeholder="Project name" value={projectForm.name} onChange={e => setProjectForm(v => ({ ...v, name: e.target.value }))}/>
                  <select className={inputStyle} value={projectForm.status} onChange={e => setProjectForm(v => ({ ...v, status: e.target.value }))}><option>Planning</option><option>Active</option><option>On Hold</option><option>Completed</option></select>
                  <input type="date" className={inputStyle} value={projectForm.start_date} onChange={e => setProjectForm(v => ({ ...v, start_date: e.target.value }))}/><input type="date" className={inputStyle} value={projectForm.due_date} onChange={e => setProjectForm(v => ({ ...v, due_date: e.target.value }))}/>
                  <input type="number" min="0" step="0.01" className={inputStyle} placeholder="Budget (₹)" value={projectForm.budget} onChange={e => setProjectForm(v => ({ ...v, budget: e.target.value }))}/>
                  <textarea className={inputStyle} placeholder="Project description" value={projectForm.description} onChange={e => setProjectForm(v => ({ ...v, description: e.target.value }))}/>
                  <div className="md:col-span-2"><button className={primaryButton}><Plus size={16}/> Create Project</button></div>
                </form>
                <div className="grid gap-4 md:grid-cols-2">{projects.map(project => <section key={project.id} className={cardStyle}><div className="flex items-start justify-between gap-3"><h2 className="font-semibold">{project.name}</h2><Status value={project.status}/></div><p className="mt-2 text-sm text-gray-500">{project.description || 'No description provided.'}</p><div className="mt-4 grid grid-cols-2 gap-3 text-sm"><div><p className="text-gray-400">Due date</p><p>{project.due_date || 'Not set'}</p></div><div><p className="text-gray-400">Budget</p><p>{money(project.budget)}</p></div><div><p className="text-gray-400">Owner</p><p>{project.owner_name || 'Unassigned'}</p></div><div><p className="text-gray-400">Start date</p><p>{project.start_date || 'Not set'}</p></div></div></section>)}{projects.length === 0 && <p className="text-sm text-gray-500">No projects created yet.</p>}</div>
              </div>
            )}

            {page === 'Workspace Settings' && userRole === 'Admin' && (
              <div className="mx-auto max-w-3xl space-y-6">
                <div>
                  <h1 className="text-2xl font-bold text-gray-900">Workspace Settings</h1>
                  <p className="mt-1 text-sm text-gray-500">Configure your company workspace and business modules.</p>
                </div>
                <form onSubmit={saveWorkspaceSettings} className={`${cardStyle} space-y-5`}>
                  <div>
                    <label className="mb-1.5 block text-sm font-medium">Workspace name</label>
                    <input required maxLength={150} className={inputStyle} value={workspaceName} onChange={event => setWorkspaceName(event.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-sm font-medium">Business type</label>
                    <select className={inputStyle} value={businessType} onChange={event => setBusinessType(event.target.value)}>
                      <option value="general">General Business</option>
                      <option value="retail">Retail Shop</option>
                      <option value="restaurant">Restaurant / Cafe</option>
                      <option value="boutique">Boutique</option>
                      <option value="services">IT / Professional Services</option>
                      <option value="manufacturing">Manufacturing</option>
                    </select>
                  </div>
                  <div>
                    <h2 className="mb-3 text-sm font-semibold">Enabled modules</h2>
                    <div className="grid gap-3 sm:grid-cols-2">
                      {[
                        { key: 'hr', label: 'HR & Workforce', detail: 'Employees, attendance, leave, payroll and compliance.' },
                        { key: 'inventory', label: 'Inventory', detail: 'Products, stock levels and stock tracking.' },
                        { key: 'sales', label: 'Sales', detail: 'Sales records and revenue tracking.' },
                        { key: 'projects', label: 'Projects', detail: 'Project planning and progress tracking.' },
                      ].map(module => (
                        <label key={module.key} className="flex gap-3 rounded-lg border border-gray-200 p-4">
                          <input
                            type="checkbox"
                            className="mt-1"
                            checked={enabledModules.includes(module.key)}
                            disabled={module.key === 'hr'}
                            onChange={event => setEnabledModules(current => event.target.checked ? [...current, module.key] : current.filter(item => item !== module.key))}
                          />
                          <span><span className="block text-sm font-medium">{module.label}{module.key === 'hr' ? ' (Required)' : ''}</span><span className="mt-1 block text-xs text-gray-500">{module.detail}</span></span>
                        </label>
                      ))}
                    </div>
                  </div>
                  {workspaceMessage && <p className="text-sm text-green-700">{workspaceMessage}</p>}
                  {workspaceError && <p role="alert" className="text-sm text-red-600">{workspaceError}</p>}
                  <div className="flex justify-end"><button disabled={saving} className={primaryButton}>{saving ? 'Saving...' : 'Save Workspace Settings'}</button></div>
                </form>
              </div>
            )}

            {/* DASHBOARD */}
            {page === 'Dashboard' && (
              <div className="space-y-6">
                <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h1 className="text-2xl font-bold text-gray-900">
                      Welcome back!
                    </h1>
                    <p className="mt-1 text-sm text-gray-500">
                      Here's your workforce overview for today.
                    </p>
                  </div>

                  <div className="rounded-xl border bg-white px-4 py-2 text-sm text-gray-500">
                    <span className="font-semibold text-gray-800">
                      {new Date().toLocaleDateString('en-IN', {
                        weekday: 'long',
                        day: 'numeric',
                        month: 'long',
                        year: 'numeric',
                      })}
                    </span>
                  </div>
                </div>

                <div className="flex flex-wrap gap-3">
                  <button
                    onClick={() => {
                      setPage('Employees')
                      setEditingEmployee(null)
                      setEmployeeForm(initialEmployeeForm)
                      setShowEmployeeModal(true)
                    }}
                    className={primaryButton}
                  >
                    <Plus size={17} /> Add Employee
                  </button>

                  <button
                    onClick={() => {
                      setPage('Attendance')
                      setAttendanceForm(initialAttendanceForm)
                      setShowAttendanceModal(true)
                    }}
                    className={secondaryButton}
                  >
                    <CalendarCheck size={17} /> Mark Attendance
                  </button>

                  <button
                    onClick={() => {
                      setPage('Payroll')
                      setEditingPayroll(null)
                      setPayrollForm(initialPayrollForm)
                      setShowPayrollModal(true)
                    }}
                    className={secondaryButton}
                  >
                    <Wallet size={17} /> Create Payroll
                  </button>

                  <button
                    onClick={() => {
                      setPage('Compliance')
                      setComplianceForm(initialComplianceForm)
                      setShowComplianceModal(true)
                    }}
                    className={secondaryButton}
                  >
                    <Upload size={17} /> Upload Document
                  </button>
                </div>

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <SummaryCard
                    title="Total Employees"
                    value={employees.length}
                    subtitle={`${activeEmployees.length} active employees`}
                    icon={Users}
                    color="bg-blue-100 text-blue-700"
                  />

                  <SummaryCard
                    title="Attendance Rate"
                    value={`${attendancePercentage}%`}
                    subtitle={`${todayPresent} present . ${todayAbsent} absent`}
                    icon={CalendarCheck}
                    color="bg-green-100 text-green-700"
                  />

                  <SummaryCard
                    title="Monthly Payroll"
                    value={money(monthlyExpenditure)}
                    subtitle={`${monthlyPayroll.length} payroll records this month`}
                    icon={Wallet}
                    color="bg-purple-100 text-purple-700"
                  />

                  <SummaryCard
                    title="Pending Payroll"
                    value={pendingPayroll.length}
                    subtitle={`${money(pendingAmount)} awaiting payment`}
                    icon={Clock}
                    color="bg-orange-100 text-orange-700"
                  />
                </div>

                <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
                  <section className={`${cardStyle} p-6`}>
                    <div className="mb-6 flex items-center justify-between">
                      <div>
                        <h2 className="text-lg font-bold text-gray-900">
                          Attendance Overview
                        </h2>
                        <p className="mt-1 text-sm text-gray-500">
                          Today's employee attendance
                        </p>
                      </div>

                      <button
                        onClick={() => setPage('Attendance')}
                        className="text-sm font-semibold text-blue-600 hover:underline"
                      >
                        View all
                      </button>
                    </div>

                    <div className="mb-6 flex items-center gap-6">
                      <div
                        className="flex h-28 w-28 shrink-0 items-center justify-center rounded-full"
                        style={{
                          background: `conic-gradient(#16a34a ${attendancePercentage}%, #e5e7eb ${attendancePercentage}% 100%)`,
                        }}
                      >
                        <div className="flex h-20 w-20 flex-col items-center justify-center rounded-full bg-white">
                          <span className="text-2xl font-bold">
                            {attendancePercentage}%
                          </span>
                          <span className="text-xs text-gray-400">Present</span>
                        </div>
                      </div>

                      <div className="flex-1 space-y-4">
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">Present</span>
                          <b>{todayPresent}</b>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">Absent</span>
                          <b>{todayAbsent}</b>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-sm text-gray-600">Total marked</span>
                          <b>{attendanceTotal}</b>
                        </div>
                      </div>
                    </div>

                    <div className="h-2.5 overflow-hidden rounded-full bg-gray-100">
                      <div
                        className="h-full rounded-full bg-green-500"
                        style={{ width: `${attendancePercentage}%` }}
                      />
                    </div>

                    {attendanceTotal === 0 && (
                      <p className="mt-3 text-xs text-gray-400">
                        No attendance records have been marked today.
                      </p>
                    )}
                  </section>

                  <section className={`${cardStyle} p-6`}>
                    <div className="mb-6 flex items-center justify-between">
                      <div>
                        <h2 className="text-lg font-bold text-gray-900">
                          Payroll Overview
                        </h2>
                        <p className="mt-1 text-sm text-gray-500">
                          Payment status across all payroll records
                        </p>
                      </div>

                      <button
                        onClick={() => setPage('Payroll')}
                        className="text-sm font-semibold text-blue-600 hover:underline"
                      >
                        View all
                      </button>
                    </div>

                    <p className="text-sm text-gray-500">Total payroll amount</p>
                    <h3 className="mb-6 mt-1 text-3xl font-bold">
                      {money(payrollTotal)}
                    </h3>

                    <div className="space-y-5">
                      <div>
                        <div className="mb-2 flex justify-between text-sm">
                          <span className="font-medium">
                            Paid ({paidPayroll.length})
                          </span>
                          <span className="font-semibold text-green-600">
                            {money(paidAmount)}
                          </span>
                        </div>
                        <div className="h-3 overflow-hidden rounded-full bg-gray-100">
                          <div
                            className="h-full rounded-full bg-green-500"
                            style={{ width: `${paidPercentage}%` }}
                          />
                        </div>
                      </div>

                      <div>
                        <div className="mb-2 flex justify-between text-sm">
                          <span className="font-medium">
                            Pending ({pendingPayroll.length})
                          </span>
                          <span className="font-semibold text-orange-600">
                            {money(pendingAmount)}
                          </span>
                        </div>
                        <div className="h-3 overflow-hidden rounded-full bg-gray-100">
                          <div
                            className="h-full rounded-full bg-orange-400"
                            style={{ width: `${pendingPercentage}%` }}
                          />
                        </div>
                      </div>
                    </div>

                    {payroll.length === 0 && (
                      <p className="mt-4 text-xs text-gray-400">
                        No payroll records available yet.
                      </p>
                    )}
                  </section>
                </div>

                <section className={`${cardStyle} p-6`}>
                  <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <h2 className="text-lg font-bold">Compliance Overview</h2>
                      <p className="mt-1 text-sm text-gray-500">
                        Employee document validity status
                      </p>
                    </div>

                    <button
                      onClick={() => setPage('Compliance')}
                      className="text-sm font-semibold text-blue-600 hover:underline"
                    >
                      Manage documents →
                    </button>
                  </div>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                    <div className="rounded-xl border border-green-100 bg-green-50 p-4">
                      <div className="flex items-center gap-2 text-green-700">
                        <CheckCircle size={19} />
                        <span className="text-sm font-medium">Valid Documents</span>
                      </div>
                      <p className="mt-3 text-3xl font-bold text-green-800">
                        {documents.filter(d => d.status === 'Valid').length}
                      </p>
                    </div>

                    <div className="rounded-xl border border-orange-100 bg-orange-50 p-4">
                      <div className="flex items-center gap-2 text-orange-700">
                        <Clock size={19} />
                        <span className="text-sm font-medium">Expiring Soon</span>
                      </div>
                      <p className="mt-3 text-3xl font-bold text-orange-800">
                        {documents.filter(d => d.status === 'Expiring Soon').length}
                      </p>
                    </div>

                    <div className="rounded-xl border border-red-100 bg-red-50 p-4">
                      <div className="flex items-center gap-2 text-red-700">
                        <AlertTriangle size={19} />
                        <span className="text-sm font-medium">Expired Documents</span>
                      </div>
                      <p className="mt-3 text-3xl font-bold text-red-800">
                        {documents.filter(d => d.status === 'Expired').length}
                      </p>
                    </div>
                  </div>
                </section>

                <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
                  <section className={`${cardStyle} p-6`}>
                    <div className="mb-5 flex items-center justify-between">
                      <div>
                        <h2 className="text-lg font-bold">Recent Attendance</h2>
                        <p className="mt-1 text-sm text-gray-500">
                          Latest attendance records
                        </p>
                      </div>

                      <button
                        onClick={() => setPage('Attendance')}
                        className="text-sm font-semibold text-blue-600 hover:underline"
                      >
                        View all
                      </button>
                    </div>

                    <div className="space-y-4">
                      {recentAttendance.length ? recentAttendance.map((record, index) => (
                        <div
                          key={record.id ?? `${record.employee_id}-${record.date}-${index}`}
                          className="flex items-center justify-between gap-3 border-b border-gray-100 pb-3 last:border-0"
                        >
                          <div className="flex min-w-0 items-center gap-3">
                            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-blue-50 font-bold text-blue-600">
                              {(record.employee_name || 'E').charAt(0)}
                            </div>
                            <div className="min-w-0">
                              <p className="truncate text-sm font-semibold">
                                {record.employee_name || `Employee #${record.employee_id}`}
                              </p>
                              <p className="text-xs text-gray-400">{record.date}</p>
                            </div>
                          </div>
                          <Status value={record.status} />
                        </div>
                      )) : (
                        <p className="py-6 text-center text-sm text-gray-400">
                          No attendance activity available.
                        </p>
                      )}
                    </div>
                  </section>

                  <section className={`${cardStyle} p-6`}>
                    <div className="mb-5 flex items-center justify-between">
                      <div>
                        <h2 className="text-lg font-bold">Recent Employees</h2>
                        <p className="mt-1 text-sm text-gray-500">
                          Your workforce members
                        </p>
                      </div>

                      <button
                        onClick={() => setPage('Employees')}
                        className="text-sm font-semibold text-blue-600 hover:underline"
                      >
                        View all
                      </button>
                    </div>

                    <div className="space-y-4">
                      {employees.slice(0, 5).map(employee => (
                        <div
                          key={employee.id}
                          className="flex items-center justify-between gap-3 border-b border-gray-100 pb-3 last:border-0"
                        >
                          <div className="flex min-w-0 items-center gap-3">
                            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-indigo-50 font-bold text-indigo-600">
                              {employee.full_name.charAt(0)}
                            </div>
                            <div className="min-w-0">
                              <p className="truncate text-sm font-semibold">
                                {employee.full_name}
                              </p>
                              <p className="truncate text-xs text-gray-400">
                                {employee.designation || employee.department}
                              </p>
                            </div>
                          </div>
                          <Status value={employee.status} />
                        </div>
                      ))}

                      {employees.length === 0 && (
                        <p className="py-6 text-center text-sm text-gray-400">
                          No employees added yet.
                        </p>
                      )}
                    </div>
                  </section>
                </div>
              </div>
            )}


            {/* MONTHLY HR ANALYTICS */}
            {page === 'HR Analytics' && (
              <div className="space-y-6">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h2 className="text-xl font-bold text-gray-900">Monthly HR Analytics</h2>
                    <p className="mt-1 text-sm text-gray-500">
                      Six-month view of attendance activity and payroll records.
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={downloadAnalyticsPDF}
                      className={secondaryButton}
                    >
                      <Download size={16} />
                      Download PDF
                    </button>
                    <button
                      type="button"
                      onClick={downloadAnalyticsExcel}
                      className={secondaryButton}
                    >
                      <FileSpreadsheet size={16} />
                      Download Excel (CSV)
                    </button>
                    <button
                      type="button"
                      onClick={loadData}
                      disabled={loading}
                      className={secondaryButton}
                    >
                      <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
                      Refresh Analytics
                    </button>
                  </div>
                </div>

                {(() => {
                  const attendanceTotal = monthlyAnalytics.attendance_trends.reduce(
                    (sum, item) => sum + item.total, 0
                  )
                  const presentTotal = monthlyAnalytics.attendance_trends.reduce(
                    (sum, item) => sum + item.present, 0
                  )
                  const paidTotal = monthlyAnalytics.payroll_trends.reduce(
                    (sum, item) => sum + item.paid_amount, 0
                  )
                  const pendingTotal = monthlyAnalytics.payroll_trends.reduce(
                    (sum, item) => sum + item.pending_amount, 0
                  )
                  const totalPayroll = paidTotal + pendingTotal

                  const attendanceChartData = monthlyAnalytics.attendance_trends.map(item => ({
                    ...item,
                    month_label: new Date(`${item.month}-01T00:00:00`).toLocaleDateString(
                      'en-IN',
                      { month: 'short', year: '2-digit' }
                    ),
                  }))

                  const payrollChartData = monthlyAnalytics.payroll_trends.map(item => ({
                    ...item,
                    month_label: new Date(`${item.month}-01T00:00:00`).toLocaleDateString(
                      'en-IN',
                      { month: 'short', year: '2-digit' }
                    ),
                  }))

                  return (
                    <>
                      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                        <SummaryCard
                          title="Attendance Records"
                          value={attendanceTotal}
                          subtitle="Recorded entries in six months"
                          icon={CalendarCheck}
                          color="bg-blue-100 text-blue-700"
                        />
                        <SummaryCard
                          title="Present Records"
                          value={presentTotal}
                          subtitle={`${attendanceTotal ? Math.round((presentTotal / attendanceTotal) * 100) : 0}% of recorded entries`}
                          icon={CheckCircle}
                          color="bg-green-100 text-green-700"
                        />
                        <SummaryCard
                          title="Paid Payroll"
                          value={money(paidTotal)}
                          subtitle="Six-month paid total"
                          icon={Wallet}
                          color="bg-green-100 text-green-700"
                        />
                        <SummaryCard
                          title="Pending Payroll"
                          value={money(pendingTotal)}
                          subtitle={`Total payroll: ${money(totalPayroll)}`}
                          icon={Clock}
                          color="bg-orange-100 text-orange-700"
                        />
                      </div>

                      <div className="grid gap-5 xl:grid-cols-2">
                        <section className={`${cardStyle} p-5 sm:p-6`}>
                          <div className="mb-5">
                            <h3 className="text-lg font-bold text-gray-900">Attendance Trends</h3>
                            <p className="mt-1 text-sm text-gray-500">
                              Monthly present and absent attendance entries
                            </p>
                          </div>
                          {attendanceTotal === 0 ? (
                            <div className="flex h-72 items-center justify-center text-sm text-gray-400">
                              No attendance records found for these months.
                            </div>
                          ) : (
                            <div className="h-72 w-full">
                              <ResponsiveContainer width="100%" height="100%">
                                <LineChart data={attendanceChartData} margin={{ top: 8, right: 12, left: -12, bottom: 4 }}>
                                  <CartesianGrid strokeDasharray="3 3" />
                                  <XAxis dataKey="month_label" tick={{ fontSize: 12 }} />
                                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                                  <Tooltip />
                                  <Legend />
                                  <Line type="monotone" dataKey="present" name="Present" stroke="#16a34a" strokeWidth={3} activeDot={{ r: 6 }} />
                                  <Line type="monotone" dataKey="absent" name="Absent" stroke="#dc2626" strokeWidth={3} activeDot={{ r: 6 }} />
                                </LineChart>
                              </ResponsiveContainer>
                            </div>
                          )}
                          <p className="mt-3 text-xs text-gray-400">
                            These figures count recorded attendance entries, not scheduled working days.
                          </p>
                        </section>

                        <section className={`${cardStyle} p-5 sm:p-6`}>
                          <div className="mb-5">
                            <h3 className="text-lg font-bold text-gray-900">Monthly Payroll Expenditure</h3>
                            <p className="mt-1 text-sm text-gray-500">
                              Paid and pending payroll amounts by month
                            </p>
                          </div>
                          {totalPayroll === 0 ? (
                            <div className="flex h-72 items-center justify-center text-sm text-gray-400">
                              No payroll records found for these months.
                            </div>
                          ) : (
                            <div className="h-72 w-full">
                              <ResponsiveContainer width="100%" height="100%">
                                <BarChart data={payrollChartData} margin={{ top: 8, right: 12, left: 8, bottom: 4 }}>
                                  <CartesianGrid strokeDasharray="3 3" />
                                  <XAxis dataKey="month_label" tick={{ fontSize: 12 }} />
                                  <YAxis tick={{ fontSize: 11 }} tickFormatter={(value: number) => `₹${Number(value).toLocaleString('en-IN')}`} />
                                  <Tooltip formatter={(value) => money(Number(value ?? 0))} />
                                  <Legend />
                                  <Bar dataKey="paid_amount" name="Paid" fill="#16a34a" radius={[4, 4, 0, 0]} />
                                  <Bar dataKey="pending_amount" name="Pending" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                                </BarChart>
                              </ResponsiveContainer>
                            </div>
                          )}
                          <p className="mt-3 text-xs text-gray-400">
                            Amounts are calculated from payroll records marked Paid or Pending.
                          </p>
                        </section>
                      </div>

                      <section className={cardStyle}>
                        <h3 className="mb-4 text-lg font-bold text-gray-900">Six-Month Analytics Details</h3>
                        <div className="overflow-x-auto">
                          <table className="w-full min-w-[680px] text-left text-sm">
                            <thead className="border-b bg-gray-50 text-xs uppercase text-gray-500">
                              <tr>
                                <th className="p-3">Month</th>
                                <th className="p-3 text-right">Present</th>
                                <th className="p-3 text-right">Absent</th>
                                <th className="p-3 text-right">Paid Payroll</th>
                                <th className="p-3 text-right">Pending Payroll</th>
                                <th className="p-3 text-right">Total Payroll</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y">
                              {monthlyAnalytics.attendance_trends.map((item) => {
                                const payrollItem = monthlyAnalytics.payroll_trends.find(
                                  record => record.month === item.month
                                )
                                return (
                                  <tr key={item.month} className="hover:bg-gray-50">
                                    <td className="p-3 font-medium">
                                      {new Date(`${item.month}-01T00:00:00`).toLocaleDateString(
                                        'en-IN',
                                        { month: 'long', year: 'numeric' }
                                      )}
                                    </td>
                                    <td className="p-3 text-right text-green-700">{item.present}</td>
                                    <td className="p-3 text-right text-red-600">{item.absent}</td>
                                    <td className="p-3 text-right">{money(payrollItem?.paid_amount || 0)}</td>
                                    <td className="p-3 text-right text-orange-600">{money(payrollItem?.pending_amount || 0)}</td>
                                    <td className="p-3 text-right font-semibold">{money(payrollItem?.total_amount || 0)}</td>
                                  </tr>
                                )
                              })}
                              {monthlyAnalytics.attendance_trends.length === 0 && (
                                <tr>
                                  <td colSpan={6} className="p-8 text-center text-gray-400">
                                    No monthly analytics data available.
                                  </td>
                                </tr>
                              )}
                            </tbody>
                          </table>
                        </div>
                        <p className="mt-3 text-xs text-gray-400">
                          Attendance and payroll values reflect records currently stored in WorkGuard AI.
                        </p>
                      </section>
                    </>
                  )
                })()}
              </div>
            )}

            {/* EMPLOYEES */}
            {page === 'Employees' && (
              <div className="space-y-6">
                <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="text-xl font-bold">Employee Management</h2>
                    <p className="mt-1 text-sm text-gray-500">
                      Add, update and manage employee information.
                    </p>
                  </div>

                  <button
                    onClick={() => {
                      setEditingEmployee(null)
                      setEmployeeForm(initialEmployeeForm)
                      setShowEmployeeModal(true)
                    }}
                    className={primaryButton}
                  >
                    <Plus size={18} /> Add Employee
                  </button>
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                  <SummaryCard
                    title="Total Employees"
                    value={employees.length}
                    subtitle="All employees"
                    icon={Users}
                    color="bg-blue-100 text-blue-700"
                  />
                  <SummaryCard
                    title="Active Employees"
                    value={activeEmployees.length}
                    subtitle="Currently active"
                    icon={CheckCircle}
                    color="bg-green-100 text-green-700"
                  />
                  <SummaryCard
                    title="Inactive Employees"
                    value={employees.filter(e => e.status === 'Inactive').length}
                    subtitle="Not currently active"
                    icon={AlertTriangle}
                    color="bg-red-100 text-red-700"
                  />
                </div>

                <section className={cardStyle}>
                  <div className="mb-5 grid gap-3 md:grid-cols-3">
                    <div className="relative">
                      <Search className="absolute left-3 top-3 text-gray-400" size={17} />
                      <input
                        className={`${inputStyle} pl-10`}
                        placeholder="Search employees..."
                        value={employeeSearch}
                        onChange={e => setEmployeeSearch(e.target.value)}
                      />
                    </div>

                    <select
                      className={inputStyle}
                      value={departmentFilter}
                      onChange={e => setDepartmentFilter(e.target.value)}
                    >
                      <option value="All">All Departments</option>
                      {departments.map(department => (
                        <option key={department} value={department}>
                          {department}
                        </option>
                      ))}
                    </select>

                    <select
                      className={inputStyle}
                      value={employeeStatusFilter}
                      onChange={e => setEmployeeStatusFilter(e.target.value)}
                    >
                      <option value="All">All Statuses</option>
                      <option value="Active">Active</option>
                      <option value="Inactive">Inactive</option>
                      <option value="On Leave">On Leave</option>
                    </select>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[950px] text-left text-sm">
                      <thead className="border-b bg-gray-50 text-xs uppercase text-gray-500">
                        <tr>
                          <th className="p-3">Employee</th>
                          <th className="p-3">Employee ID</th>
                          <th className="p-3">Department</th>
                          <th className="p-3">Designation</th>
                          <th className="p-3">Salary</th>
                          <th className="p-3">Status</th>
                          <th className="p-3">Actions</th>
                        </tr>
                      </thead>

                      <tbody className="divide-y">
                        {filteredEmployees.map(employee => (
                          <tr key={employee.id} className="hover:bg-gray-50">
                            <td className="p-3">
                              <p className="font-semibold">{employee.full_name}</p>
                              <p className="text-xs text-gray-500">{employee.email}</p>
                            </td>
                            <td className="p-3">{employee.employee_id}</td>
                            <td className="p-3">{employee.department}</td>
                            <td className="p-3">{employee.designation}</td>
                            <td className="p-3">{money(employee.monthly_salary)}</td>
                            <td className="p-3"><Status value={employee.status} /></td>
                            <td className="p-3">
                              <div className="flex items-center gap-2">
                                <button
                                  onClick={() => openEditEmployee(employee)}
                                  title="Edit employee"
                                  className="rounded-lg p-2 text-blue-600 hover:bg-blue-50"
                                >
                                  <Pencil size={17} />
                                </button>
                                <button
                                  onClick={() => handleDeleteEmployee(employee)}
                                  title="Delete employee"
                                  className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                                >
                                  <Trash2 size={17} />
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}

                        {filteredEmployees.length === 0 && (
                          <tr>
                            <td colSpan={7} className="p-8 text-center text-gray-500">
                              No employees found.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </section>
              </div>
            )}

            {/* ATTENDANCE */}
            {page === 'Attendance' && (
              <div className="space-y-6">
                <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="text-xl font-bold">Attendance Management</h2>
                    <p className="mt-1 text-sm text-gray-500">
                      Track daily employee attendance.
                    </p>
                  </div>

                  <button
                    onClick={() => {
                      setAttendanceForm(initialAttendanceForm)
                      setShowAttendanceModal(true)
                    }}
                    className={primaryButton}
                  >
                    <Plus size={18} /> Mark Attendance
                  </button>
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                  <SummaryCard
                    title="Present Today"
                    value={dashboard?.attendance.present_today ?? todayPresent}
                    subtitle="Employees present"
                    icon={CheckCircle}
                    color="bg-green-100 text-green-700"
                  />
                  <SummaryCard
                    title="Absent Today"
                    value={dashboard?.attendance.absent_today ?? todayAbsent}
                    subtitle="Employees absent"
                    icon={AlertTriangle}
                    color="bg-red-100 text-red-700"
                  />
                  <SummaryCard
                    title="Total Records"
                    value={attendance.length}
                    subtitle="Attendance entries"
                    icon={Clock}
                    color="bg-blue-100 text-blue-700"
                  />
                </div>

                <section className={cardStyle}>
                  <h3 className="mb-5 font-semibold">Attendance Records</h3>

                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[850px] text-left text-sm">
                      <thead className="border-b bg-gray-50 text-xs uppercase text-gray-500">
                        <tr>
                          <th className="p-3">Employee</th>
                          <th className="p-3">Date</th>
                          <th className="p-3">Check In</th>
                          <th className="p-3">Check Out</th>
                          <th className="p-3">Status</th>
                          <th className="p-3">Remarks</th>
                          <th className="p-3">Actions</th>
                        </tr>
                      </thead>

                      <tbody className="divide-y">
                        {attendance.map(record => (
                          <tr key={record.id} className="hover:bg-gray-50">
                            <td className="p-3">
                              <p className="font-medium">{record.employee_name}</p>
                              <p className="text-xs text-gray-500">{record.employee_id}</p>
                            </td>
                            <td className="p-3">{record.date}</td>
                            <td className="p-3">{record.check_in || '-'}</td>
                            <td className="p-3">{record.check_out || '-'}</td>
                            <td className="p-3"><Status value={record.status} /></td>
                            <td className="p-3">{record.remarks || '-'}</td>
                            <td className="p-3">
                              <div className="flex items-center gap-1">
                                <button
                                  type="button"
                                  onClick={() => openEditAttendance(record)}
                                  title="Edit attendance"
                                  className="rounded-lg p-2 text-blue-600 hover:bg-blue-50"
                                >
                                  <Pencil size={17} />
                                </button>

                                <button
                                  type="button"
                                  onClick={() => handleAttendanceDelete(record)}
                                  title="Delete attendance"
                                  className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                                >
                                  <Trash2 size={17} />
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}

                        {attendance.length === 0 && (
                          <tr>
                            <td colSpan={7} className="p-8 text-center text-gray-500">
                              No attendance records found.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </section>
              </div>
            )}
            {/* LEAVE MANAGEMENT */}
{page === 'Leave' && (
  <div className="space-y-6">
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
      <div>
        <h2 className="text-xl font-bold">Leave Management</h2>
        <p className="mt-1 text-sm text-gray-500">
          Manage employee leave requests and approvals.
        </p>
      </div>

      <button
        onClick={() => {
          setLeaveForm(initialLeaveForm)
          setShowLeaveModal(true)
        }}
        className={primaryButton}
      >
        <Plus size={18} /> Apply for Leave
      </button>
    </div>

    <div className="grid gap-4 sm:grid-cols-3">
      <SummaryCard
        title="Total Requests"
        value={leaves.length}
        subtitle="All leave requests"
        icon={CalendarCheck}
        color="bg-blue-100 text-blue-700"
      />

      <SummaryCard
        title="Pending Requests"
        value={leaves.filter(l => l.status === 'Pending').length}
        subtitle="Awaiting approval"
        icon={Clock}
        color="bg-yellow-100 text-yellow-700"
      />

      <SummaryCard
        title="Approved Requests"
        value={leaves.filter(l => l.status === 'Approved').length}
        subtitle="Approved leaves"
        icon={CheckCircle}
        color="bg-green-100 text-green-700"
      />
    </div>

    <section className={cardStyle}>
      <h3 className="mb-5 font-semibold">Leave Requests</h3>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[1000px] text-left text-sm">
          <thead className="border-b bg-gray-50 text-xs uppercase text-gray-500">
            <tr>
              <th className="p-3">Employee</th>
              <th className="p-3">Leave Type</th>
              <th className="p-3">Start Date</th>
              <th className="p-3">End Date</th>
              <th className="p-3">Days</th>
              <th className="p-3">Reason</th>
              <th className="p-3">Status</th>
              <th className="p-3">Actions</th>
            </tr>
          </thead>

          <tbody className="divide-y">
            {leaves.map(leave => (
              <tr key={leave.id} className="hover:bg-gray-50">
                <td className="p-3">
                  <p className="font-medium">{leave.employee_name}</p>
                  <p className="text-xs text-gray-500">
                    {leave.employee_id}
                  </p>
                </td>

                <td className="p-3">{leave.leave_type}</td>
                <td className="p-3">{leave.start_date}</td>
                <td className="p-3">{leave.end_date}</td>
                <td className="p-3">{leave.total_days}</td>
                <td className="p-3">{leave.reason || '-'}</td>

                <td className="p-3">
                  <Status value={leave.status} />
                </td>

                <td className="p-3">
                  <div className="flex items-center gap-1">
                    {leave.status === 'Pending' && (
                      <>
                        <button
                          onClick={() => handleLeaveStatus(leave, 'Approved')}
                          title="Approve leave"
                          className="rounded-lg p-2 text-green-600 hover:bg-green-50"
                        >
                          <CheckCircle size={17} />
                        </button>

                        <button
                          onClick={() => handleLeaveStatus(leave, 'Rejected')}
                          title="Reject leave"
                          className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                        >
                          <X size={17} />
                        </button>
                      </>
                    )}

                    <button
                      onClick={() => handleLeaveDelete(leave)}
                      title="Delete leave request"
                      className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                    >
                      <Trash2 size={17} />
                    </button>
                  </div>
                </td>
              </tr>
            ))}

            {leaves.length === 0 && (
              <tr>
                <td colSpan={8} className="p-8 text-center text-gray-500">
                  No leave requests found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  </div>
)}
            {/* PAYROLL */}
            {page === 'Payroll' && (
              <div className="space-y-6">
                <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="text-xl font-bold">Payroll Management</h2>
                    <p className="mt-1 text-sm text-gray-500">
                      Manage salaries, payments and salary slips.
                    </p>
                  </div>

                  <button
                    onClick={() => {
                      setEditingPayroll(null)
                      setPayrollForm(initialPayrollForm)
                      setShowPayrollModal(true)
                    }}
                    className={primaryButton}
                  >
                    <Plus size={18} /> Add Payroll
                  </button>
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                  <SummaryCard
                    title="Total Records"
                    value={payroll.length}
                    subtitle="Payroll entries"
                    icon={Wallet}
                    color="bg-blue-100 text-blue-700"
                  />
                  <SummaryCard
                    title="Pending"
                    value={pendingPayroll.length}
                    subtitle="Awaiting payment"
                    icon={Clock}
                    color="bg-yellow-100 text-yellow-700"
                  />
                  <SummaryCard
                    title="Paid"
                    value={paidPayroll.length}
                    subtitle="Payment completed"
                    icon={CheckCircle}
                    color="bg-green-100 text-green-700"
                  />
                </div>

                <section className={cardStyle}>
                  <h3 className="mb-5 font-semibold">Payroll Records</h3>

                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[1150px] text-left text-sm">
                      <thead className="border-b bg-gray-50 text-xs uppercase text-gray-500">
                        <tr>
                          <th className="p-3">Employee</th>
                          <th className="p-3">Department</th>
                          <th className="p-3">Month</th>
                          <th className="p-3">Basic Salary</th>
                          <th className="p-3">Allowances</th>
                          <th className="p-3">Deductions</th>
                          <th className="p-3">Net Salary</th>
                          <th className="p-3">Status</th>
                          <th className="p-3">Actions</th>
                        </tr>
                      </thead>

                      <tbody className="divide-y">
                        {payroll.map(record => (
                          <tr key={record.id} className="hover:bg-gray-50">
                            <td className="p-3">
                              <p className="font-medium">{record.employee_name}</p>
                              <p className="text-xs text-gray-500">{record.employee_id}</p>
                            </td>
                            <td className="p-3">{record.department}</td>
                            <td className="p-3">{record.month}/{record.year}</td>
                            <td className="p-3">{money(record.basic_salary)}</td>
                            <td className="p-3">{money(record.allowances)}</td>
                            <td className="p-3">{money(record.deductions)}</td>
                            <td className="p-3 font-semibold">{money(record.net_salary)}</td>
                            <td className="p-3"><Status value={record.status} /></td>

                            <td className="p-3">
                              <div className="flex items-center gap-1">
                                {record.status === 'Pending' && (
                                  <>
                                    <button
                                      onClick={() => openEditPayroll(record)}
                                      title="Edit payroll"
                                      className="rounded-lg p-2 text-blue-600 hover:bg-blue-50"
                                    >
                                      <Pencil size={16} />
                                    </button>

                                    <button
                                      onClick={() => handleMarkPaid(record)}
                                      title="Mark as paid"
                                      className="rounded-lg p-2 text-green-600 hover:bg-green-50"
                                    >
                                      <CheckCircle size={16} />
                                    </button>
                                  </>
                                )}

                                <button
                                  onClick={() => downloadSalarySlip(record)}
                                  title="Download salary slip"
                                  className="rounded-lg p-2 text-gray-600 hover:bg-gray-100"
                                >
                                  <Download size={16} />
                                </button>

                                <button
                                  onClick={() => handleDeletePayroll(record)}
                                  title="Delete payroll"
                                  className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                                >
                                  <Trash2 size={16} />
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}

                        {payroll.length === 0 && (
                          <tr>
                            <td colSpan={9} className="p-8 text-center text-gray-500">
                              No payroll records found.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </section>
              </div>
            )}

            {/* COMPLIANCE */}
            {page === 'Compliance' && (
              <div className="space-y-6">
                <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="text-xl font-bold">Compliance Documents</h2>
                    <p className="mt-1 text-sm text-gray-500">
                      Store employee documents and monitor their expiry dates.
                    </p>
                  </div>

                  <button
                    onClick={() => {
                      setComplianceForm(initialComplianceForm)
                      setShowComplianceModal(true)
                    }}
                    className={primaryButton}
                  >
                    <Upload size={18} /> Upload Document
                  </button>
                </div>

                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <SummaryCard
                    title="Total Documents"
                    value={documents.length}
                    subtitle="Stored documents"
                    icon={FileCheck}
                    color="bg-blue-100 text-blue-700"
                  />
                  <SummaryCard
                    title="Valid Documents"
                    value={documents.filter(d => d.status === 'Valid').length}
                    subtitle="Currently valid"
                    icon={CheckCircle}
                    color="bg-green-100 text-green-700"
                  />
                  <SummaryCard
                    title="Expiring Soon"
                    value={documents.filter(d => d.status === 'Expiring Soon').length}
                    subtitle="Within 30 days"
                    icon={Clock}
                    color="bg-yellow-100 text-yellow-700"
                  />
                  <SummaryCard
                    title="Expired Documents"
                    value={documents.filter(d => d.status === 'Expired').length}
                    subtitle="Require attention"
                    icon={AlertTriangle}
                    color="bg-red-100 text-red-700"
                  />
                </div>

                <section className={cardStyle}>
                  <div className="relative mb-5 max-w-sm">
                    <Search className="absolute left-3 top-3 text-gray-400" size={17} />
                    <input
                      className={`${inputStyle} pl-10`}
                      placeholder="Search documents..."
                      value={complianceSearch}
                      onChange={e => setComplianceSearch(e.target.value)}
                    />
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[950px] text-left text-sm">
                      <thead className="border-b bg-gray-50 text-xs uppercase text-gray-500">
                        <tr>
                          <th className="p-3">Employee</th>
                          <th className="p-3">Document</th>
                          <th className="p-3">Type</th>
                          <th className="p-3">Issue Date</th>
                          <th className="p-3">Expiry Date</th>
                          <th className="p-3">Status</th>
                          <th className="p-3">File</th>
                          <th className="p-3">Actions</th>
                        </tr>
                      </thead>

                      <tbody className="divide-y">
                        {filteredDocuments.map(document => (
                          <tr key={document.id} className="hover:bg-gray-50">
                            <td className="p-3">
                              <p className="font-semibold">{document.employee_name}</p>
                              <p className="text-xs text-gray-500">{document.employee_id}</p>
                            </td>
                            <td className="p-3">{document.document_name}</td>
                            <td className="p-3">{document.document_type}</td>
                            <td className="p-3">{document.issue_date || '-'}</td>
                            <td className="p-3">{document.expiry_date || '-'}</td>
                            <td className="p-3"><Status value={document.status} /></td>

                            <td className="p-3">
                              {document.document_file ? (
                                <a
                                  href={document.document_file}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="inline-flex items-center gap-1 font-medium text-blue-600 hover:underline"
                                >
                                  Open <ExternalLink size={14} />
                                </a>
                              ) : (
                                <span className="text-gray-400">No file</span>
                              )}
                            </td>

                            <td className="p-3">
                              <div className="flex items-center gap-2">
                                <button
                                  onClick={() => openEditDocument(document)}
                                  title="Edit document"
                                  className="rounded-lg p-2 text-blue-600 hover:bg-blue-50"
                                >
                                  <Pencil size={17} />
                                </button>

                                <button
                                  onClick={() => handleDeleteCompliance(document.id)}
                                  title="Delete document"
                                  className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                                >
                                  <Trash2 size={17} />
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}

                        {filteredDocuments.length === 0 && (
                          <tr>
                            <td colSpan={8} className="p-8 text-center text-gray-500">
                              No compliance documents found.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </section>
              </div>
            )}
            {/* NOTIFICATION HISTORY */}
            {page === 'Notification History' && (
              <div className="space-y-6">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h2 className="text-xl font-bold text-gray-900">Notification History</h2>
                    <p className="mt-1 text-sm text-gray-500">Review alerts saved from attendance, leave, payroll and compliance activity.</p>
                  </div>
                  {notificationHistory.some(item => !readNotificationIds.includes(item.id)) && (
                    <button type="button" onClick={markAllHistoryRead} className={secondaryButton}>
                      <CheckCircle size={16} /> Mark all as read
                    </button>
                  )}
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                  <div className={cardStyle}>
                    <p className="text-sm text-gray-500">Total notifications</p>
                    <p className="mt-2 text-2xl font-bold text-gray-900">{notificationHistory.length}</p>
                  </div>
                  <div className={cardStyle}>
                    <p className="text-sm text-gray-500">Unread</p>
                    <p className="mt-2 text-2xl font-bold text-blue-600">{notificationHistory.filter(item => !readNotificationIds.includes(item.id)).length}</p>
                  </div>
                  <div className={cardStyle}>
                    <p className="text-sm text-gray-500">Read</p>
                    <p className="mt-2 text-2xl font-bold text-green-600">{notificationHistory.filter(item => readNotificationIds.includes(item.id)).length}</p>
                  </div>
                </div>

                <section className={cardStyle}>
                  <div className="mb-5 flex flex-col gap-4">
                    <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                      <div className="flex flex-wrap gap-2">
                        {(['All', 'Unread', 'Read'] as const).map(filter => (
                          <button
                            key={filter}
                            type="button"
                            onClick={() => setNotificationStatusFilter(filter)}
                            className={`rounded-lg px-4 py-2 text-sm font-medium transition ${notificationStatusFilter === filter ? 'bg-blue-600 text-white' : 'border border-gray-200 bg-white text-gray-600 hover:bg-gray-50'}`}
                          >
                            {filter}
                            <span className="ml-2 text-xs opacity-80">
                              {filter === 'All'
                                ? notificationHistory.length
                                : filter === 'Unread'
                                  ? notificationHistory.filter(item => !readNotificationIds.includes(item.id)).length
                                  : notificationHistory.filter(item => readNotificationIds.includes(item.id)).length}
                            </span>
                          </button>
                        ))}
                      </div>
                      <div className="relative w-full lg:max-w-xs">
                        <Search size={17} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                        <input
                          type="search"
                          value={notificationSearch}
                          onChange={event => setNotificationSearch(event.target.value)}
                          placeholder="Search title or employee..."
                          className={`${inputStyle} pl-9`}
                        />
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <span className="mr-1 text-xs font-semibold uppercase tracking-wide text-gray-400">Category</span>
                      {(['All', 'Attendance', 'Leave', 'Payroll', 'Compliance'] as const).map(category => (
                        <button
                          key={category}
                          type="button"
                          onClick={() => setNotificationCategoryFilter(category)}
                          className={`rounded-full px-3 py-1.5 text-xs font-medium transition ${notificationCategoryFilter === category ? 'bg-indigo-100 text-indigo-700 ring-1 ring-indigo-200' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
                        >
                          {category}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="mb-4 flex items-center justify-between border-t border-gray-100 pt-4">
                    <h3 className="font-semibold text-gray-900">
                      {notificationStatusFilter === 'All' ? 'All notifications' : `${notificationStatusFilter} notifications`}
                    </h3>
                    <span className="text-xs text-gray-500">
                      {filteredNotificationHistory.length} shown . Saved in this browser
                    </span>
                  </div>

                  {notificationHistory.length === 0 ? (
                    <div className="py-12 text-center">
                      <Bell size={28} className="mx-auto mb-3 text-gray-300" />
                      <p className="font-medium text-gray-700">No notification history yet</p>
                      <p className="mt-1 text-sm text-gray-500">New workforce alerts will appear here automatically.</p>
                    </div>
                  ) : filteredNotificationHistory.length === 0 ? (
                    <div className="py-12 text-center">
                      <Search size={28} className="mx-auto mb-3 text-gray-300" />
                      <p className="font-medium text-gray-700">No matching notifications</p>
                      <p className="mt-1 text-sm text-gray-500">Try changing the status, category or search text.</p>
                      <button
                        type="button"
                        onClick={() => {
                          setNotificationStatusFilter('All')
                          setNotificationCategoryFilter('All')
                          setNotificationSearch('')
                        }}
                        className="mt-4 text-sm font-semibold text-blue-600 hover:underline"
                      >
                        Clear filters
                      </button>
                    </div>
                  ) : (
                    <div className="divide-y divide-gray-100">
                      {filteredNotificationHistory.map(notification => {
                        const isRead = readNotificationIds.includes(notification.id)
                        const borderTone = notification.level === 'danger' ? 'border-l-red-500' : notification.level === 'warning' ? 'border-l-amber-500' : 'border-l-blue-500'
                        return (
                          <div key={notification.id} className={`flex flex-col gap-3 border-l-4 py-4 pl-4 sm:flex-row sm:items-center sm:justify-between ${borderTone} ${isRead ? 'bg-white' : 'bg-blue-50/40'}`}>
                            <div className="flex min-w-0 items-start gap-3">
                              <span className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${isRead ? 'bg-gray-300' : 'bg-blue-600'}`} />
                              <div className="min-w-0">
                                <div className="flex flex-wrap items-center gap-2">
                                  <p className="text-sm font-semibold text-gray-900">{notification.title}</p>
                                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${isRead ? 'bg-gray-100 text-gray-600' : 'bg-blue-100 text-blue-700'}`}>{isRead ? 'Read' : 'Unread'}</span>
                                  <span className="rounded-full bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold text-indigo-600">{notification.page}</span>
                                </div>
                                <p className="mt-1 text-sm text-gray-600">{notification.message}</p>
                                <p className="mt-1 text-xs text-gray-400">{notification.savedAt ? new Date(notification.savedAt).toLocaleString('en-IN') : 'Previously saved'}</p>
                              </div>
                            </div>
                            <button type="button" onClick={() => openNotification(notification)} className="self-start text-sm font-semibold text-blue-600 hover:underline sm:ml-4">Open {notification.page}</button>
                          </div>
                        )
                      })}
                    </div>
                  )}
                </section>
              </div>
            )}

            {/* AI WORKFORCE ASSISTANT */}
            {page === 'AI Workforce Assistant' && (
              <div className="mx-auto max-w-4xl space-y-6">
                <section className={`${cardStyle} overflow-hidden p-0`}>
                  <div className="flex items-center gap-4 border-b bg-gradient-to-r from-blue-50 to-indigo-50 px-6 py-5">
                    <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-600 text-white shadow-sm">
                      <Bot size={26} />
                    </div>
                    <div>
                      <h2 className="text-lg font-bold text-gray-900">AI Workforce Assistant</h2>
                      <p className="mt-1 text-sm text-gray-600">Ask questions about your organization's workforce records.</p>
                    </div>
                    <span className="ml-auto hidden items-center gap-1.5 rounded-full bg-green-100 px-3 py-1 text-xs font-semibold text-green-700 sm:inline-flex">
                      <span className="h-2 w-2 rounded-full bg-green-500" /> Connected
                    </span>
                  </div>

                  <div className="space-y-5 p-6">
                    <div className="rounded-xl border border-blue-100 bg-blue-50/70 p-4">
                      <div className="flex items-center gap-2 text-sm font-semibold text-blue-900">
                        <Sparkles size={17} /> Try asking
                      </div>
                      <div className="mt-3 flex flex-wrap gap-2">
                        {[
                          'How many employees do we have?',
                          'Show employee overview',
                          'What is todayâ€™s attendance?',
                          'Give me the payroll summary',
                          'How many compliance documents are expired?',
                        ].map(question => (
                          <button
                            key={question}
                            type="button"
                            onClick={() => setAssistantQuestion(question)}
                            className="rounded-full border border-blue-200 bg-white px-3 py-2 text-left text-xs font-medium text-blue-700 transition hover:border-blue-400 hover:bg-blue-100"
                          >
                            {question}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div className="min-h-52 rounded-xl border border-gray-200 bg-gray-50 p-5">
                      {!assistantAnswer && !assistantLoading ? (
                        <div className="flex min-h-40 flex-col items-center justify-center text-center">
                          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-white text-blue-600 shadow-sm">
                            <Bot size={25} />
                          </div>
                          <p className="font-semibold text-gray-800">How can I help you today?</p>
                          <p className="mt-1 max-w-md text-sm text-gray-500">Ask about employee details, attendance, payroll or compliance records.</p>
                        </div>
                      ) : assistantLoading ? (
                        <div className="flex min-h-40 items-center justify-center gap-3 text-sm text-gray-500">
                          <span className="h-5 w-5 animate-spin rounded-full border-2 border-blue-600 border-t-transparent" />
                          Checking your workforce records...
                        </div>
                      ) : (
                        <div>
                          <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-gray-800">
                            <Bot size={18} className="text-blue-600" /> Assistant response
                          </div>
                          <pre className="whitespace-pre-wrap break-words font-sans text-sm leading-7 text-gray-700">{assistantAnswer}</pre>
                        </div>
                      )}
                    </div>

                    <form onSubmit={handleAssistantSubmit} className="space-y-3">
                      <label htmlFor="assistant-question" className="block text-sm font-semibold text-gray-700">Your question</label>
                      <textarea
                        id="assistant-question"
                        rows={3}
                        value={assistantQuestion}
                        onChange={event => setAssistantQuestion(event.target.value)}
                        placeholder="Example: How many active employees are there?"
                        className={inputStyle}
                      />
                      <div className="flex flex-col-reverse justify-between gap-3 sm:flex-row sm:items-center">
                        <p className="text-xs text-gray-400">Answers are based on records stored in WorkGuard AI.</p>
                        <button type="submit" disabled={!assistantQuestion.trim() || assistantLoading} className={primaryButton}>
                          <Send size={16} /> {assistantLoading ? 'Thinking...' : 'Ask Assistant'}
                        </button>
                      </div>
                    </form>
                  </div>
                </section>
                <p className="text-center text-xs text-gray-400">This first version supports selected workforce questions and may ask you to rephrase unsupported queries.</p>
              </div>
            )}

            {/* RECORD-RISK DETECTION */}
            {page === 'Record-Risk Detection' && (
              <div className="space-y-6">
                <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h2 className="text-xl font-bold text-gray-900">Record-Risk Detection</h2>
                    <p className="mt-1 text-sm text-gray-500">
                      Identify incomplete or unusual workforce records that may need attention.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={runRiskDetection}
                    disabled={riskLoading}
                    className={primaryButton}
                  >
                    <RefreshCw size={16} className={riskLoading ? 'animate-spin' : ''} />
                    {riskLoading ? 'Scanning records...' : 'Run Detection'}
                  </button>
                </div>

                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <SummaryCard
                    title="Total Risks"
                    value={riskSummary.total_risks}
                    subtitle="Findings for review"
                    icon={AlertTriangle}
                    color="bg-blue-100 text-blue-700"
                  />
                  <SummaryCard
                    title="High Severity"
                    value={riskSummary.high}
                    subtitle="Needs priority review"
                    icon={AlertTriangle}
                    color="bg-red-100 text-red-700"
                  />
                  <SummaryCard
                    title="Medium Severity"
                    value={riskSummary.medium}
                    subtitle="Requires attention"
                    icon={Clock}
                    color="bg-orange-100 text-orange-700"
                  />
                  <SummaryCard
                    title="Low Severity"
                    value={riskSummary.low}
                    subtitle="Check when possible"
                    icon={FileCheck}
                    color="bg-green-100 text-green-700"
                  />
                </div>

                {riskError && (
                  <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                    {riskError}
                  </div>
                )}

                <section className={`${cardStyle} p-0`}>
                  <div className="flex flex-col gap-2 border-b px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <h3 className="font-bold text-gray-900">Detected Findings</h3>
                      <p className="mt-1 text-xs text-gray-500">
                        {riskSummary.total_risks} finding(s) returned by the backend.
                      </p>
                    </div>
                    <span className="text-xs text-gray-500">
                      {riskLoading ? 'Checking records...' : 'Latest detection results'}
                    </span>
                  </div>

                  {riskLoading && riskItems.length === 0 ? (
                    <div className="p-10 text-center text-sm text-gray-500">
                      <RefreshCw size={22} className="mx-auto mb-3 animate-spin text-blue-600" />
                      Scanning employee, attendance, payroll and compliance records...
                    </div>
                  ) : riskItems.length === 0 && !riskError ? (
                    <div className="p-10 text-center">
                      <CheckCircle size={30} className="mx-auto mb-3 text-green-600" />
                      <p className="font-semibold text-gray-800">No risks detected</p>
                      <p className="mt-1 text-sm text-gray-500">
                        No findings were returned in the latest scan.
                      </p>
                    </div>
                  ) : (
                    <div className="divide-y divide-gray-100">
                      {riskItems.map(risk => (
                        <article key={risk.id} className="p-5">
                          <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                            <div className="min-w-0">
                              <div className="mb-2 flex flex-wrap items-center gap-2">
                                <span className={`rounded-full px-3 py-1 text-xs font-semibold ${
                                  risk.severity === 'High'
                                    ? 'bg-red-100 text-red-700'
                                    : risk.severity === 'Medium'
                                      ? 'bg-orange-100 text-orange-700'
                                      : 'bg-green-100 text-green-700'
                                }`}>
                                  {risk.severity} Severity
                                </span>
                                <span className="rounded-full bg-gray-100 px-3 py-1 text-xs font-medium text-gray-600">
                                  {risk.category}
                                </span>
                              </div>
                              <h4 className="font-semibold text-gray-900">{risk.title}</h4>
                              <p className="mt-1 text-sm text-gray-600">
                                {risk.employee_name} ({risk.employee_id})
                              </p>
                            </div>
                          </div>
                          <p className="mt-3 text-sm leading-6 text-gray-700">{risk.description}</p>
                          <div className="mt-3 rounded-lg bg-blue-50 p-3">
                            <p className="text-xs font-semibold uppercase tracking-wide text-blue-700">
                              Recommended action
                            </p>
                            <p className="mt-1 text-sm text-blue-900">{risk.recommendation}</p>
                          </div>
                        </article>
                      ))}
                    </div>
                  )}
                </section>

                <p className="text-xs text-gray-500">
                  These findings are indicators for human review only. They are not automatic legal conclusions.
                </p>
              </div>
            )}

            {/* REPORTS */}
            {page === 'Reports' && (
              <div className="space-y-6">
                <div>
                  <h2 className="text-xl font-bold text-gray-900">
                    Reports & Registers
                  </h2>
                  <p className="mt-1 text-sm text-gray-500">
                    Generate and download organization reports in PDF or Excel format.
                  </p>
                </div>

                <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
                  {[
                    {
                      title: 'Employee Register',
                      description: 'Employee details, departments, designations and employment status.',
                      type: 'employees',
                    },
                    {
                      title: 'Attendance Register',
                      description: 'Employee attendance records, dates and check-in details.',
                      type: 'attendance',
                    },
                    {
                      title: 'Leave Register',
                      description: 'Employee leave requests and approval status.',
                      type: 'leaves',
                    },
                    {
                      title: 'Payroll Register',
                      description: 'Salary details, allowances, deductions and payment status.',
                      type: 'payroll',
                    },
                    {
                      title: 'Compliance Documents Report',
                      description: 'Employee documents, expiry dates and validity status.',
                      type: 'compliance',
                    },
                  ].map(report => (
                    <div
                      key={report.type}
                      className={`${cardStyle} flex flex-col justify-between gap-5`}
                    >
                      <div>
                        <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
                          <FileSpreadsheet size={23} />
                        </div>

                        <h3 className="font-semibold text-gray-900">
                          {report.title}
                        </h3>

                        <p className="mt-2 text-sm leading-6 text-gray-500">
                          {report.description}
                        </p>
                      </div>

                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() => downloadReport(report.type, 'pdf')}
                          className={primaryButton}
                        >
                          <Download size={16} />
                          Download PDF
                        </button>

                        <button
                          type="button"
                          onClick={() => downloadReport(report.type, 'excel')}
                          className={secondaryButton}
                        >
                          <Download size={16} />
                          Download Excel
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}      
          </div>
            {page === 'Workflow Builder' && <WorkflowBuilder />}
            {page === 'Team Management' && canAccessTeamManagement && <TeamManagement />}

        </main>
      </div>

      {/* APPLY FOR LEAVE MODAL */}
      {showLeaveModal && (
        <Modal
          title="Apply for Leave"
          onClose={() => {
            setShowLeaveModal(false)
            setLeaveForm(initialLeaveForm)
          }}
        >
          <form onSubmit={handleLeaveSubmit} className="space-y-4">
            {userRole !== 'Employee' && <div>
              <label className="mb-1.5 block text-sm font-medium">Employee</label>
              <select
                required
                className={inputStyle}
                value={leaveForm.employee_id}
                onChange={e => setLeaveForm({ ...leaveForm, employee_id: e.target.value })}
              >
                <option value="">Select employee</option>
                {activeEmployees.map(employee => (
                  <option key={employee.id} value={String(employee.id)}>
                    {employee.full_name} ({employee.employee_id})
                  </option>
                ))}
              </select>
            </div>}

            <div>
              <label className="mb-1.5 block text-sm font-medium">Leave Type</label>
              <select
                required
                className={inputStyle}
                value={leaveForm.leave_type}
                onChange={e => setLeaveForm({ ...leaveForm, leave_type: e.target.value })}
              >
                <option value="Casual">Casual Leave</option>
                <option value="Sick">Sick Leave</option>
                <option value="Earned">Earned Leave</option>
                <option value="Unpaid">Unpaid Leave</option>
                <option value="Other">Other</option>
              </select>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-sm font-medium">Start Date</label>
                <input
                  type="date"
                  required
                  className={inputStyle}
                  value={leaveForm.start_date}
                  onChange={e => setLeaveForm(prev => ({ ...prev, start_date: e.target.value }))}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">End Date</label>
                <input
                  type="date"
                  required
                  min={leaveForm.start_date || undefined}
                  className={inputStyle}
                  value={leaveForm.end_date}
                  onChange={e => setLeaveForm(prev => ({ ...prev, end_date: e.target.value }))}
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium">Reason</label>
              <textarea
                required
                rows={3}
                className={inputStyle}
                placeholder="Enter reason for leave"
                value={leaveForm.reason}
                onChange={e => setLeaveForm({ ...leaveForm, reason: e.target.value })}
              />
            </div>

            <div className="flex justify-end gap-3 pt-3">
              <button
                type="button"
                className={secondaryButton}
                onClick={() => {
                  setShowLeaveModal(false)
                  setLeaveForm(initialLeaveForm)
                }}
              >
                Cancel
              </button>
              <button disabled={saving} className={primaryButton}>
                {saving ? 'Submitting...' : 'Submit Request'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* EMPLOYEE MODAL */}
      {showEmployeeModal && (
        <Modal
          title={editingEmployee ? 'Edit Employee' : 'Add New Employee'}
          onClose={() => {
            setShowEmployeeModal(false)
            setEditingEmployee(null)
            setEmployeeForm(initialEmployeeForm)
          }}
        >
          <form onSubmit={handleEmployeeSubmit} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-sm font-medium">Employee ID</label>
                <input
                  required
                  className={inputStyle}
                  placeholder="e.g. WG004"
                  value={employeeForm.employee_id}
                  onChange={e => setEmployeeForm({ ...employeeForm, employee_id: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">Full Name</label>
                <input
                  required
                  className={inputStyle}
                  placeholder="Enter full name"
                  value={employeeForm.full_name}
                  onChange={e => setEmployeeForm({ ...employeeForm, full_name: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">Email</label>
                <input
                  required
                  type="email"
                  className={inputStyle}
                  placeholder="name@example.com"
                  value={employeeForm.email}
                  onChange={e => setEmployeeForm({ ...employeeForm, email: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">Phone</label>
                <input
                  required
                  type="tel"
                  className={inputStyle}
                  placeholder="Enter phone number"
                  value={employeeForm.phone}
                  onChange={e => setEmployeeForm({ ...employeeForm, phone: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">Department</label>
                <input
                  required
                  className={inputStyle}
                  placeholder="e.g. Engineering"
                  value={employeeForm.department}
                  onChange={e => setEmployeeForm({ ...employeeForm, department: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">Designation</label>
                <input
                  required
                  className={inputStyle}
                  placeholder="e.g. Software Developer"
                  value={employeeForm.designation}
                  onChange={e => setEmployeeForm({ ...employeeForm, designation: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">Joining Date</label>
                <input
                  required
                  type="date"
                  className={inputStyle}
                  value={employeeForm.joining_date}
                  onChange={e => setEmployeeForm({ ...employeeForm, joining_date: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">Monthly Salary (₹)</label>
                <input
                  required
                  type="number"
                  min="0"
                  step="0.01"
                  className={inputStyle}
                  placeholder="Enter monthly salary"
                  value={employeeForm.monthly_salary}
                  onChange={e => setEmployeeForm({ ...employeeForm, monthly_salary: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium">Employment Status</label>
                <select
                  className={inputStyle}
                  value={employeeForm.status}
                  onChange={e => setEmployeeForm({ ...employeeForm, status: e.target.value })}
                >
                  <option value="Active">Active</option>
                  <option value="Inactive">Inactive</option>
                </select>
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-3">
              <button
                type="button"
                className={secondaryButton}
                onClick={() => {
                  setShowEmployeeModal(false)
                  setEditingEmployee(null)
                  setEmployeeForm(initialEmployeeForm)
                }}
              >
                Cancel
              </button>
              <button disabled={saving} className={primaryButton}>
                {saving ? 'Saving...' : editingEmployee ? 'Save Changes' : 'Add Employee'}
              </button>
            </div>
          </form>
        </Modal>
      )}
      {/* ATTENDANCE CREATE MODAL */}
      {showAttendanceModal && (
        <Modal title="Mark Attendance" onClose={() => { setShowAttendanceModal(false); setAttendanceForm(initialAttendanceForm) }}>
          <form onSubmit={handleAttendanceSubmit} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-medium">Employee</label>
              <select required className={inputStyle} value={attendanceForm.employee_id} onChange={e => setAttendanceForm({ ...attendanceForm, employee_id: e.target.value })}>
                <option value="">Select active employee</option>
                {activeEmployees.map(employee => <option key={employee.id} value={String(employee.id)}>{employee.full_name} ({employee.employee_id})</option>)}
              </select>
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium">Date</label>
              <input required type="date" className={inputStyle} value={attendanceForm.date} onChange={e => setAttendanceForm({ ...attendanceForm, date: e.target.value })} />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div><label className="mb-1.5 block text-sm font-medium">Check In</label><input type="time" className={inputStyle} value={attendanceForm.check_in} onChange={e => setAttendanceForm({ ...attendanceForm, check_in: e.target.value })} /></div>
              <div><label className="mb-1.5 block text-sm font-medium">Check Out</label><input type="time" className={inputStyle} value={attendanceForm.check_out} onChange={e => setAttendanceForm({ ...attendanceForm, check_out: e.target.value })} /></div>
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium">Status</label>
              <select className={inputStyle} value={attendanceForm.status} onChange={e => setAttendanceForm({ ...attendanceForm, status: e.target.value })}><option value="Present">Present</option><option value="Absent">Absent</option><option value="Half Day">Half Day</option><option value="On Leave">On Leave</option></select>
            </div>
            <div><label className="mb-1.5 block text-sm font-medium">Remarks</label><textarea rows={2} className={inputStyle} value={attendanceForm.remarks} onChange={e => setAttendanceForm({ ...attendanceForm, remarks: e.target.value })} placeholder="Optional remarks" /></div>
            <div className="flex justify-end gap-3"><button type="button" className={secondaryButton} onClick={() => setShowAttendanceModal(false)}>Cancel</button><button disabled={saving} className={primaryButton}>{saving ? 'Saving...' : 'Save Attendance'}</button></div>
          </form>
        </Modal>
      )}

      {/* EDIT ATTENDANCE MODAL */}
      {editingAttendance && (
        <Modal title="Edit Attendance" onClose={() => setEditingAttendance(null)}>
          <form onSubmit={handleEditAttendance} className="space-y-4">
            <div><label className="mb-1.5 block text-sm font-medium">Employee</label><select required className={inputStyle} value={editAttendanceForm.employee_id} onChange={e => setEditAttendanceForm({ ...editAttendanceForm, employee_id: e.target.value })}>{employees.map(employee => <option key={employee.id} value={String(employee.id)}>{employee.full_name} ({employee.employee_id})</option>)}</select></div>
            <div><label className="mb-1.5 block text-sm font-medium">Date</label><input required type="date" className={inputStyle} value={editAttendanceForm.date} onChange={e => setEditAttendanceForm({ ...editAttendanceForm, date: e.target.value })} /></div>
            <div className="grid gap-4 sm:grid-cols-2"><div><label className="mb-1.5 block text-sm font-medium">Check In</label><input type="time" className={inputStyle} value={editAttendanceForm.check_in} onChange={e => setEditAttendanceForm({ ...editAttendanceForm, check_in: e.target.value })} /></div><div><label className="mb-1.5 block text-sm font-medium">Check Out</label><input type="time" className={inputStyle} value={editAttendanceForm.check_out} onChange={e => setEditAttendanceForm({ ...editAttendanceForm, check_out: e.target.value })} /></div></div>
            <div><label className="mb-1.5 block text-sm font-medium">Status</label><select className={inputStyle} value={editAttendanceForm.status} onChange={e => setEditAttendanceForm({ ...editAttendanceForm, status: e.target.value })}><option value="Present">Present</option><option value="Absent">Absent</option><option value="Half Day">Half Day</option><option value="On Leave">On Leave</option></select></div>
            <div><label className="mb-1.5 block text-sm font-medium">Remarks</label><textarea rows={2} className={inputStyle} value={editAttendanceForm.remarks} onChange={e => setEditAttendanceForm({ ...editAttendanceForm, remarks: e.target.value })} /></div>
            <div className="flex justify-end gap-3"><button type="button" className={secondaryButton} onClick={() => setEditingAttendance(null)}>Cancel</button><button disabled={editSaving} className={primaryButton}>{editSaving ? 'Saving...' : 'Save Changes'}</button></div>
          </form>
        </Modal>
      )}

      {/* PAYROLL CREATE / EDIT MODAL */}
      {showPayrollModal && (
        <Modal title={editingPayroll ? 'Edit Payroll' : 'Create Payroll'} onClose={() => { setShowPayrollModal(false); setEditingPayroll(null); setPayrollForm(initialPayrollForm) }}>
          <form onSubmit={handlePayrollSubmit} className="space-y-4">
            <div><label className="mb-1.5 block text-sm font-medium">Employee</label><select required className={inputStyle} value={payrollForm.employee_id} onChange={e => { const employee = activeEmployees.find(item => item.employee_id === e.target.value); setPayrollForm({ ...payrollForm, employee_id: e.target.value, basic_salary: employee?.monthly_salary || payrollForm.basic_salary }) }}><option value="">Select active employee</option>{activeEmployees.map(employee => <option key={employee.id} value={String(employee.id)}>{employee.full_name} ({employee.employee_id})</option>)}</select></div>
            <div className="grid gap-4 sm:grid-cols-2"><div><label className="mb-1.5 block text-sm font-medium">Month</label><select required className={inputStyle} value={payrollForm.month} onChange={e => setPayrollForm({ ...payrollForm, month: e.target.value })}>{Array.from({ length: 12 }, (_, i) => i + 1).map(month => <option key={month} value={String(month)}>{new Date(2000, month - 1, 1).toLocaleString('en-IN', { month: 'long' })}</option>)}</select></div><div><label className="mb-1.5 block text-sm font-medium">Year</label><select required className={inputStyle} value={payrollForm.year} onChange={e => setPayrollForm({ ...payrollForm, year: e.target.value })}>{Array.from({ length: 11 }, (_, i) => new Date().getFullYear() - 5 + i).map(year => <option key={year} value={String(year)}>{year}</option>)}</select></div></div>
            <div><label className="mb-1.5 block text-sm font-medium">Basic Salary (₹)</label><input required type="number" min="0" step="0.01" className={inputStyle} value={payrollForm.basic_salary} onChange={e => setPayrollForm({ ...payrollForm, basic_salary: e.target.value })} /></div>
            <div className="grid gap-4 sm:grid-cols-2"><div><label className="mb-1.5 block text-sm font-medium">Allowances (₹)</label><input type="number" min="0" step="0.01" className={inputStyle} value={payrollForm.allowances} onChange={e => setPayrollForm({ ...payrollForm, allowances: e.target.value })} /></div><div><label className="mb-1.5 block text-sm font-medium">Deductions (₹)</label><input type="number" min="0" step="0.01" className={inputStyle} value={payrollForm.deductions} onChange={e => setPayrollForm({ ...payrollForm, deductions: e.target.value })} /></div></div>
            <p className="rounded-lg bg-gray-50 p-3 text-sm text-gray-600">Net salary = Basic salary + Allowances âˆ’ Deductions. The backend calculates the final amount.</p>
            <div className="flex justify-end gap-3"><button type="button" className={secondaryButton} onClick={() => { setShowPayrollModal(false); setEditingPayroll(null) }}>Cancel</button><button disabled={saving} className={primaryButton}>{saving ? 'Saving...' : editingPayroll ? 'Save Changes' : 'Create Payroll'}</button></div>
          </form>
        </Modal>
      )}

      {/* UPLOAD COMPLIANCE MODAL */}
      {showComplianceModal && (
        <Modal title="Upload Compliance Document" onClose={() => { setShowComplianceModal(false); setComplianceForm(initialComplianceForm) }}>
          <form onSubmit={handleComplianceSubmit} className="space-y-4">
            <div><label className="mb-1.5 block text-sm font-medium">Employee</label><select required className={inputStyle} value={complianceForm.employee_id} onChange={e => setComplianceForm({ ...complianceForm, employee_id: e.target.value })}><option value="">Select employee</option>{activeEmployees.map(employee => <option key={employee.id} value={String(employee.id)}>{employee.full_name} ({employee.employee_id})</option>)}</select></div>
            <div><label className="mb-1.5 block text-sm font-medium">Document Type</label><select className={inputStyle} value={complianceForm.document_type} onChange={e => setComplianceForm({ ...complianceForm, document_type: e.target.value })}><option>Employment Agreement</option><option>Identity Proof</option><option>Tax Document</option><option>Labour Certificate</option><option>Other</option></select></div>
            <div><label className="mb-1.5 block text-sm font-medium">Document Name</label><input required className={inputStyle} placeholder="Enter document name" value={complianceForm.document_name} onChange={e => setComplianceForm({ ...complianceForm, document_name: e.target.value })} /></div>
            <div className="grid gap-4 sm:grid-cols-2"><div><label className="mb-1.5 block text-sm font-medium">Issue Date</label><input type="date" className={inputStyle} value={complianceForm.issue_date} onChange={e => setComplianceForm({ ...complianceForm, issue_date: e.target.value })} /></div><div><label className="mb-1.5 block text-sm font-medium">Expiry Date</label><input type="date" className={inputStyle} value={complianceForm.expiry_date} onChange={e => setComplianceForm({ ...complianceForm, expiry_date: e.target.value })} /></div></div>
            <div><label className="mb-1.5 block text-sm font-medium">Document File</label><input type="file" accept=".pdf,.png,.jpg,.jpeg" className={inputStyle} onChange={e => setComplianceForm({ ...complianceForm, document_file: e.target.files?.[0] || null })} /><p className="mt-1 text-xs text-gray-500">Accepted formats: PDF, PNG, JPG and JPEG.</p></div>
            <div><label className="mb-1.5 block text-sm font-medium">Notes</label><textarea rows={2} className={inputStyle} value={complianceForm.notes} onChange={e => setComplianceForm({ ...complianceForm, notes: e.target.value })} /></div>
            <div className="flex justify-end gap-3"><button type="button" className={secondaryButton} onClick={() => setShowComplianceModal(false)}>Cancel</button><button disabled={saving} className={primaryButton}>{saving ? 'Uploading...' : 'Upload Document'}</button></div>
          </form>
        </Modal>
      )}

      {/* EDIT COMPLIANCE MODAL */}
      {editingDocument && (
        <Modal
          title="Edit Compliance Document"
          onClose={() => setEditingDocument(null)}
        >
          <form onSubmit={handleEditCompliance} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-medium">Employee</label>
              <select
                required
                className={inputStyle}
                value={editComplianceForm.employee_id}
                onChange={e => setEditComplianceForm({
                  ...editComplianceForm,
                  employee_id: e.target.value,
                })}
              >
                <option value="">Select employee</option>
                {employees
                  .filter(employee =>
                    employee.status === 'Active' ||
                    employee.employee_id === editComplianceForm.employee_id
                  )
                  .map(employee => (
                    <option key={employee.id} value={String(employee.id)}>
                      {employee.full_name} ({employee.employee_id})
                    </option>
                  ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium">Document Type</label>
              <select
                className={inputStyle}
                value={editComplianceForm.document_type}
                onChange={e => setEditComplianceForm({
                  ...editComplianceForm,
                  document_type: e.target.value,
                })}
              >
                <option>Employment Agreement</option>
                <option>Identity Proof</option>
                <option>Tax Document</option>
                <option>Labour Certificate</option>
                <option>Other</option>
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium">Document Name</label>
              <input
                required
                className={inputStyle}
                value={editComplianceForm.document_name}
                onChange={e => setEditComplianceForm({
                  ...editComplianceForm,
                  document_name: e.target.value,
                })}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-sm font-medium">
                  Issue Date
                </label>

                <input
                  type="date"
                  className={inputStyle}
                  value={editComplianceForm.issue_date}
                  onChange={e => setEditComplianceForm({
                    ...editComplianceForm,
                    issue_date: e.target.value,
                  })}
                />
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium">
                  Expiry Date
                </label>

                <input
                  type="date"
                  className={inputStyle}
                  value={editComplianceForm.expiry_date}
                  onChange={e => setEditComplianceForm({
                    ...editComplianceForm,
                    expiry_date: e.target.value,
                  })}
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium">
                Replace File (Optional)
              </label>
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg"
                className={inputStyle}
                onChange={e => setEditComplianceForm({
                  ...editComplianceForm,
                  document_file: e.target.files?.[0] || null,
                })}
              />
              <p className="mt-1 text-xs text-gray-500">
                Leave empty to keep the existing file.
              </p>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium">Notes</label>
              <textarea
                rows={3}
                className={inputStyle}
                value={editComplianceForm.notes}
                onChange={e => setEditComplianceForm({
                  ...editComplianceForm,
                  notes: e.target.value,
                })}
              />
            </div>

            <div className="flex justify-end gap-3 pt-3">
              <button
                type="button"
                className={secondaryButton}
                onClick={() => setEditingDocument(null)}
              >
                Cancel
              </button>

              <button disabled={editSaving} className={primaryButton}>
                {editSaving ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}

export default App


