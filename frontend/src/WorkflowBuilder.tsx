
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

const API = import.meta.env.VITE_API_URL || '/api'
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
    description: 'Save the workflow summary and open detailed reports from Reports',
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

async function fetchJson(
  url: string,
  options: RequestInit = {}
): Promise<ApiResult> {
  const token = sessionStorage.getItem('workguard_token')
  const headers = new Headers(options.headers)

  if (token) {
    headers.set('Authorization', `Token ${token}`)
  }

  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(url, { ...options, headers })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(
      data.error ||
        data.detail ||
        data.message ||
        `Request failed with status ${response.status}`
    )
  }

  return data as ApiResult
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
  const [workflowId, setWorkflowId] = useState<number | null>(null)
  const [intervalMinutes, setIntervalMinutes] = useState('0')
  const [reviewTasks, setReviewTasks] = useState<Array<{ id: number; title: string; description: string; severity: string; status: string }>>([])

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

  useEffect(() => {
    let active = true
    fetchJson(`${API}/automation/workflows/`)
      .then(data => {
        const savedWorkflows = Array.isArray(data.workflows)
          ? (data.workflows as Array<{ id: number; definition: { nodes?: WorkflowNode[]; edges?: Edge[] }; interval_minutes?: number | null }>)
          : []
        if (!active || savedWorkflows.length === 0) return
        const latest = savedWorkflows[0]
        if (Array.isArray(latest.definition?.nodes) && Array.isArray(latest.definition?.edges)) {
          setWorkflowId(latest.id)
          setNodes(latest.definition.nodes)
          setEdges(latest.definition.edges)
          setIntervalMinutes(String(latest.interval_minutes ?? 0))
          setSaveMessage('Loaded your company-saved workflow from the server.')
        }
      })
      .catch(() => {
        if (active) setSaveMessage('Server automation is unavailable. Your browser copy is still available.')
      })

    fetchJson(`${API}/automation/reviews/`)
      .then(data => {
        if (!active) return
        setReviewTasks(Array.isArray(data.reviews) ? data.reviews as typeof reviewTasks : [])
      })
      .catch(() => undefined)

    return () => { active = false }
  }, [])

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

  const persistWorkflow = async () => {
    const payload = {
      name: 'WorkGuard Workforce Workflow',
      definition: { nodes, edges },
      interval_minutes: intervalMinutes === '0' ? null : Number(intervalMinutes),
    }
    const response = await fetchJson(
      workflowId
        ? `${API}/automation/workflows/${workflowId}/`
        : `${API}/automation/workflows/`,
      {
        method: workflowId ? 'PUT' : 'POST',
        body: JSON.stringify(payload),
      }
    )
    const saved = response.workflow as { id: number } | undefined
    if (!saved?.id) throw new Error('The server did not return a saved workflow ID.')
    setWorkflowId(saved.id)
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ nodes, edges }))
    return saved.id
  }

  const saveWorkflow = async () => {
    try {
      await persistWorkflow()
      setSaveMessage(`Saved ${nodes.length} steps and ${edges.length} connections to your company workspace.`)
    } catch (error) {
      setSaveMessage(error instanceof Error ? error.message : 'Unable to save workflow to the server.')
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
    setNodes(current => current.map(node => ({
      ...node,
      data: { ...node.data, status: 'Running', result: undefined },
    })))
    try {
      const id = await persistWorkflow()
      const response = await fetchJson(`${API}/automation/workflows/${id}/run/`, {
        method: 'POST',
        body: JSON.stringify({}),
      })
      const run = response.run as {
        status: string
        result?: { results?: Array<{ step_id: string; result: string }> }
        error?: string
      }
      if (run.status !== 'Completed') throw new Error(run.error || 'The workflow did not complete.')
      const results = run.result?.results ?? []
      const resultById = new Map(results.map(item => [item.step_id, item.result]))
      setNodes(current => current.map(node => ({
        ...node,
        data: {
          ...node.data,
          status: (resultById.get(node.id) ?? '').startsWith('Skipped:')
            ? 'Skipped'
            : 'Completed',
          result: resultById.get(node.id) ?? 'Completed on the server',
        },
      })))
      const reviewResponse = await fetchJson(`${API}/automation/reviews/`)
      setReviewTasks(Array.isArray(reviewResponse.reviews) ? reviewResponse.reviews as typeof reviewTasks : [])
      setSaveMessage('Workflow completed on the server. Review tasks and run history are saved in your company workspace.')
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Workflow execution failed.'
      setNodes(current => current.map(node => ({
        ...node,
        data: { ...node.data, status: 'Failed', result: message },
      })))
      setSaveMessage(`Workflow stopped: ${message}`)
    } finally {
      setIsRunning(false)
    }
  }

  const completeReview = async (id: number) => {
    try {
      await fetchJson(`${API}/automation/reviews/${id}/complete/`, {
        method: 'POST',
        body: JSON.stringify({}),
      })
      setReviewTasks(current => current.map(task => task.id === id ? { ...task, status: 'Completed' } : task))
    } catch (error) {
      setSaveMessage(error instanceof Error ? error.message : 'Could not complete review task.')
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

          <select
            value={intervalMinutes}
            onChange={event => setIntervalMinutes(event.target.value)}
            disabled={isRunning}
            aria-label="Workflow schedule"
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700"
          >
            <option value="0">Manual only</option>
            <option value="60">Run every hour</option>
            <option value="360">Run every 6 hours</option>
            <option value="1440">Run daily</option>
          </select>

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

      {reviewTasks.length > 0 && (
        <section className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Workflow review tasks</h3>
            <span className="text-xs text-slate-500">{reviewTasks.filter(task => task.status === 'Open').length} open</span>
          </div>
          <div className="space-y-2">
            {reviewTasks.map(task => (
              <div key={task.id} className="flex flex-col gap-3 rounded-lg border border-slate-100 p-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="text-sm font-semibold text-slate-800">{task.title}</p>
                  <p className="mt-1 text-xs text-slate-600">{task.description}</p>
                  <p className="mt-1 text-xs text-slate-500">{task.severity} · {task.status}</p>
                </div>
                {task.status === 'Open' && (
                  <button onClick={() => completeReview(task.id)} className="rounded-lg border border-emerald-200 px-3 py-2 text-xs font-semibold text-emerald-700 hover:bg-emerald-50">
                    Mark reviewed
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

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
          <strong>Workflow execution:</strong> Record-Risk Detection
          checks for expired compliance documents and employee records
          with missing email addresses. Risk Condition routes findings
          to Manual Review when at least one flag is found. A review task
          and company notification are created; manual runs assign the
          task to the person running the workflow, while scheduled runs
          assign it to the workflow creator or company owner. Report
          Generation records a workflow summary. Download detailed
          Excel or PDF reports separately from the Reports page.
        </p>
      </div>

      <p className="text-xs text-slate-500">
        {saveMessage}
      </p>
    </div>
  )
}
