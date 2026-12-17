
import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  addEdge,
  Background,
  Controls,
  Handle,
  MiniMap,
  Position,
  ReactFlow,
  useEdgesState,
  useNodesState,
  type Connection,
  type Edge,
  type Node,
  type NodeProps,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'

import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  CirclePlay,
  CirclePause,
  FileCheck2,
  FileText,
  Plus,
  Save,
  Trash2,
  Users,
  Wallet,
  XCircle,
  GitBranch,
  ClipboardCheck,
} from 'lucide-react'

type StepKind =
  | 'employees'
  | 'attendance'
  | 'payroll'
  | 'compliance'
  | 'risk'
  | 'condition'
  | 'review'
  | 'report'

type StepStatus =
  | 'Pending'
  | 'Running'
  | 'Completed'
  | 'Failed'
  | 'Skipped'

type WorkflowData = {
  kind: StepKind
  title: string
  description: string
  status: StepStatus
  result?: string
}

type WorkflowNode = Node<WorkflowData, 'workflowStep'>

type ApiResult = {
  count?: number
  summary?: {
    total_risks?: number
    high?: number
    medium?: number
    low?: number
  }
  risks?: unknown[]
  [key: string]: unknown
}

type ExecutionContext = {
  highRiskCount: number
  shouldReview: boolean
}

type ExecutionOutcome = {
  result: string
  skipped?: boolean
}

const API = '/api'
const STORAGE_KEY = 'workguard_visual_workflow_v1'

const stepCatalog: Record<StepKind, Omit<WorkflowData, 'status'>> = {
  employees: {
    kind: 'employees',
    title: 'Employee Data',
    description: 'Load employee records from WorkGuard AI',
  },
  attendance: {
    kind: 'attendance',
    title: 'Attendance',
    description: 'Review attendance records and daily status',
  },
  payroll: {
    kind: 'payroll',
    title: 'Payroll',
    description: 'Review payroll records and payment status',
  },
  compliance: {
    kind: 'compliance',
    title: 'AI Compliance Check',
    description: 'Review document validity and expiry risks',
  },
  risk: {
    kind: 'risk',
    title: 'Record-Risk Detection',
    description: 'Identify records that may need human review',
  },
  condition: {
    kind: 'condition',
    title: 'Risk Condition',
    description: 'Check whether any high-risk records require review',
  },
  review: {
    kind: 'review',
    title: 'Manual Review',
    description: 'Identify high-risk findings that need a person to review them',
  },
  report: {
    kind: 'report',
    title: 'Report Generation',
    description: 'Generate and download the complete workforce report',
  },
}

const iconFor: Record<StepKind, typeof Users> = {
  employees: Users,
  attendance: Activity,
  payroll: Wallet,
  compliance: FileCheck2,
  risk: AlertTriangle,
  condition: GitBranch,
  review: ClipboardCheck,
  report: BarChart3,
}

const createDefaultNodes = (): WorkflowNode[] => [
  {
    id: 'employees',
    type: 'workflowStep',
    position: { x: 30, y: 70 },
    data: { ...stepCatalog.employees, status: 'Pending' },
  },
  {
    id: 'attendance',
    type: 'workflowStep',
    position: { x: 330, y: 70 },
    data: { ...stepCatalog.attendance, status: 'Pending' },
  },
  {
    id: 'payroll',
    type: 'workflowStep',
    position: { x: 630, y: 70 },
    data: { ...stepCatalog.payroll, status: 'Pending' },
  },
  {
    id: 'compliance',
    type: 'workflowStep',
    position: { x: 930, y: 70 },
    data: { ...stepCatalog.compliance, status: 'Pending' },
  },
  {
    id: 'risk',
    type: 'workflowStep',
    position: { x: 930, y: 300 },
    data: { ...stepCatalog.risk, status: 'Pending' },
  },
  {
    id: 'condition',
    type: 'workflowStep',
    position: { x: 630, y: 300 },
    data: { ...stepCatalog.condition, status: 'Pending' },
  },
  {
    id: 'review',
    type: 'workflowStep',
    position: { x: 330, y: 500 },
    data: { ...stepCatalog.review, status: 'Pending' },
  },
  {
    id: 'report',
    type: 'workflowStep',
    position: { x: 930, y: 520 },
    data: { ...stepCatalog.report, status: 'Pending' },
  },
]

const createDefaultEdges = (): Edge[] => [
  {
    id: 'e-employees-attendance',
    source: 'employees',
    target: 'attendance',
    animated: true,
  },
  {
    id: 'e-attendance-payroll',
    source: 'attendance',
    target: 'payroll',
    animated: true,
  },
  {
    id: 'e-payroll-compliance',
    source: 'payroll',
    target: 'compliance',
    animated: true,
  },
  {
    id: 'e-compliance-risk',
    source: 'compliance',
    target: 'risk',
    animated: true,
  },
  {
    id: 'e-risk-condition',
    source: 'risk',
    target: 'condition',
    animated: true,
  },
  {
    id: 'e-condition-review',
    source: 'condition',
    target: 'review',
    animated: true,
    label: 'High risk found',
  },
  {
    id: 'e-condition-report',
    source: 'condition',
    target: 'report',
    animated: true,
    label: 'Continue',
  },
  {
    id: 'e-review-report',
    source: 'review',
    target: 'report',
    animated: true,
  },
]

function WorkflowStepNode({ data, selected }: NodeProps<WorkflowNode>) {
  const Icon = iconFor[data.kind]

  const statusStyles: Record<StepStatus, string> = {
    Pending: 'bg-slate-100 text-slate-600',
    Running: 'bg-blue-100 text-blue-700',
    Completed: 'bg-emerald-100 text-emerald-700',
    Failed: 'bg-red-100 text-red-700',
    Skipped: 'bg-amber-100 text-amber-700',
  }

  const StatusIcon =
    data.status === 'Completed'
      ? CheckCircle2
      : data.status === 'Failed'
        ? XCircle
        : data.status === 'Running'
          ? Activity
          : data.status === 'Skipped'
            ? CirclePause
            : FileText

  return (
    <div
      className={`w-[250px] rounded-xl border bg-white shadow-sm transition ${
        selected
          ? 'border-blue-500 ring-2 ring-blue-100'
          : 'border-slate-200'
      }`}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!h-3 !w-3 !border-2 !border-white !bg-blue-500"
      />

      <div className="flex items-center gap-3 border-b border-slate-100 px-4 py-3">
        <div className="rounded-lg bg-blue-50 p-2 text-blue-700">
          <Icon size={19} />
        </div>

        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-slate-900">
            {data.title}
          </p>
          <p className="text-[11px] text-slate-500">
            WORKGUARD STEP
          </p>
        </div>
      </div>

      <div className="px-4 py-3">
        <p className="min-h-9 text-xs leading-5 text-slate-600">
          {data.description}
        </p>

        <span
          className={`mt-2 inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold ${statusStyles[data.status]}`}
        >
          <StatusIcon size={12} />
          {data.status}
        </span>

        {data.result && (
          <p className="mt-2 break-words text-[11px] font-medium text-slate-600">
            {data.result}
          </p>
        )}
      </div>

      <Handle
        type="source"
        position={Position.Right}
        className="!h-3 !w-3 !border-2 !border-white !bg-blue-500"
      />
    </div>
  )
}

const nodeTypes = {
  workflowStep: WorkflowStepNode,
}

function readSavedWorkflow(): {
  nodes: WorkflowNode[]
  edges: Edge[]
} | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)

    if (!raw) return null

    const parsed = JSON.parse(raw)

    if (
      !Array.isArray(parsed.nodes) ||
      !Array.isArray(parsed.edges)
    ) {
      return null
    }

    return {
      nodes: parsed.nodes,
      edges: parsed.edges,
    }
  } catch {
    return null
  }
}

async function fetchJson(url: string): Promise<ApiResult> {
  const token = sessionStorage.getItem('workguard_token')
  const headers = new Headers()

  if (token) {
    headers.set('Authorization', `Token ${token}`)
  }

  const response = await fetch(url, { headers })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(
      data.error ||
        data.message ||
        `Request failed with status ${response.status}`
    )
  }

  return data as ApiResult
}

function getRecordCount(data: ApiResult, key: string): number {
  const records = data[key]

  return Array.isArray(records) ? records.length : 0
}

function getExecutionOrder(
  nodes: WorkflowNode[],
  edges: Edge[]
): WorkflowNode[] {
  const nodeMap = new Map(nodes.map(node => [node.id, node]))

  const incoming = new Map<string, number>()
  const outgoing = new Map<string, string[]>()

  nodes.forEach(node => {
    incoming.set(node.id, 0)
    outgoing.set(node.id, [])
  })

  edges.forEach(edge => {
    if (
      !nodeMap.has(edge.source) ||
      !nodeMap.has(edge.target)
    ) {
      return
    }

    outgoing.get(edge.source)?.push(edge.target)

    incoming.set(
      edge.target,
      (incoming.get(edge.target) ?? 0) + 1
    )
  })

  const queue = nodes
    .filter(node => incoming.get(node.id) === 0)
    .map(node => node.id)

  const result: WorkflowNode[] = []

  while (queue.length > 0) {
    const id = queue.shift()!
    const node = nodeMap.get(id)

    if (node) result.push(node)

    for (const nextId of outgoing.get(id) ?? []) {
      const remaining = (incoming.get(nextId) ?? 0) - 1

      incoming.set(nextId, remaining)

      if (remaining === 0) {
        queue.push(nextId)
      }
    }
  }

  if (result.length !== nodes.length) {
    throw new Error(
      'Your workflow contains a connection loop. Remove the loop before running.'
    )
  }

  return result
}

async function executeStep(
  kind: StepKind,
  context: ExecutionContext
): Promise<ExecutionOutcome> {
  switch (kind) {
    case 'employees': {
      const data = await fetchJson(`${API}/employees/`)
      const count = getRecordCount(data, 'employees')

      return {
        result: `${count} employee records loaded`,
      }
    }

    case 'attendance': {
      const data = await fetchJson(`${API}/attendance/`)
      const count = getRecordCount(data, 'attendance')

      return {
        result: `${count} attendance records loaded`,
      }
    }

    case 'payroll': {
      const data = await fetchJson(`${API}/payroll/`)

      const records = Array.isArray(data.payroll)
        ? (data.payroll as { status?: string }[])
        : []

      const pending = records.filter(
        record => record.status === 'Pending'
      ).length

      const paid = records.filter(
        record => record.status === 'Paid'
      ).length

      return {
        result: `${records.length} records · ${pending} pending · ${paid} paid`,
      }
    }

    case 'compliance': {
      const data = await fetchJson(`${API}/compliance/`)

      const documents = Array.isArray(data.documents)
        ? (data.documents as { status?: string }[])
        : []

      const valid = documents.filter(
        document => document.status === 'Valid'
      ).length

      const expiring = documents.filter(
        document => document.status === 'Expiring Soon'
      ).length

      const expired = documents.filter(
        document => document.status === 'Expired'
      ).length

      return {
        result: `${documents.length} documents · ${valid} valid · ${expiring} expiring · ${expired} expired`,
      }
    }

    case 'risk': {
      const data = await fetchJson(
        `${API}/reports/risk-detection/`
      )

      const summary = data.summary ?? {}

      context.highRiskCount = summary.high ?? 0

      return {
        result: `${summary.total_risks ?? 0} risks · ${summary.high ?? 0} high · ${summary.medium ?? 0} medium · ${summary.low ?? 0} low`,
      }
    }

    case 'condition': {
      context.shouldReview = context.highRiskCount > 0

      return {
        result: context.shouldReview
          ? `${context.highRiskCount} high-risk findings detected · Manual Review required`
          : 'No high-risk findings · Manual Review will be skipped',
      }
    }

    case 'review': {
      if (!context.shouldReview) {
        return {
          result: 'Skipped because no high-risk findings were detected',
          skipped: true,
        }
      }

      return {
        result: `${context.highRiskCount} high-risk findings identified. Open Record-Risk Detection to review them.`,
      }
    }

    case 'report': {
      const token = sessionStorage.getItem('workguard_token')
      const headers = new Headers()

      if (token) {
        headers.set('Authorization', `Token ${token}`)
      }

      const response = await fetch(
        `${API}/reports/workforce/excel/`,
        { headers }
      )

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))

        throw new Error(
          errorData.error ||
            errorData.message ||
            'Could not generate complete workforce report'
        )
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)

      const link = document.createElement('a')
      link.href = url
      link.download = 'workguard_complete_workforce_report.xlsx'

      document.body.appendChild(link)
      link.click()
      link.remove()

      window.setTimeout(() => {
        window.URL.revokeObjectURL(url)
      }, 1000)

      return {
        result: 'Complete workforce Excel report downloaded · 7 sheets',
      }
    }

    default:
      throw new Error('Unsupported workflow step')
  }
}

export default function WorkflowBuilder() {
  const saved = useMemo(() => readSavedWorkflow(), [])

  const [nodes, setNodes, onNodesChange] =
    useNodesState<WorkflowNode>(
      saved?.nodes ?? createDefaultNodes()
    )

  const [edges, setEdges, onEdgesChange] =
    useEdgesState(saved?.edges ?? createDefaultEdges())

  const [selectedNodeId, setSelectedNodeId] =
    useState<string | null>(null)

  const [isRunning, setIsRunning] = useState(false)

  const [saveMessage, setSaveMessage] = useState(
    'Your workflow is saved in this browser when you click Save.'
  )

  useEffect(() => {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ nodes, edges })
      )
    } catch {
      setSaveMessage('Unable to save workflow in browser storage.')
    }
  }, [nodes, edges])

  const onConnect = useCallback(
    (connection: Connection) => {
      setEdges(current =>
        addEdge(
          { ...connection, animated: true },
          current
        )
      )
    },
    [setEdges]
  )

  const addStep = (kind: StepKind) => {
    const count =
      nodes.filter(node => node.data.kind === kind).length + 1

    const id = `${kind}-${Date.now()}`

    const offset = nodes.length * 34
    const base = stepCatalog[kind]

    const newNode: WorkflowNode = {
      id,
      type: 'workflowStep',
      position: {
        x: 100 + offset,
        y: 420 + (nodes.length % 3) * 30,
      },
      data: {
        ...base,
        title: count > 1 ? `${base.title} ${count}` : base.title,
        status: 'Pending',
      },
    }

    setNodes(current => [...current, newNode])
    setSelectedNodeId(id)
  }

  const selectedNode =
    nodes.find(node => node.id === selectedNodeId) ?? null

  const updateSelected = (
    field: 'title' | 'description',
    value: string
  ) => {
    setNodes(current =>
      current.map(node =>
        node.id === selectedNodeId
          ? {
              ...node,
              data: {
                ...node.data,
                [field]: value,
              },
            }
          : node
      )
    )
  }

  const deleteSelected = () => {
    if (!selectedNodeId) return

    setNodes(current =>
      current.filter(node => node.id !== selectedNodeId)
    )

    setEdges(current =>
      current.filter(
        edge =>
          edge.source !== selectedNodeId &&
          edge.target !== selectedNodeId
      )
    )

    setSelectedNodeId(null)
  }

  const saveWorkflow = () => {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ nodes, edges })
      )

      setSaveMessage(
        `Saved ${nodes.length} steps and ${edges.length} connections in this browser.`
      )
    } catch {
      setSaveMessage('Unable to save workflow.')
    }
  }

  const resetWorkflow = () => {
    if (
      !window.confirm(
        'Load the new conditional workflow? Your current canvas will be replaced.'
      )
    ) {
      return
    }

    setNodes(createDefaultNodes())
    setEdges(createDefaultEdges())
    setSelectedNodeId(null)

    setSaveMessage(
      'Conditional workflow loaded. Click Save to keep it.'
    )
  }

  const runWorkflow = async () => {
    if (isRunning || nodes.length === 0) return

    setIsRunning(true)

    const context: ExecutionContext = {
      highRiskCount: 0,
      shouldReview: false,
    }

    setNodes(current =>
      current.map(node => ({
        ...node,
        data: {
          ...node.data,
          status: 'Pending',
          result: undefined,
        },
      }))
    )

    try {
      const orderedNodes = getExecutionOrder(nodes, edges)

      for (const node of orderedNodes) {
        setNodes(current =>
          current.map(item =>
            item.id === node.id
              ? {
                  ...item,
                  data: {
                    ...item.data,
                    status: 'Running',
                    result: undefined,
                  },
                }
              : item
          )
        )

        try {
          const outcome = await executeStep(
            node.data.kind,
            context
          )

          setNodes(current =>
            current.map(item =>
              item.id === node.id
                ? {
                    ...item,
                    data: {
                      ...item.data,
                      status: outcome.skipped
                        ? 'Skipped'
                        : 'Completed',
                      result: outcome.result,
                    },
                  }
                : item
            )
          )
        } catch (error) {
          const message =
            error instanceof Error
              ? error.message
              : 'Unknown execution error'

          setNodes(current =>
            current.map(item =>
              item.id === node.id
                ? {
                    ...item,
                    data: {
                      ...item.data,
                      status: 'Failed',
                      result: message,
                    },
                  }
                : item
            )
          )

          throw new Error(`${node.data.title}: ${message}`)
        }
      }

      setSaveMessage(
        context.shouldReview
          ? 'Workflow completed. High-risk findings were routed to Manual Review and the workforce report was downloaded.'
          : 'Workflow completed. No high-risk findings were detected, Manual Review was skipped and the workforce report was downloaded.'
      )
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : 'Workflow execution failed.'

      setSaveMessage(`Workflow stopped: ${message}`)
    } finally {
      setIsRunning(false)
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Visual Workflow Builder
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Design and run connected workforce processes with conditional decisions.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={resetWorkflow}
            disabled={isRunning}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            Reset
          </button>

          <button
            onClick={saveWorkflow}
            disabled={isRunning}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <Save size={16} />
            Save workflow
          </button>

          <button
            onClick={runWorkflow}
            disabled={isRunning || nodes.length === 0}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <CirclePlay size={17} />
            {isRunning ? 'Running...' : 'Run workflow'}
          </button>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[230px_minmax(0,1fr)]">
        <aside className="space-y-4 rounded-xl border border-slate-200 bg-white p-4">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Add workflow step
            </h3>

            <p className="mt-1 text-xs text-slate-500">
              Add a step, then connect it on the canvas.
            </p>
          </div>

          <div className="space-y-2">
            {(Object.keys(stepCatalog) as StepKind[]).map(kind => {
              const Icon = iconFor[kind]

              return (
                <button
                  key={kind}
                  onClick={() => addStep(kind)}
                  disabled={isRunning}
                  className="flex w-full items-center gap-2 rounded-lg border border-slate-200 px-3 py-2.5 text-left text-sm font-medium text-slate-700 hover:border-blue-300 hover:bg-blue-50 disabled:opacity-50"
                >
                  <Plus size={15} className="text-blue-600" />
                  <Icon size={16} />
                  {stepCatalog[kind].title}
                </button>
              )
            })}
          </div>

          <div className="border-t border-slate-100 pt-4">
            <h3 className="text-sm font-semibold text-slate-900">
              Selected step
            </h3>

            {selectedNode ? (
              <div className="mt-3 space-y-3">
                <label className="block text-xs font-medium text-slate-600">
                  Step name

                  <input
                    value={selectedNode.data.title}
                    onChange={event =>
                      updateSelected('title', event.target.value)
                    }
                    disabled={isRunning}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm outline-none focus:border-blue-500"
                  />
                </label>

                <label className="block text-xs font-medium text-slate-600">
                  Description

                  <textarea
                    value={selectedNode.data.description}
                    onChange={event =>
                      updateSelected(
                        'description',
                        event.target.value
                      )
                    }
                    rows={3}
                    disabled={isRunning}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm outline-none focus:border-blue-500"
                  />
                </label>

                <button
                  onClick={deleteSelected}
                  disabled={isRunning}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-lg border border-red-200 px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50 disabled:opacity-50"
                >
                  <Trash2 size={15} />
                  Delete selected step
                </button>
              </div>
            ) : (
              <p className="mt-2 text-xs leading-5 text-slate-500">
                Select a node on the canvas to edit or delete it.
              </p>
            )}
          </div>
        </aside>

        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3">
            <div>
              <p className="text-sm font-semibold text-slate-900">
                Workflow canvas
              </p>

              <p className="text-xs text-slate-500">
                Drag nodes to arrange · Drag handles to connect
              </p>
            </div>

            <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
              {nodes.length} steps · {edges.length} connections
            </span>
          </div>

          <div className="h-[680px] w-full">
            <ReactFlow
              nodes={nodes}
              edges={edges}
              nodeTypes={nodeTypes}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              onNodeClick={(_, node) =>
                setSelectedNodeId(node.id)
              }
              onPaneClick={() => setSelectedNodeId(null)}
              fitView
              fitViewOptions={{ padding: 0.2 }}
              minZoom={0.2}
            >
              <Background color="#dbe3ef" gap={18} />
              <Controls />
              <MiniMap nodeStrokeWidth={3} zoomable pannable />
            </ReactFlow>
          </div>
        </section>
      </div>

      <div className="flex items-start gap-2 rounded-xl border border-blue-100 bg-blue-50 p-3 text-xs leading-5 text-blue-800">
        <GitBranch size={16} className="mt-0.5 shrink-0" />

        <p>
          <strong>Conditional execution:</strong> Risk Condition
          checks the high-risk count returned by your Django risk
          detection API. When high-risk findings exist, Manual Review
          is marked Completed and shows the number of findings routed
          for human verification. When no high-risk findings exist,
          Manual Review is marked Skipped. Report Generation downloads
          the complete seven-sheet workforce Excel report.
          Manual Review currently records the routing result; it does
          not assign or notify a human reviewer.
        </p>
      </div>

      <p className="text-xs text-slate-500">
        {saveMessage}
      </p>
    </div>
  )
}
