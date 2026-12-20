export type Reading = {
  temperature: number;
  vibration: number;
  pressure: number;
  rpm: number;
  power_kw: number;
  efficiency: number;
  timestamp?: string;
};

export type Machine = {
  id: string;
  machine_type: string;
  operational_status: string;
  health_score: number;
  latest_reading: Reading | null;
};

export type Workflow = {
  id: string;
  machine_id: string;
  state: string;
  priority: string;
  decision: string;
  explanation: string;
  requires_human_approval: boolean;
  created_at: string;
  reports: Record<string, any>;
  messages: Array<Record<string, any>>;
  approvals: Array<{ id: string; approved: boolean; actor: string; comment: string; created_at: string }>;
};

export type Alert = {
  id: string;
  workflow_id: string | null;
  machine_id: string;
  severity: string;
  title: string;
  explanation: string;
  acknowledged: boolean;
  created_at: string;
};
