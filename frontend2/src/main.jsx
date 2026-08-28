import React, { useEffect, useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './styles.css'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'
const riskMeta = {
  critical: { label: 'Critical', color: '#ef5b67' },
  high: { label: 'High', color: '#f39b45' },
  medium: { label: 'Medium', color: '#e4bd52' },
  low: { label: 'Low', color: '#4fc4a1' },
}
const caseLabels = { rape: 'Rape / gang rape', murder: 'Murder / grievous hurt', arson: 'Arson', caste_violence: 'Caste-based violence', witness: 'Witness intimidation', sc_st: 'SC/ST atrocities', other: 'Other' }

async function request(path, options = {}, token) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(options.headers || {}) },
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.detail || data.error || 'Request failed')
  return data
}

function Login({ onLogin }) {
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')
  const submit = async (event) => {
    event.preventDefault(); setError('')
    try { const data = await request('/token/', { method: 'POST', body: JSON.stringify({ username, password }) }); onLogin(data.access) }
    catch (err) { setError(err.message) }
  }
  return <main className="login-page"><div className="login-card"><div className="brand-mark">✦</div><p className="eyebrow">NATIONAL HUMAN ASSISTANCE AUTHORITY</p><h1>Care intelligence,<br /><span>with humanity.</span></h1><p className="muted">Securely monitor distress signals and coordinate timely support for vulnerable citizens.</p><form onSubmit={submit}><label>Username<input value={username} onChange={e => setUsername(e.target.value)} /></label><label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} /></label>{error && <div className="error">{error}</div>}<button className="primary full">Sign in to monitor <span>→</span></button></form><small>Demo access: admin / admin123</small></div><div className="login-art"><div className="orb orb-one" /><div className="orb orb-two" /><div className="quote">“The first step toward care is noticing.”<small>NHAA CARE OPERATIONS</small></div></div></main>
}

function App() {
  const [token, setToken] = useState(localStorage.getItem('nhaa_token'))
  if (!token) return <Login onLogin={value => { localStorage.setItem('nhaa_token', value); setToken(value) }} />
  return <Dashboard token={token} onLogout={() => { localStorage.removeItem('nhaa_token'); setToken(null) }} />
}

function Dashboard({ token, onLogout }) {
  const [tab, setTab] = useState('Overview')
  const [stats, setStats] = useState(null)
  const [victims, setVictims] = useState([])
  const [alerts, setAlerts] = useState([])
  const [selected, setSelected] = useState(null)
  const [filters, setFilters] = useState({ risk: '', district: '' })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true); setError('')
    try {
      const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value)).toString()
      const [dashboard, people, notices] = await Promise.all([request('/dashboard/', {}, token), request(`/victims/${query ? `?${query}` : ''}`, {}, token), request('/alerts/?status=open', {}, token)])
      setStats(dashboard); setVictims(people); setAlerts(notices)
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  useEffect(() => { load() }, [filters.risk, filters.district])

  const riskTotal = stats ? Object.values(stats.risk_distribution).reduce((sum, item) => sum + item, 0) : 0
  const trend = useMemo(() => victims.slice(0, 6), [victims])
  const resolve = async (id) => { await request(`/alerts/${id}/resolve/`, { method: 'POST', body: '{}' }, token); load() }
  const viewVictim = async (victim) => { setSelected({ ...victim, trend: await request(`/victims/${victim.id}/trend/`, {}, token) }) }

  return <div className="app-shell"><aside><div className="side-brand"><div className="brand-mark small">✦</div><div><b>NHAA</b><small>CARE MONITOR</small></div></div><nav>{[['Overview', '◈'], ['People at risk', '◎'], ['Alerts', '⊙']].map(([name, icon]) => <button className={tab === name ? 'active' : ''} onClick={() => setTab(name)} key={name}><i>{icon}</i>{name}{name === 'Alerts' && alerts.length > 0 && <em>{alerts.length}</em>}</button>)}</nav><div className="side-footer"><div className="status-dot" />Systems operational<button onClick={onLogout} className="logout">Sign out</button></div></aside><section className="content"><header><div><p className="eyebrow">CARE OPERATIONS / INDIA</p><h2>{tab === 'Overview' ? 'Good morning, Admin' : tab}</h2></div><div className="header-actions"><span className="date">{new Date().toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}</span><div className="avatar">A</div></div></header>{error && <div className="error banner">{error}</div>}{tab === 'Overview' && <Overview stats={stats} riskTotal={riskTotal} victims={trend} alerts={alerts} loading={loading} onAlert={resolve} onVictim={viewVictim} />}{tab === 'People at risk' && <People victims={victims} filters={filters} setFilters={setFilters} onVictim={viewVictim} loading={loading} />}{tab === 'Alerts' && <AlertList alerts={alerts} onResolve={resolve} onVictim={viewVictim} />}</section>{selected && <VictimDrawer victim={selected} onClose={() => setSelected(null)} token={token} />}</div>
}

function Overview({ stats, riskTotal, victims, alerts, loading, onAlert, onVictim }) {
  return <>{loading && !stats ? <div className="loading">Loading care intelligence…</div> : <><div className="metric-grid"><Metric title="Active cases" value={stats?.total_victims || 0} note="Across all regions" /><Metric title="Average distress" value={`${stats?.avg_distress_score || 0}`} note="Out of 100" accent /><Metric title="Open alerts" value={stats?.open_alerts || 0} note="Need attention" danger /></div><div className="section-grid"><div className="panel"><div className="panel-head"><div><p className="eyebrow">RISK DISTRIBUTION</p><h3>Current wellbeing signals</h3></div><span className="live"><i /> Live</span></div><div className="risk-chart">{Object.entries(stats?.risk_distribution || {}).map(([risk, count]) => <div className="risk-row" key={risk}><span className="risk-name"><i style={{ background: riskMeta[risk].color }} />{riskMeta[risk].label}</span><div className="bar"><span style={{ width: `${riskTotal ? count / riskTotal * 100 : 0}%`, background: riskMeta[risk].color }} /></div><b>{count}</b></div>)}</div><div className="chart-note"><span>Last 30 days</span><b>Signals are calculated from recent interactions</b></div></div><div className="panel alert-panel"><div className="panel-head"><div><p className="eyebrow">REQUIRES ATTENTION</p><h3>Priority alerts</h3></div><button className="text-button">View all →</button></div>{alerts.slice(0, 3).map(alert => <AlertRow alert={alert} key={alert.id} onResolve={onAlert} onVictim={onVictim} />)}{!alerts.length && <div className="empty">No open alerts. That’s good news.</div>}</div></div><div className="panel table-panel"><div className="panel-head"><div><p className="eyebrow">RECENTLY REGISTERED</p><h3>People at risk</h3></div><button className="text-button">Open directory →</button></div><VictimTable victims={victims} onVictim={onVictim} /></div></>}</>
}

function Metric({ title, value, note, accent, danger }) { return <div className={`metric ${accent ? 'accent' : ''} ${danger ? 'danger' : ''}`}><p>{title}</p><strong>{value}</strong><small>{note}</small></div> }
function AlertRow({ alert, onResolve, onVictim }) { return <div className="alert-row"><div className="alert-icon" style={{ color: riskMeta[alert.risk_level]?.color }}>!</div><div className="alert-info"><b>{alert.victim_name || `Case #${alert.victim}`}</b><span>{alert.message}</span></div><button className="resolve" onClick={() => onResolve(alert.id)}>Resolve</button></div> }
function VictimTable({ victims, onVictim }) { return <div className="table-wrap"><table><thead><tr><th>CASE</th><th>PERSON</th><th>LOCATION</th><th>CASE TYPE</th><th>RISK</th><th /></tr></thead><tbody>{victims.slice(0, 8).map(v => <tr key={v.id} onClick={() => onVictim(v)}><td className="case-id">{v.case_id}</td><td><b>{v.name}</b><small>{v.age} yrs · {v.gender}</small></td><td>{v.district}, {v.state}</td><td>{caseLabels[v.case_type] || v.case_type}</td><td><span className="risk-pill" style={{ color: riskMeta[v.latest_risk]?.color, background: `${riskMeta[v.latest_risk]?.color}18` }}>{riskMeta[v.latest_risk]?.label || v.latest_risk}</span></td><td className="arrow">→</td></tr>)}</tbody></table>{!victims.length && <div className="empty">No cases match these filters.</div>}</div> }
function People({ victims, filters, setFilters, onVictim, loading }) { return <div className="panel directory"><div className="filter-row"><div><p className="eyebrow">CASE DIRECTORY</p><h3>People at risk</h3></div><div className="filters"><input placeholder="Search district…" value={filters.district} onChange={e => setFilters({ ...filters, district: e.target.value })} /><select value={filters.risk} onChange={e => setFilters({ ...filters, risk: e.target.value })}><option value="">All risk levels</option>{Object.keys(riskMeta).map(r => <option key={r} value={r}>{riskMeta[r].label}</option>)}</select></div></div>{loading ? <div className="loading">Loading cases…</div> : <VictimTable victims={victims} onVictim={onVictim} />}</div> }
function AlertList({ alerts, onResolve, onVictim }) { return <div className="panel directory"><div className="panel-head"><div><p className="eyebrow">LIVE QUEUE</p><h3>Open alerts</h3></div><span className="live"><i /> {alerts.length} open</span></div>{alerts.map(alert => <AlertRow alert={alert} key={alert.id} onResolve={onResolve} onVictim={onVictim} />)}{!alerts.length && <div className="empty">All alerts have been resolved.</div>}</div> }
function VictimDrawer({ victim, onClose, token }) { const [message, setMessage] = useState(''); const [reply, setReply] = useState(''); const send = async e => { e.preventDefault(); if (!message.trim()) return; const result = await request('/chat/', { method: 'POST', body: JSON.stringify({ victim_id: victim.id, message }) }, token); setReply(result.reply); setMessage('') }; return <div className="drawer-backdrop" onClick={onClose}><aside className="drawer" onClick={e => e.stopPropagation()}><button className="close" onClick={onClose}>×</button><p className="eyebrow">CASE PROFILE</p><h2>{victim.name}</h2><span className="case-id">{victim.case_id}</span><div className="profile-risk" style={{ borderColor: riskMeta[victim.latest_risk]?.color }}><small>CURRENT DISTRESS</small><strong>{victim.latest_score ?? '—'}<em>/100</em></strong><span style={{ color: riskMeta[victim.latest_risk]?.color }}>{riskMeta[victim.latest_risk]?.label || 'Unknown'} risk</span></div><div className="detail-grid"><div><small>Location</small><b>{victim.district}, {victim.state}</b></div><div><small>Case type</small><b>{caseLabels[victim.case_type] || victim.case_type}</b></div><div><small>Channel</small><b>{victim.registration_channel}</b></div><div><small>Language</small><b>{victim.language}</b></div></div><div className="chat"><p className="eyebrow">ASSISTED CHAT</p>{reply && <div className="bot-reply">{reply}</div>}<form onSubmit={send}><input placeholder="Send a supportive check-in…" value={message} onChange={e => setMessage(e.target.value)} /><button className="primary">Send</button></form></div></aside></div> }

createRoot(document.getElementById('root')).render(<App />)
