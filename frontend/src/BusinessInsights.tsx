import { useEffect, useState } from 'react'
import { Activity, AlertTriangle, CheckCircle2, Info, RefreshCw, Sparkles } from 'lucide-react'

type Insight = { category: string; severity: 'critical' | 'warning' | 'info' | 'success'; title: string; detail: string; recommendation: string }
type InsightsResponse = { period: { from: string; to: string; days: number }; metrics: { active_products: number; low_stock_products: number; expiring_products: number; expired_products: number; revenue_30_days: number; previous_revenue_30_days: number; revenue_change_percent: number | null; invoices_30_days: number; attendance_rate_percent: number | null; attendance_records: number; expired_documents: number; expiring_documents: number; pending_payroll_records: number; pending_payroll_amount: number }; insights: Insight[] }
const API_BASE = import.meta.env.VITE_API_URL || ''
const money = (value: number) => '₹' + Number(value || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })
const severityStyle: Record<Insight['severity'], string> = { critical: 'border-red-200 bg-red-50 text-red-800', warning: 'border-amber-200 bg-amber-50 text-amber-800', info: 'border-blue-200 bg-blue-50 text-blue-800', success: 'border-emerald-200 bg-emerald-50 text-emerald-800' }
const SeverityIcon = ({ severity }: { severity: Insight['severity'] }) => severity === 'success' ? <CheckCircle2 size={18}/> : severity === 'info' ? <Info size={18}/> : <AlertTriangle size={18}/>;

export default function BusinessInsights() {
  const [data, setData] = useState<InsightsResponse | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  async function load() {
    setLoading(true); setError('')
    try {
      const token = sessionStorage.getItem('workguard_token')
      const endpoint = API_BASE ? `${API_BASE}/dashboard/business-insights/` : '/api/dashboard/business-insights/'
      const response = await fetch(endpoint, { headers: token ? { Authorization: `Token ${token}` } : {} })
      const result = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(result.detail || 'Unable to load business insights.')
      setData(result)
    } catch (e) { setError(e instanceof Error ? e.message : 'Unable to load business insights.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])
  return <section className='space-y-4 rounded-2xl border border-indigo-100 bg-gradient-to-br from-white to-indigo-50/60 p-4 sm:p-5'>
    <div className='flex flex-wrap items-center justify-between gap-3'>
      <div><h3 className='flex items-center gap-2 text-lg font-bold text-gray-900'><Sparkles size={19} className='text-indigo-600'/> Business Intelligence</h3><p className='mt-1 text-xs text-gray-500'>Explainable insights from your recorded business data · Last 30 days</p></div>
      <button type='button' onClick={() => void load()} disabled={loading} className='inline-flex items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 py-2 text-xs font-medium text-gray-700 disabled:opacity-50'><RefreshCw size={14} className={loading ? 'animate-spin' : ''}/>Refresh insights</button>
    </div>
    {loading && <p className='py-4 text-sm text-gray-500'>Analysing your business data…</p>}
    {error && <p className='rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700'>{error}</p>}
    {data && <><div className='grid gap-3 sm:grid-cols-2 xl:grid-cols-4'>
      <Metric label='Revenue · 30 days' value={money(data.metrics.revenue_30_days)} note={data.metrics.revenue_change_percent === null ? 'No previous-period baseline' : `${data.metrics.revenue_change_percent > 0 ? '+' : ''}${data.metrics.revenue_change_percent}% vs previous 30 days}`}/>
      <Metric label='Low-stock products' value={String(data.metrics.low_stock_products)} note={`${data.metrics.active_products} active products`}/>
      <Metric label='Attendance rate' value={data.metrics.attendance_rate_percent === null ? '—' : `${data.metrics.attendance_rate_percent}%`} note={`${data.metrics.attendance_records} recorded entries`}/>
      <Metric label='Pending payroll' value={money(data.metrics.pending_payroll_amount)} note={`${data.metrics.pending_payroll_records} pending records`}/>
    </div>
    <div className='space-y-3'><div className='flex items-center gap-2 text-sm font-semibold text-gray-800'><Activity size={16}/> Recommended actions</div>
      {data.insights.map((insight, index) => <article key={`${insight.category}-${index}`} className={`rounded-xl border p-3 ${severityStyle[insight.severity]}`}><div className='flex items-start gap-3'><SeverityIcon severity={insight.severity}/><div className='min-w-0 flex-1'><div className='flex flex-wrap items-center gap-2'><span className='text-[11px] font-bold uppercase tracking-wide opacity-70'>{insight.category}</span><h4 className='text-sm font-semibold'>{insight.title}</h4></div><p className='mt-1 text-xs opacity-90'>{insight.detail}</p><p className='mt-2 text-xs font-medium'>Suggested action: {insight.recommendation}</p></div></div></article>)}
    </div><p className='text-[11px] text-gray-400'>Insights are rule-based summaries of your records, not guaranteed predictions. Review source records before acting.</p></>}
  </section>
}

function Metric({ label, value, note }: { label: string; value: string; note: string }) {
  return <div className='rounded-xl border border-gray-100 bg-white p-3 shadow-sm'><p className='text-xs text-gray-500'>{label}</p><p className='mt-1 text-xl font-bold text-gray-900'>{value}</p><p className='mt-1 text-[11px] text-gray-500'>{note}</p></div>
}
