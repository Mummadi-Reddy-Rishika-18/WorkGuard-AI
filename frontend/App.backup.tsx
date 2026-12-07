
import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import {
  LayoutDashboard, Users, CalendarCheck, Wallet, FileCheck,
  Search, Bell, Menu, Plus, CheckCircle, Clock, AlertTriangle,
  X, Upload, ExternalLink, Pencil, Trash2, RefreshCw, Download,
  FileSpreadsheet
} from 'lucide-react'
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
interface DashboardData {
  employees: { total: number; active: number }
  attendance: { present_today: number; absent_today: number }
  payroll: { total_records: number; pending: number; paid: number }
  compliance: { valid: number; expiring_soon: number; expired: number }
}

type Page =
  | 'Dashboard'
  | 'Employees'
  | 'Attendance'
  | 'Leave'
  | 'Payroll'
  | 'Compliance'
  | 'Reports'
const API = '/api'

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
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [editSaving, setEditSaving] = useState(false)

  const [dashboard, setDashboard] = useState<DashboardData | null>(null)
  const [employees, setEmployees] = useState<Employee[]>([])
  const [attendance, setAttendance] = useState<AttendanceRecord[]>([])
  const [leaves, setLeaves] = useState<LeaveRequest[]>([])
  const [showLeaveModal, setShowLeaveModal] = useState(false)
  const [leaveForm, setLeaveForm] = useState(initialLeaveForm)
  const [payroll, setPayroll] = useState<PayrollRecord[]>([])
  const [documents, setDocuments] = useState<ComplianceDocument[]>([])

  const [employeeSearch, setEmployeeSearch] = useState('')
  const [departmentFilter, setDepartmentFilter] = useState('All')
  const [employeeStatusFilter, setEmployeeStatusFilter] = useState('All')
  const [complianceSearch, setComplianceSearch] = useState('')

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

    try {
      const endpoints = [
        `${API}/dashboard/stats/`,
        `${API}/employees/`,
        `${API}/attendance/`,
        `${API}/payroll/`,
        `${API}/compliance/`,
        `${API}/leaves/`,
      ]

      const responses = await Promise.all(endpoints.map(url => fetch(url)))

      for (const response of responses) {
        if (!response.ok) {
          throw new Error(`API request failed: ${response.status}`)
        }
      }

      const [
        dashboardData,
        employeeData,
        attendanceData,
        payrollData,
        complianceData,
        leaveData,
      ] = await Promise.all(responses.map(response => response.json()))

      setDashboard(dashboardData)
      setEmployees(employeeData.employees || [])
      setAttendance(attendanceData.attendance || [])
      setPayroll(payrollData.payroll || [])
      setDocuments(complianceData.documents || [])
      setLeaves(leaveData.leaves || [])
    } catch (error) {
      console.error('Data loading error:', error)
      alert('Unable to load data. Check that the Django backend is running.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  // EMPLOYEE FUNCTIONS

  async function handleEmployeeSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)

    try {
      const isEditing = editingEmployee !== null

      const response = await fetch(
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
      const response = await fetch(`${API}/employees/delete/${employee.id}/`, {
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

  if (
    selectedEmployee.status !== 'Active' &&
    String(selectedEmployee.id) !== editAttendanceForm.employee_id
  ) {
    alert('Please select an active employee.')
    return
  }

  setEditSaving(true)

  try {
    const response = await fetch(
      `${API}/attendance/update/${editingAttendance.id}/`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(editAttendanceForm),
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
  }

  function openEditAttendance(record: AttendanceRecord) {
    setEditingAttendance(record)

    setEditAttendanceForm({
      employee_id: record.employee_id,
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
      employee => employee.employee_id === editAttendanceForm.employee_id
    )

    if (!selectedEmployee) {
      alert('Please select a valid employee.')
      return
    }

    if (
      selectedEmployee.status !== 'Active' &&
      selectedEmployee.employee_id !== editingAttendance.employee_id
    ) {
      alert('Please select an active employee.')
      return
    }

    setEditSaving(true)

    try {
      const response = await fetch(
        `${API}/attendance/update/${editingAttendance.id}/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(editAttendanceForm),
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
      const response = await fetch(`${API}/attendance/delete/${record.id}/`, {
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
    const response = await fetch(`${API}/leaves/create/`, {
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
    const response = await fetch(`${API}/leaves/status/${leave.id}/`, {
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
    const response = await fetch(`${API}/leaves/delete/${leave.id}/`, {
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

      const response = await fetch(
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
      const response = await fetch(`${API}/payroll/mark-paid/${record.id}/`, {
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
      const response = await fetch(`${API}/payroll/delete/${record.id}/`, {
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

  function downloadSalarySlip(record: PayrollRecord) {
    window.open(
      `${API}/payroll/salary-slip/${record.id}/`,
      '_blank',
      'noopener,noreferrer'
    )
  }
  function downloadReport(reportType: string, format: 'pdf' | 'excel') {
  const link = document.createElement('a')
  link.href = `${API}/reports/${reportType}/${format}/`
  link.download = `${reportType}_report.${format === 'pdf' ? 'pdf' : 'xlsx'}`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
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

      const response = await fetch(`${API}/compliance/create/`, {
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

      const response = await fetch(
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
      const response = await fetch(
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

  
  const navigation: { name: Page; icon: typeof LayoutDashboard }[] = [
    { name: 'Dashboard', icon: LayoutDashboard },
    { name: 'Employees', icon: Users },
    { name: 'Attendance', icon: CalendarCheck },
    { name: 'Leave', icon: CalendarCheck },
    { name: 'Payroll', icon: Wallet },
    { name: 'Compliance', icon: FileCheck },
    { name: 'Reports', icon: FileSpreadsheet },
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
              {navigation.map(item => {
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

              <button className="rounded-lg p-2 text-gray-500 hover:bg-gray-100">
                <Bell size={20} />
              </button>

              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-100 text-sm font-bold text-blue-700">
                A
              </div>
            </div>
          </header>

          <div className="p-5 md:p-8">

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
                    subtitle={`${todayPresent} present · ${todayAbsent} absent`}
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
          </div>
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
            <div>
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
            </div>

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
            <p className="rounded-lg bg-gray-50 p-3 text-sm text-gray-600">Net salary = Basic salary + Allowances − Deductions. The backend calculates the final amount.</p>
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

export default App
