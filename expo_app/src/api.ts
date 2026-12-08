// Gọi API của servo_app/server.py chạy trên Pi (cổng 8090).

export type Sweep = {
  pan_min: number; pan_max: number; tilt_min: number; tilt_max: number;
  pan_period: number; tilt_period: number;
};
export type Limits = { pan_min: number; pan_max: number; tilt_min: number; tilt_max: number };
export type PulseMeasure = {
  high_pct: number; pulse_ms: number; angle_est: number; angle_cmd: number;
};
export type State = {
  mock: boolean;
  servo: {
    mode: 'off' | 'hold' | 'goto' | 'sweep_enter' | 'sweep';
    pan: number; tilt: number; target: [number, number]; speed: number;
    sweep: Sweep; limits: Limits; pwm_on: boolean;
  };
  health: {
    throttled?: string; flags?: string[]; undervolt_now?: boolean; undervolt_since_boot?: boolean;
    temp_c?: number | null; core_v?: number | null; arm_mhz?: number | null; error?: string;
  };
  uv_events: { t: string; mode: string; pan: number; tilt: number }[];
  tracker: { running: boolean; pid: number | null; tail: string[] };
  calib: Record<string, { pan: number; tilt: number; t: string }>;
  calib_labels: Record<string, string>;
  suggest: { constants: Record<string, number>; notes: string[] };
  measure: null | ({ t: string; samples: number; seconds?: number; error?: string } & {
    pan?: PulseMeasure; tilt?: PulseMeasure;
  });
  server_time: string;
};

export type Result = { ok?: boolean; out?: string; error?: string };

export function baseUrl(host: string): string {
  let h = host.trim().replace(/\/+$/, '');
  if (!/^https?:\/\//.test(h)) h = 'http://' + h;
  if (!/:\d+$/.test(h)) h += ':8090';
  return h;
}

async function withTimeout<T>(p: (signal: AbortSignal) => Promise<T>, ms: number): Promise<T> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), ms);
  try {
    return await p(ctl.signal);
  } finally {
    clearTimeout(timer);
  }
}

export async function getState(host: string): Promise<State> {
  return withTimeout(async (signal) => {
    const r = await fetch(baseUrl(host) + '/api/state', { signal });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return (await r.json()) as State;
  }, 2500);
}

export async function post(host: string, path: string, body: object = {}): Promise<Result> {
  return withTimeout(async (signal) => {
    const r = await fetch(baseUrl(host) + '/api/' + path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal,
    });
    const j = (await r.json().catch(() => ({}))) as Result;
    if (!r.ok && !j.error) j.error = 'HTTP ' + r.status;
    return j;
  }, path === 'tracker' || path === 'measure' ? 40000 : 5000);
}
