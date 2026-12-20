import { lazy, Suspense, useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { motion } from "framer-motion";
import {
  Activity, AlertTriangle, ArrowDownRight, ArrowUpRight, Bot, Check, ChevronDown,
  CircleHelp, Cpu, Factory, Gauge, LayoutDashboard, Radio, RefreshCw, RotateCcw,
  Settings2, ShieldCheck, Siren, Wifi, Wrench, X, Zap,
} from "lucide-react";
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { api, WS_URL } from "./services/api";
import type { Alert, Machine, Workflow } from "./types";

type Page = "overview" | "machines" | "agents" | "maintenance" | "alerts" | "approvals" | "twin" | "settings";

const FactoryScene = lazy(() => import("./components/FactoryScene"));

const navigation: { id: Page; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "overview", label: "Executive overview", icon: LayoutDashboard },
  { id: "machines", label: "Machine monitoring", icon: Gauge },
  { id: "agents", label: "AI agent center", icon: Bot },
  { id: "maintenance", label: "Predictive maintenance", icon: Wrench },
  { id: "alerts", label: "Alert center", icon: Siren },
  { id: "approvals", label: "Human approvals", icon: ShieldCheck },
  { id: "twin", label: "3D digital twin", icon: Factory },
  { id: "settings", label: "System settings", icon: Settings2 },
];

const chartTooltip = {
  contentStyle: { background: "#151b18", border: "1px solid #29342e", borderRadius: 9, color: "#e9f1eb" },
  labelStyle: { color: "#91a097" },
};

function healthColor(score: number) {
  return score < 45 ? "#ff6666" : score < 75 ? "#ffc56d" : "#80ed91";
}

function timeLabel(value?: string) {
  return value ? new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "—";
}

export default function App() {
  const [page, setPage] = useState<Page>("overview");
  const [machines, setMachines] = useState<Machine[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>({});
  const [agentStatus, setAgentStatus] = useState<any[]>([]);
  const [settings, setSettings] = useState<any>(null);
  const [twinState, setTwinState] = useState<any>({ machines: [] });
  const [history, setHistory] = useState<any[]>([]);
  const [selectedMachine, setSelectedMachine] = useState("");
  const [running, setRunning] = useState(false);
  const [connected, setConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [anomaly, setAnomaly] = useState("high_temperature");
  const debounce = useRef<ReturnType<typeof setTimeout> | null>(null);

  const refresh = useCallback(async () => {
    try {
      const [machineData, analyticsData, alertData, workflowData, logData, agentData, settingsData, simulationData, twinData] = await Promise.all([
        api.machines(), api.analytics(), api.alerts(), api.workflows(), api.logs(), api.agentStatus(), api.settings(), api.simulationStatus(), api.digitalTwin(),
      ]);
      setMachines(machineData);
      setAnalytics(analyticsData);
      setAlerts(alertData);
      setWorkflows(workflowData);
      setLogs(logData);
      setAgentStatus(agentData.agents);
      setSettings(settingsData);
      setRunning(simulationData.running);
      setTwinState(twinData);
      if (machineData.length) setSelectedMachine((current) => current || machineData[0].id);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not connect to the FactoryMind API");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); const timer = setInterval(() => void refresh(), 12000); return () => clearInterval(timer); }, [refresh]);

  useEffect(() => {
    let socket: WebSocket | undefined;
    let retry: ReturnType<typeof setTimeout>;
    let disposed = false;
    const connect = () => {
      if (disposed) return;
      socket = new WebSocket(WS_URL);
      socket.onopen = () => setConnected(true);
      socket.onmessage = (event) => {
        const message = JSON.parse(event.data);
        if (message.type === "simulation_status") setRunning(message.running);
        if (message.type === "sensor_reading") {
          setMachines((current) => current.map((item) => item.id === message.machine_id
            ? { ...item, latest_reading: message.reading } : item));
          setTwinState((current: any) => ({
            ...current,
            machines: current.machines.map((item: any) => item.id === message.machine_id
              ? { ...item, latest_reading: message.reading, temperature: message.reading.temperature, vibration: message.reading.vibration }
              : item),
          }));
        }
        if (message.type === "workflow_update" || message.type === "alert_acknowledged" || message.type === "machine_reset") {
          if (debounce.current) clearTimeout(debounce.current);
          debounce.current = setTimeout(() => void refresh(), 250);
        }
      };
      socket.onclose = () => { setConnected(false); if (!disposed) retry = setTimeout(connect, 2500); };
      socket.onerror = () => socket?.close();
    };
    connect();
    return () => { disposed = true; clearTimeout(retry); if (debounce.current) clearTimeout(debounce.current); socket?.close(); };
  }, [refresh]);

  useEffect(() => {
    if (!selectedMachine) return;
    let active = true;
    const loadHistory = () => api.history(selectedMachine).then((data) => { if (active) setHistory(data); }).catch((reason) => setError(reason.message));
    void loadHistory();
    const timer = setInterval(() => void loadHistory(), 5000);
    return () => { active = false; clearInterval(timer); };
  }, [selectedMachine]);

  const pending = workflows.filter((item) => item.state === "AWAITING_APPROVAL");

  async function runAction(action: () => Promise<any>, success: string) {
    try { await action(); await refresh(); setNotice(success); window.setTimeout(() => setNotice(""), 3800); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Action failed"); }
  }

  const trend = history.slice(-20).map((item, index) => ({
    time: item.timestamp ? new Date(item.timestamp).toLocaleTimeString([], { minute: "2-digit", second: "2-digit" }) : `${index}`,
    temperature: item.temperature, vibration: item.vibration, efficiency: item.efficiency,
  }));
  const historyData = history.slice(-12).map((item, index) => ({
    name: index + 1, temperature: item.temperature, vibration: item.vibration,
    efficiency: item.efficiency, timestamp: item.timestamp,
  }));

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><Factory size={21} /></div><div><b>factorymind</b><span>INDUSTRIAL INTELLIGENCE</span></div></div>
        <div className="workspace-label">WORKSPACE</div>
        <button className="factory-select"><span className="status-dot" /> Atlas Manufacturing <ChevronDown size={14} /></button>
        <div className="nav-label">OPERATIONS</div>
        <nav className="nav-list">
          {navigation.map((item) => {
            const Icon = item.icon;
            return <button key={item.id} aria-label={item.label} title={item.label} className={`nav-item ${page === item.id ? "active" : ""}`} onClick={() => setPage(item.id)}>
              <Icon size={17} strokeWidth={1.8} /><span>{item.label}</span>
              {item.id === "approvals" && pending.length > 0 && <span className="nav-count">{pending.length}</span>}
            </button>;
          })}
        </nav>
        <div className="sidebar-bottom">
          <div className="connection-card">
            <div className="connection-title"><span className={`tiny-dot ${connected ? "online" : ""}`} /> Factory link</div>
            <p>{connected ? "Live telemetry connected" : "Connecting to telemetry…"}</p>
            <div className="connection-footer"><span>{connected ? "WEBSOCKET" : "OFFLINE"}</span><span className={connected ? "text-green" : ""}>{connected ? "LIVE" : "RETRYING"}</span></div>
          </div>
          <div className="user-row"><div className="avatar">OP</div><div><b>Factory Operator</b><span>Control room</span></div><CircleHelp size={17} /></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>Factory floor</span><span className="crumb-slash">/</span><b>{navigation.find((item) => item.id === page)?.label}</b></div>
          <div className="top-actions">
            <div className="live-indicator"><span className={`tiny-dot ${connected ? "online" : ""}`} /> {connected ? "LIVE SYSTEM" : "API OFFLINE"}</div>
            <button className="icon-btn" title="Refresh data" onClick={() => void refresh()}><RefreshCw size={16} /></button>
            <div className="top-avatar">OP</div>
          </div>
        </header>
        <div className="content">
          {error && <div className="banner error-banner"><AlertTriangle size={17} /><span>{error}. Start the backend at <code>http://127.0.0.1:8000</code> and retry.</span><button onClick={() => void refresh()}><RefreshCw size={14} /></button></div>}
          {notice && <div className="banner success-banner"><Check size={17} />{notice}</div>}
          {loading && !machines.length ? <div className="loading-state"><div className="loader" /> Loading factory telemetry…</div> : null}
          {!loading && page === "overview" && <Overview machines={machines} analytics={analytics} alerts={alerts} workflows={workflows} history={historyData} onNavigate={setPage} />}
          {page === "machines" && <MachinesPage machines={machines} selected={selectedMachine} select={setSelectedMachine} history={trend} running={running} anomaly={anomaly} setAnomaly={setAnomaly} runAction={runAction} />}
          {page === "agents" && <AgentsPage status={agentStatus} logs={logs} workflows={workflows} />}
          {page === "maintenance" && <MaintenancePage workflows={workflows} />}
          {page === "alerts" && <AlertsPage alerts={alerts} runAction={runAction} />}
          {page === "approvals" && <ApprovalsPage workflows={pending} runAction={runAction} />}
          {page === "twin" && <TwinPage machines={twinState.machines} selected={twinState.machines.find((machine: Machine) => machine.id === selectedMachine)} select={setSelectedMachine} runAction={runAction} />}
          {page === "settings" && <SettingsPage settings={settings} connected={connected} running={running} runAction={runAction} />}
          <footer className="page-footer"><span>FACTORYMIND AI <i>•</i> SMART FACTORY CONTROL PLANE</span><span>SIMULATION ENVIRONMENT <i>•</i> {new Date().getFullYear()}</span></footer>
        </div>
      </main>
    </div>
  );
}

function PageTitle({ eyebrow, title, description, children }: { eyebrow: string; title: string; description: string; children?: ReactNode }) {
  return <div className="page-title-row"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div><div className="title-actions">{children}</div></div>;
}

function MetricCard({ label, value, unit, sub, icon: Icon, tone = "green", trend }: any) {
  return <div className="metric-card"><div className="metric-top"><span>{label}</span><span className={`metric-icon ${tone}`}><Icon size={17} /></span></div>
    <div className="metric-value">{value}<small>{unit}</small></div><div className="metric-sub">{trend !== undefined && <span className={trend >= 0 ? "trend-up" : "trend-down"}>{trend >= 0 ? <ArrowUpRight size={13} /> : <ArrowDownRight size={13} />}{Math.abs(trend)}%</span>}{sub}</div></div>;
}

function Overview({ machines, analytics, alerts, workflows, history, onNavigate }: any) {
  const latest = history.length ? history : [{ time: "—", temperature: 0, vibration: 0, efficiency: 0 }];
  const distribution = [
    { name: "Healthy", value: analytics.healthy_machines ?? 0, color: "#75e98b" },
    { name: "Warning", value: analytics.warning_machines ?? 0, color: "#ffc56d" },
    { name: "Critical", value: analytics.critical_machines ?? 0, color: "#ff6969" },
  ];
  return <>
    <PageTitle eyebrow="FACTORY OPERATIONS / LIVE" title="Executive overview" description="A real-time view of production health, machine performance, and agent activity.">
      <span className="updated-label"><span className="tiny-dot online" /> Updates live</span>
    </PageTitle>
    <div className="metric-grid">
      <MetricCard label="Total machines" value={analytics.total_machines ?? machines.length} sub={`${analytics.active_machines ?? 0} currently operating`} icon={Cpu} />
      <MetricCard label="Factory health" value={analytics.average_health ?? 0} unit="%" sub="Across all production assets" icon={Activity} trend={1.8} />
      <MetricCard label="Production efficiency" value={analytics.production_efficiency ?? 0} unit="%" sub="Average from recent readings" icon={Zap} tone="amber" />
      <MetricCard label="Active alerts" value={analytics.active_alerts ?? 0} sub="Unacknowledged events" icon={Siren} tone={analytics.active_alerts ? "red" : "green"} />
    </div>
    <div className="overview-grid">
      <section className="panel trend-panel">
        <div className="panel-heading"><div><h2>Sensor telemetry</h2><p>Latest readings across selected machine · live stream</p></div><span className="legend-dot"><i /> TEMPERATURE</span></div>
        <div className="chart-wrap chart-large"><ResponsiveContainer width="100%" height="100%"><AreaChart data={latest}>
          <defs><linearGradient id="tempFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#80ed91" stopOpacity={0.23} /><stop offset="95%" stopColor="#80ed91" stopOpacity={0} /></linearGradient></defs>
          <CartesianGrid stroke="#202a24" vertical={false} /><XAxis dataKey="time" tick={{ fill: "#738078", fontSize: 11 }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fill: "#738078", fontSize: 11 }} axisLine={false} tickLine={false} width={34} />
          <Tooltip {...chartTooltip} /><Area type="monotone" dataKey="temperature" name="Temperature °C" stroke="#80ed91" strokeWidth={2} fill="url(#tempFill)" />
        </AreaChart></ResponsiveContainer></div>
        <div className="chart-summary"><span><i className="summary-square green-bg" /> Current mean <b>{analytics.temperature_average ?? 0}°C</b></span><span><i className="summary-square amber-bg" /> Vibration mean <b>{analytics.vibration_average ?? 0} mm/s</b></span><span className="chart-range">LIVE WINDOW</span></div>
      </section>
      <section className="panel health-panel">
        <div className="panel-heading"><div><h2>Machine health</h2><p>Asset condition distribution</p></div><button className="text-button" onClick={() => onNavigate("machines")}>View all <ArrowUpRight size={14} /></button></div>
        <div className="donut-wrap"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={distribution} innerRadius={66} outerRadius={83} dataKey="value" stroke="none" paddingAngle={4}><Cell fill="#75e98b" /><Cell fill="#ffc56d" /><Cell fill="#ff6969" /></Pie><Tooltip {...chartTooltip} /></PieChart></ResponsiveContainer><div className="donut-center"><b>{analytics.total_machines ?? machines.length}</b><span>ASSETS</span></div></div>
        <div className="health-legend">{distribution.map((item: any) => <div key={item.name}><span><i style={{ background: item.color }} />{item.name}</span><b>{item.value}</b></div>)}</div>
      </section>
    </div>
    <div className="metric-charts-grid">
      <section className="panel compact-chart-panel"><div className="panel-heading"><div><h2>Vibration trend</h2><p>Selected machine · mm/s</p></div></div>
        <div className="chart-wrap chart-small"><ResponsiveContainer width="100%" height="100%"><LineChart data={latest}><CartesianGrid stroke="#202a24" vertical={false} /><XAxis dataKey="time" hide /><YAxis tick={{ fill: "#738078", fontSize: 9 }} axisLine={false} tickLine={false} width={30} /><Tooltip {...chartTooltip} /><Line type="monotone" dataKey="vibration" name="Vibration mm/s" stroke="#ffc56d" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer></div>
      </section>
      <section className="panel compact-chart-panel"><div className="panel-heading"><div><h2>Production efficiency</h2><p>Selected machine · percent</p></div></div>
        <div className="chart-wrap chart-small"><ResponsiveContainer width="100%" height="100%"><AreaChart data={latest}><defs><linearGradient id="efficiencyFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#69b7ff" stopOpacity={0.2} /><stop offset="95%" stopColor="#69b7ff" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#202a24" vertical={false} /><XAxis dataKey="time" hide /><YAxis domain={[0, 100]} tick={{ fill: "#738078", fontSize: 9 }} axisLine={false} tickLine={false} width={30} /><Tooltip {...chartTooltip} /><Area type="monotone" dataKey="efficiency" name="Efficiency %" stroke="#69b7ff" strokeWidth={2} fill="url(#efficiencyFill)" /></AreaChart></ResponsiveContainer></div>
      </section>
      <section className="panel compact-chart-panel"><div className="panel-heading"><div><h2>Alert frequency</h2><p>Recorded alerts by machine</p></div></div>
        <div className="chart-wrap chart-small"><ResponsiveContainer width="100%" height="100%"><BarChart data={machines.map((machine: Machine) => ({ name: machine.id.slice(0, 5), alerts: alerts.filter((alert: Alert) => alert.machine_id === machine.id).length }))}><CartesianGrid stroke="#202a24" vertical={false} /><XAxis dataKey="name" tick={{ fill: "#738078", fontSize: 8 }} axisLine={false} tickLine={false} /><YAxis allowDecimals={false} tick={{ fill: "#738078", fontSize: 9 }} axisLine={false} tickLine={false} width={24} /><Tooltip {...chartTooltip} /><Bar dataKey="alerts" name="Alerts" fill="#ff7770" radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div>
      </section>
    </div>
    <div className="section-heading"><div><h2>Production assets</h2><p>Current condition and telemetry snapshot</p></div><button className="text-button" onClick={() => onNavigate("machines")}>Machine center <ArrowUpRight size={14} /></button></div>
    <div className="asset-grid">{machines.map((machine: Machine) => <MachineCard key={machine.id} machine={machine} onClick={() => onNavigate("machines")} />)}</div>
    <div className="overview-grid lower-grid">
      <section className="panel table-panel"><div className="panel-heading"><div><h2>Recent workflows</h2><p>Multi-agent analysis and operator actions</p></div><button className="text-button" onClick={() => onNavigate("agents")}>All activity <ArrowUpRight size={14} /></button></div>
        {workflows.slice(0, 4).map((item: Workflow) => <WorkflowRow key={item.id} workflow={item} />)}
        {!workflows.length && <Empty text="No workflow runs yet. Trigger an analysis from machine monitoring." />}
      </section>
      <section className="panel table-panel"><div className="panel-heading"><div><h2>Priority alerts</h2><p>Latest incidents requiring attention</p></div><button className="text-button" onClick={() => onNavigate("alerts")}>Alert center <ArrowUpRight size={14} /></button></div>
        {alerts.slice(0, 4).map((item: Alert) => <div className="alert-row" key={item.id}><span className={`severity-pill ${item.severity.toLowerCase()}`}>{item.severity}</span><div><b>{item.title}</b><span>{item.machine_id} <i>·</i> {timeLabel(item.created_at)}</span></div></div>)}
        {!alerts.length && <Empty text="No active alerts. Factory conditions are currently clear." />}
      </section>
    </div>
  </>;
}

function MachineCard({ machine, onClick }: { machine: Machine; onClick: () => void }) {
  const reading = machine.latest_reading;
  return <button className="machine-card" onClick={onClick}><div className="machine-card-head"><span className="machine-glyph"><Cpu size={18} /></span><span className={`health-tag ${machine.health_score < 45 ? "critical" : machine.health_score < 75 ? "warning" : ""}`}><i />{machine.health_score < 45 ? "CRITICAL" : machine.health_score < 75 ? "WARNING" : "HEALTHY"}</span></div>
    <b>{machine.id}</b><span className="machine-type">{machine.machine_type}</span>
    <div className="machine-mini-stats"><span><small>TEMP</small><b>{reading?.temperature ?? "—"}°</b></span><span><small>VIBRATION</small><b>{reading?.vibration ?? "—"} <em>mm/s</em></b></span><span><small>EFFICIENCY</small><b>{reading?.efficiency ?? "—"}%</b></span></div>
    <div className="health-meter"><span style={{ width: `${machine.health_score}%`, background: healthColor(machine.health_score) }} /></div>
  </button>;
}

function WorkflowRow({ workflow }: { workflow: Workflow }) {
  return <div className="workflow-row"><div className={`workflow-icon ${workflow.priority.toLowerCase()}`}><Activity size={15} /></div><div className="workflow-info"><b>{workflow.machine_id} <i>·</i> {workflow.decision.replaceAll("_", " ").toLowerCase()}</b><span>{timeLabel(workflow.created_at)} <i>·</i> {workflow.reports?.monitoring?.anomalies?.length ?? 0} anomaly indicators</span></div><span className={`state-pill ${workflow.state.toLowerCase()}`}>{workflow.state.replaceAll("_", " ")}</span></div>;
}

function Empty({ text }: { text: string }) { return <div className="empty-state"><Activity size={18} /><span>{text}</span></div>; }

function MachinesPage({ machines, selected, select, history, running, anomaly, setAnomaly, runAction }: any) {
  const current = machines.find((item: Machine) => item.id === selected);
  return <>
    <PageTitle eyebrow="ASSET INTELLIGENCE" title="Machine monitoring" description="Inspect live sensor telemetry, run an agent analysis, or inject a controlled simulation event.">
      <button className={`button ${running ? "button-muted" : "button-primary"}`} onClick={() => void runAction(running ? api.stop : api.start, running ? "Simulation stopped" : "Simulation started")}>
        {running ? <><Radio size={15} /> Stop simulation</> : <><Activity size={15} /> Start simulation</>}
      </button>
    </PageTitle>
    <div className="simulation-bar"><div className="sim-title"><span className={`tiny-dot ${running ? "online" : ""}`} /><div><b>Factory simulation</b><small>{running ? "Streaming sensor readings over WebSocket" : "Paused · start simulation for live telemetry"}</small></div></div>
      <div className="sim-controls"><select aria-label="Select anomaly" value={anomaly} onChange={(event) => setAnomaly(event.target.value)}><option value="high_temperature">High temperature</option><option value="high_vibration">High vibration</option><option value="pressure_anomaly">Pressure anomaly</option></select>
        <button className="button button-outline" disabled={!selected} onClick={() => void runAction(() => api.inject(selected, anomaly), "Anomaly injected · agent workflow created")}><AlertTriangle size={15} /> Inject anomaly</button>
        <button className="button button-outline" disabled={!selected} onClick={() => void runAction(() => api.analyze(selected), "Full agent analysis completed")}><Bot size={15} /> Run analysis</button>
        <button className="icon-btn" title="Reset selected machine" disabled={!selected} onClick={() => void runAction(() => api.reset(selected), "Machine simulation reset")}><RotateCcw size={15} /></button>
      </div>
    </div>
    <div className="machine-layout"><div className="machine-selector">{machines.map((machine: Machine) => <button key={machine.id} className={`machine-select-row ${selected === machine.id ? "selected" : ""}`} onClick={() => select(machine.id)}><span className="machine-glyph"><Cpu size={17} /></span><span><b>{machine.id}</b><small>{machine.machine_type}</small></span><i style={{ background: healthColor(machine.health_score) }} /></button>)}</div>
      {current ? <div className="panel machine-detail"><div className="detail-heading"><div><div className="eyebrow">MACHINE PROFILE</div><h2>{current.id}</h2><p>{current.machine_type} <span>·</span> <b className={current.operational_status === "RUNNING" ? "text-green" : "text-red"}>{current.operational_status}</b></p></div><span className={`health-tag ${current.health_score < 45 ? "critical" : current.health_score < 75 ? "warning" : ""}`}><i /> Health {current.health_score}%</span></div>
        <div className="sensor-grid">{[
          ["Temperature", current.latest_reading?.temperature, "°C"], ["Vibration", current.latest_reading?.vibration, "mm/s"],
          ["Pressure", current.latest_reading?.pressure, "bar"], ["Motor speed", current.latest_reading?.rpm, "RPM"],
          ["Power draw", current.latest_reading?.power_kw, "kW"], ["Efficiency", current.latest_reading?.efficiency, "%"],
        ].map(([label, value, unit]) => <div className="sensor-card" key={label as string}><span>{label}</span><b>{value ?? "—"}<small>{unit}</small></b></div>)}</div>
        <div className="panel-heading inner-heading"><div><h3>Recent sensor history</h3><p>Latest {history.length} persisted readings</p></div></div>
        <div className="chart-wrap chart-medium"><ResponsiveContainer width="100%" height="100%"><LineChart data={history}><CartesianGrid stroke="#202a24" vertical={false} /><XAxis dataKey="time" tick={{ fill: "#738078", fontSize: 10 }} axisLine={false} tickLine={false} /><YAxis tick={{ fill: "#738078", fontSize: 10 }} axisLine={false} tickLine={false} width={32} /><Tooltip {...chartTooltip} /><Line type="monotone" dataKey="temperature" name="Temperature °C" stroke="#80ed91" dot={false} strokeWidth={2} /><Line type="monotone" dataKey="vibration" name="Vibration mm/s" stroke="#ffc56d" dot={false} strokeWidth={2} /></LineChart></ResponsiveContainer></div>
      </div> : <Empty text="No machines available." />}
    </div>
  </>;
}

function AgentsPage({ status, logs, workflows }: any) {
  const names = [
    ["MonitoringAgent", "Monitoring Agent", "Threshold analysis · sensor quality · health indicators"],
    ["PredictiveIntelligenceAgent", "Predictive Intelligence", "Historical trend analysis · failure patterns · maintenance"],
    ["DecisionMakingAgent", "Decision-Making Agent", "Safety policy · operational impact · action priority"],
    ["ExecutionOrchestrationAgent", "Execution & Orchestration", "Workflow state · event history · human approval gate"],
  ];
  const latest = workflows[0];
  return <>
    <PageTitle eyebrow="MULTI-AGENT SYSTEM" title="AI agent center" description="Specialized agents collaborate in a traceable workflow; outputs are persisted for review." />
    <div className="agent-grid">{names.map(([key, name, description], index) => {
      const agent = status.find((item: any) => item.name === key);
      const output = latest?.reports?.[["monitoring", "prediction", "decision", "execution"][index]];
      return <motion.div key={key} className="panel agent-card" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: index * 0.05 }}>
        <div className="agent-head"><div className={`agent-avatar agent-${index}`}><Bot size={19} /></div><span className="agent-status"><i />{agent?.status ?? "IDLE"}</span></div>
        <h2>{name}</h2><p>{description}</p><div className="agent-current"><span>LATEST OUTPUT</span><b>{output ? (output.status ?? output.priority ?? output.workflow_state ?? "ANALYSIS COMPLETE") : "Awaiting analysis"}</b></div>
      </motion.div>;
    })}</div>
    <div className="section-heading"><div><h2>Agent collaboration timeline</h2><p>Structured messages from the latest workflow correlation</p></div></div>
    <section className="panel timeline-panel">
      {latest?.messages?.map((message: any, index: number) => <div className="timeline-row" key={message.message_id}><div className="timeline-rail"><span>{index + 1}</span><i /></div><div className="timeline-content"><div><b>{message.source_agent}</b><span className="arrow-text">→</span><b>{message.target_agent}</b><span className="state-pill">{message.event_type.replaceAll("_", " ")}</span></div><p>{message.payload?.reasoning ?? message.payload?.decision ?? message.payload?.status ?? "Structured sensor and agent payload exchanged."}</p></div><time>{timeLabel(message.timestamp)}</time></div>)}
      {!latest?.messages?.length && <Empty text="Trigger a machine analysis to see agent-to-agent messages." />}
    </section>
    <div className="section-heading"><div><h2>Execution history</h2><p>Recent agent runs and processing time</p></div></div>
    <div className="panel data-table"><div className="table-header"><span>AGENT</span><span>STATUS</span><span>DURATION</span><span>MACHINE WORKFLOW</span><span>TIME</span></div>
      {logs.slice(0, 12).map((log: any) => <div className="table-row" key={log.id}><b>{log.agent}</b><span className="success-status">COMPLETED</span><span>{log.duration_ms}ms</span><span className="mono">{log.workflow_id.slice(0, 8)}</span><span>{timeLabel(log.created_at)}</span></div>)}
      {!logs.length && <Empty text="Agent execution records will appear here." />}
    </div>
  </>;
}

function MaintenancePage({ workflows }: { workflows: Workflow[] }) {
  const predictive = workflows.filter((workflow) => workflow.reports?.prediction);
  return <>
    <PageTitle eyebrow="CONDITION-BASED CARE" title="Predictive maintenance" description="Explainable risk indicators based on configured thresholds and recent sensor history—not calibrated failure probabilities." />
    <div className="notice-card"><CircleHelp size={17} /><span><b>How to read risk:</b> the 0–100 score is a transparent rules-based simulation index. It is not a real-world probability of equipment failure.</span></div>
    <div className="maintenance-list">{predictive.map((workflow) => {
      const report = workflow.reports.prediction;
      const monitoring = workflow.reports.monitoring;
      return <section className="panel maintenance-card" key={workflow.id}><div className="maintenance-card-top"><div><span className="machine-glyph"><Wrench size={17} /></span><div><h2>{workflow.machine_id}</h2><p>{report.predicted_failure}</p></div></div><span className={`severity-pill ${report.risk_level.toLowerCase()}`}>{report.risk_level} · {report.risk_score}/100</span></div>
        <div className="risk-meter"><span style={{ width: `${report.risk_score}%`, background: healthColor(100 - report.risk_score) }} /></div>
        <div className="maintenance-columns"><div><span className="eyebrow">SUPPORTING EVIDENCE</span><p>{report.reasoning}</p><div className="evidence-chips">{monitoring.anomalies.map((item: string) => <span key={item}>{item}</span>)}</div></div><div><span className="eyebrow">RECOMMENDED ACTION</span><p className="recommendation"><Wrench size={14} /> {report.recommended_maintenance}</p></div></div>
        <div className="knowledge-refs"><span className="eyebrow">KNOWLEDGE REFERENCES · LOCAL KEYWORD RETRIEVAL</span>{workflow.reports.knowledge_references?.length ? workflow.reports.knowledge_references.map((ref: any) => <span key={ref.source}>{ref.source}</span>) : <span>No matching local reference.</span>}</div>
        <div className="workflow-meta">Workflow <code>{workflow.id.slice(0, 8)}</code><span>·</span>{timeLabel(workflow.created_at)}</div>
      </section>;
    })}{!predictive.length && <Empty text="No predictive analyses yet. Run an agent analysis from the machine monitoring page." />}</div>
  </>;
}

function AlertsPage({ alerts, runAction }: any) {
  return <>
    <PageTitle eyebrow="EVENT TRIAGE" title="Alert center" description="Investigate machine events and acknowledge reviewed alerts. Acknowledgement does not clear an equipment fault." />
    <div className="alert-summary"><span><b>{alerts.filter((item: Alert) => !item.acknowledged && item.severity === "CRITICAL").length}</b><small>CRITICAL</small></span><span><b>{alerts.filter((item: Alert) => !item.acknowledged && item.severity === "HIGH").length}</b><small>HIGH PRIORITY</small></span><span><b>{alerts.filter((item: Alert) => !item.acknowledged).length}</b><small>UNACKNOWLEDGED</small></span></div>
    <div className="panel alert-list">{alerts.map((alert: Alert) => <div className={`alert-detail-row ${alert.acknowledged ? "acknowledged" : ""}`} key={alert.id}><div className={`alert-symbol ${alert.severity.toLowerCase()}`}><AlertTriangle size={17} /></div><div className="alert-main"><div><span className={`severity-pill ${alert.severity.toLowerCase()}`}>{alert.severity}</span><b>{alert.title}</b></div><p>{alert.explanation}</p><span className="alert-sub">{alert.machine_id} <i>·</i> {timeLabel(alert.created_at)} {alert.workflow_id && <> <i>·</i> Workflow {alert.workflow_id.slice(0, 8)}</>}</span></div>
      {alert.acknowledged ? <span className="acknowledged-tag"><Check size={14} /> Reviewed</span> : <button className="button button-outline" onClick={() => void runAction(() => api.acknowledge(alert.id), "Alert marked as reviewed")}><Check size={14} /> Acknowledge</button>}</div>)}
      {!alerts.length && <Empty text="No alerts recorded. The system will create an alert when an anomaly is detected." />}
    </div>
  </>;
}

function ApprovalsPage({ workflows, runAction }: any) {
  return <>
    <PageTitle eyebrow="HUMAN-IN-THE-LOOP" title="Human approval center" description="Critical action recommendations remain blocked until an operator approves or rejects them." />
    <div className="safety-banner"><ShieldCheck size={18} /><div><b>Safety interlock active</b><span>No critical action is executed automatically. Approval only changes the local simulation state; this application is not connected to physical controls.</span></div></div>
    <div className="approval-list">{workflows.map((workflow: Workflow) => <section className="panel approval-card" key={workflow.id}><div className="approval-heading"><div className="approval-machine"><span className="machine-glyph"><Cpu size={18} /></span><div><h2>{workflow.machine_id}</h2><p>Critical action request <i>·</i> {timeLabel(workflow.created_at)}</p></div></div><span className="severity-pill critical">CRITICAL</span></div>
      <div className="action-request"><span className="eyebrow">REQUESTED ACTION</span><b>{workflow.decision.replaceAll("_", " ")}</b><p>{workflow.explanation}</p></div>
      <div className="approval-reason"><span className="eyebrow">PREDICTIVE AGENT REASONING</span><p>{workflow.reports?.prediction?.reasoning}</p><span className="risk-inline">Risk index: {workflow.reports?.prediction?.risk_score}/100 · {workflow.reports?.prediction?.predicted_failure}</span></div>
      <details className="report-details"><summary>View all agent reports and exchanged messages <ChevronDown size={14} /></summary><pre>{JSON.stringify({ reports: workflow.reports, messages: workflow.messages }, null, 2)}</pre></details>
      <div className="approval-actions"><button className="button button-danger" onClick={() => void runAction(() => api.approval(workflow.id, false), "Critical action rejected and recorded")}><X size={15} /> Reject action</button><button className="button button-primary" onClick={() => void runAction(() => api.approval(workflow.id, true), "Approval recorded · simulated machine state updated")}><Check size={15} /> Approve simulated action</button></div>
    </section>)}{!workflows.length && <div className="panel empty-approval"><ShieldCheck size={25} /><h2>No pending approvals</h2><p>Critical workflows will appear here for operator review.</p></div>}</div>
  </>;
}

function TwinPage({ machines, selected, select, runAction }: any) {
  return <>
    <PageTitle eyebrow="FACTORY DIGITAL REPRESENTATION" title="3D digital twin" description="Interactive browser-side visualization driven by the backend twin-state API.">
      <button className="button button-outline" onClick={() => void runAction(api.exportTwin, "USD scene exported successfully")}><Factory size={15} /> Export OpenUSD</button>
    </PageTitle>
    <div className="twin-note"><span className="twin-note-icon"><Factory size={18} /></span><span><b>Browser visualization · live API state</b><small>This is not an NVIDIA Omniverse connection. Export USD and open it in Omniverse separately when OpenUSD is installed.</small></span><span className="api-badge"><Wifi size={13} /> API CONNECTED</span></div>
    <section className="panel twin-panel"><div className="twin-toolbar"><span><i className="tiny-dot online" /> PRODUCTION LINE · 5 ASSETS</span><span>Drag to orbit <i>·</i> Scroll to zoom <i>·</i> Click a machine to inspect</span></div><div className="twin-canvas"><Suspense fallback={<div className="loading-state"><div className="loader" /> Loading 3D scene…</div>}><FactoryScene machines={machines} onSelect={select} /></Suspense></div>
      <div className="twin-legend"><span><i className="legend-light healthy" /> Healthy</span><span><i className="legend-light warning" /> Warning</span><span><i className="legend-light critical" /> Critical</span><span className="twin-selection">Selected: <b>{selected?.id ?? "—"}</b></span></div>
      <div className="twin-machine-picker">{machines.map((machine: Machine) => <button key={machine.id} aria-pressed={selected?.id === machine.id} className={selected?.id === machine.id ? "selected" : ""} onClick={() => select(machine.id)}><i style={{ background: healthColor(machine.health_score) }} />{machine.id}<small>{machine.health_score}%</small></button>)}</div>
    </section>
    {selected && <div className="twin-machine-summary">
      <MachineCard machine={selected} onClick={() => {}} />
      <div className="panel twin-info">
        <span className="eyebrow">DIGITAL TWIN STATE</span><h2>{selected.id}</h2><p>{selected.machine_type}</p>
        <div className="sensor-grid compact">
          <div><span>Temperature</span><b>{selected.latest_reading?.temperature ?? "—"}°C</b></div>
          <div><span>Vibration</span><b>{selected.latest_reading?.vibration ?? "—"} mm/s</b></div>
          <div><span>Operational</span><b>{selected.operational_status}</b></div>
          <div><span>Visual status</span><b className="text-green">{selected.health_score >= 75 ? "GREEN" : selected.health_score >= 45 ? "AMBER" : "RED"}</b></div>
        </div>
      </div>
    </div>}
  </>;
}

function SettingsPage({ settings, connected, running, runAction }: any) {
  const items = [
    ["Backend API", connected ? "Connected" : "Not connected", connected],
    ["Database", settings?.database ?? "—", Boolean(settings?.database)],
    ["Inference provider", settings?.ai_inference ?? "—", settings?.nim_configured],
    ["NVIDIA NIM credentials", settings?.nim_configured ? "Configured (key hidden)" : "Not configured · local rules", settings?.nim_configured],
    ["Nemotron model", settings?.nim_model ?? "—", settings?.nim_configured],
    ["NeMo Agent Toolkit", settings?.nemo_agent_toolkit?.provider ?? "—", false],
    ["Embedding service", settings?.embedding_provider ?? "—", false],
    ["Omniverse connection", settings?.omniverse_connection ?? "—", false],
  ];
  return <>
    <PageTitle eyebrow="RUNTIME CONFIGURATION" title="System settings" description="Inspect service readiness and integration configuration. Secret values are never sent to this page." />
    <div className="settings-grid"><section className="panel settings-panel"><div className="panel-heading"><div><h2>Service connectivity</h2><p>Configuration status reported by the backend</p></div><RefreshCw size={16} className="muted-icon" /></div>
      {items.map(([label, value, active]) => <div className="setting-row" key={label as string}><span className="setting-indicator" style={{ background: active ? "#75e98b" : "#66726a" }} /><div><b>{label}</b><small>{value as string}</small></div><span className={`integration-tag ${active ? "configured" : ""}`}>{active ? "READY" : "OPTIONAL"}</span></div>)}
    </section><section className="panel settings-panel"><div className="panel-heading"><div><h2>Simulation controls</h2><p>Local demonstration environment</p></div><Activity size={17} className="muted-icon" /></div>
      <div className="setting-description"><span><b>Factory sensor loop</b><small>Continuous simulated readings over WebSocket.</small></span><button className={`toggle ${running ? "on" : ""}`} role="switch" aria-checked={running} aria-label="Toggle simulation" onClick={() => void runAction(running ? api.stop : api.start, running ? "Simulation stopped" : "Simulation started")}><i /></button></div>
      <div className="setting-description"><span><b>Approval safety gate</b><small>Critical actions always require explicit operator approval.</small></span><span className="locked-tag"><ShieldCheck size={14} /> ALWAYS ON</span></div>
      <div className="integration-callout"><Zap size={17} /><div><b>Local-first by design</b><p>Without NVIDIA credentials, explainable threshold and trend rules power predictions. NIM errors are surfaced explicitly; no external success is fabricated.</p></div></div>
    </section></div>
    <div className="settings-footer"><CircleHelp size={15} /> Configure backend values in <code>backend/.env</code>. Never put secrets in frontend variables.</div>
  </>;
}
