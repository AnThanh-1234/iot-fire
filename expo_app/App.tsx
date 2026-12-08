import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ActivityIndicator, Alert, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet,
  Text, TextInput, useColorScheme, View,
} from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import Slider from '@react-native-community/slider';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { getState, post, Result, State } from './src/api';
import { dark, light, Theme } from './src/theme';

const DEFAULT_HOST = '172.20.10.6:8090';
const POLL_MS = 700;
const MODE_LABEL: Record<string, string> = {
  off: 'Tắt xung', hold: 'Giữ yên', goto: 'Đang trượt tới góc', sweep_enter: 'Vào quét', sweep: 'Đang quét',
};

async function load<T>(key: string, fallback: T): Promise<T> {
  try {
    const v = await AsyncStorage.getItem(key);
    return v == null ? fallback : (JSON.parse(v) as T);
  } catch {
    return fallback;
  }
}
function save(key: string, v: unknown) {
  AsyncStorage.setItem(key, JSON.stringify(v)).catch(() => {});
}
const pulseMs = (a: number) => 0.5 + (a / 180) * 2;

export default function App() {
  return (
    <SafeAreaProvider>
      <Main />
    </SafeAreaProvider>
  );
}

function Main() {
  const t = useColorScheme() === 'dark' ? dark : light;
  const s = useMemo(() => makeStyles(t), [t]);

  const [host, setHost] = useState(DEFAULT_HOST);
  const [hostDraft, setHostDraft] = useState(DEFAULT_HOST);
  const [st, setSt] = useState<State | null>(null);
  const [online, setOnline] = useState<boolean | null>(null);
  const [lastErr, setLastErr] = useState('');
  const [msg, setMsg] = useState<{ text: string; bad: boolean } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [showSettings, setShowSettings] = useState(false);

  useEffect(() => {
    load('host', DEFAULT_HOST).then((h) => { setHost(h); setHostDraft(h); });
  }, []);

  // ---- đọc trạng thái liên tục
  const hostRef = useRef(host);
  hostRef.current = host;
  useEffect(() => {
    let alive = true;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      try {
        const x = await getState(hostRef.current);
        if (!alive) return;
        setSt(x); setOnline(true); setLastErr('');
      } catch (e) {
        if (!alive) return;
        setOnline(false); setLastErr(String((e as Error).message || e));
      }
      if (alive) timer = setTimeout(tick, POLL_MS);
    };
    tick();
    return () => { alive = false; clearTimeout(timer); };
  }, [host]);

  const run = useCallback(async (path: string, body: object = {}, label?: string): Promise<Result | null> => {
    if (label) setBusy(label);
    try {
      const r = await post(hostRef.current, path, body);
      if (r.error) setMsg({ text: r.error, bad: true });
      else if (label) setMsg({ text: r.out || `${label}: xong`, bad: false });
      return r;
    } catch (e) {
      setMsg({ text: 'Không gửi được lệnh: ' + String((e as Error).message || e), bad: true });
      return null;
    } finally {
      if (label) setBusy(null);
    }
  }, []);

  useEffect(() => {
    if (!msg) return;
    const id = setTimeout(() => setMsg(null), 4000);
    return () => clearTimeout(id);
  }, [msg]);

  const trackerOn = !!st?.tracker.running;

  return (
    <SafeAreaView style={s.root} edges={['top', 'left', 'right']}>
      <StatusBar style={t === dark ? 'light' : 'dark'} />
      {/* ---------- thanh trên cùng: trạng thái + DỪNG ---------- */}
      <View style={s.header}>
        <Pressable style={s.headLeft} onPress={() => setShowSettings((v) => !v)} accessibilityRole="button">
          <Text style={s.title}>Vòi phun · servo</Text>
          <View style={s.row}>
            <View style={[s.dot, { backgroundColor: online ? t.ok : online === false ? t.danger : t.sub }]} />
            <Text style={s.sub} numberOfLines={1}>
              {online ? `Pi ${host}${st?.mock ? ' (giả lập)' : ''}` : online === false ? 'Mất kết nối — chạm để đổi địa chỉ' : 'Đang kết nối…'}
            </Text>
          </View>
        </Pressable>
        <Pressable
          style={({ pressed }) => [s.estop, pressed && { opacity: 0.8 }]}
          onPress={() => run('estop', {}, 'DỪNG')}
          accessibilityRole="button"
          accessibilityLabel="Dừng khẩn: tắt xung servo và dừng chương trình chính"
        >
          <Text style={s.estopText}>DỪNG</Text>
        </Pressable>
      </View>

      {msg && (
        <View style={[s.toast, { backgroundColor: msg.bad ? t.dangerSoft : t.okSoft }]}>
          <Text style={{ color: msg.bad ? t.danger : t.ok, fontWeight: '600' }}>{msg.text}</Text>
        </View>
      )}

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={s.scroll} keyboardShouldPersistTaps="handled">
          {(showSettings || online === false) && (
            <Card t={t} title="Kết nối">
              <Text style={s.sub}>Địa chỉ app trên Pi (điện thoại và Pi phải cùng mạng, ví dụ điểm phát iPhone q).</Text>
              <View style={[s.row, { marginTop: 8, gap: 8 }]}>
                <TextInput
                  style={[s.input, { flex: 1 }]}
                  value={hostDraft}
                  onChangeText={setHostDraft}
                  autoCapitalize="none"
                  autoCorrect={false}
                  keyboardType="url"
                  placeholder="172.20.10.6:8090"
                  placeholderTextColor={t.sub}
                />
                <Btn t={t} label="Lưu" kind="primary" onPress={() => {
                  setHost(hostDraft); save('host', hostDraft); setShowSettings(false); setOnline(null);
                }} />
              </View>
              {online === false && !!lastErr && <Text style={[s.sub, { marginTop: 6 }]}>Lỗi: {lastErr}</Text>}
            </Card>
          )}

          {!st ? (
            <View style={{ padding: 40, alignItems: 'center' }}>
              {online === false ? (
                <Text style={[s.sub, { textAlign: 'center' }]}>
                  Chưa thấy Pi. Kiểm tra Pi đã bật, đã vào cùng mạng, và app trên Pi đang chạy
                  (bash ~/cuoiky/servo_app/chay_app.sh start).
                </Text>
              ) : <ActivityIndicator color={t.accent} />}
            </View>
          ) : (
            <>
              <LiveCard t={t} s={s} st={st} run={run} busy={busy} />
              <ManualCard t={t} s={s} st={st} run={run} locked={trackerOn} />
              <SweepCard t={t} s={s} st={st} run={run} locked={trackerOn} />
              <CalibCard t={t} s={s} st={st} run={run} locked={trackerOn} />
              <TrackerCard t={t} s={s} st={st} run={run} busy={busy} />
              <Text style={[s.sub, { textAlign: 'center', marginVertical: 12 }]}>
                Cập nhật lúc {st.server_time} · app không bao giờ bật bơm
              </Text>
            </>
          )}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

type Run = (path: string, body?: object, label?: string) => Promise<Result | null>;
type CardProps = { t: Theme; s: Styles; st: State; run: Run };

// ------------------------------------------------------------- Đo trực tiếp
function LiveCard({ t, s, st, run, busy }: CardProps & { busy: string | null }) {
  const sv = st.servo, h = st.health;
  const m = st.measure;
  return (
    <Card t={t} title="Đo trực tiếp" right={<Badge t={t} text={MODE_LABEL[sv.mode] ?? sv.mode} tone={sv.pwm_on ? 'accent' : 'sub'} />}>
      <View style={[s.row, { gap: 10 }]}>
        <Gauge t={t} label="PAN · ngang" value={sv.pan} min={sv.limits.pan_min} max={sv.limits.pan_max} on={sv.pwm_on} />
        <Gauge t={t} label="TILT · dọc" value={sv.tilt} min={sv.limits.tilt_min} max={sv.limits.tilt_max} on={sv.pwm_on} />
      </View>
      <Text style={[s.sub, { marginTop: 8 }]}>
        Xung đang phát: PAN {sv.pwm_on ? pulseMs(sv.pan).toFixed(2) + ' ms' : '—'} · TILT {sv.pwm_on ? pulseMs(sv.tilt).toFixed(2) + ' ms' : '—'}
      </Text>

      <View style={[s.row, { gap: 8, marginTop: 10, flexWrap: 'wrap' }]}>
        <Stat t={t} label="Nguồn" value={h.undervolt_now ? 'ĐANG SỤT ÁP' : h.error ? '—' : 'Ổn'} tone={h.undervolt_now ? 'danger' : 'ok'} />
        <Stat t={t} label="Nhiệt CPU" value={h.temp_c != null ? `${h.temp_c} °C` : '—'} tone={(h.temp_c ?? 0) >= 75 ? 'danger' : (h.temp_c ?? 0) >= 65 ? 'warn' : 'ok'} />
        <Stat t={t} label="Mã nguồn" value={h.throttled ?? '—'} tone={h.undervolt_since_boot ? 'warn' : 'ok'} />
      </View>
      {!!h.flags?.length && <Text style={[s.sub, { marginTop: 6 }]}>{h.flags.join(' · ')}</Text>}
      {st.uv_events.length > 0 && (
        <View style={[s.box, { backgroundColor: t.dangerSoft }]}>
          <Text style={{ color: t.danger, fontWeight: '700' }}>Sụt áp đã ghi ({st.uv_events.length})</Text>
          {st.uv_events.slice(-4).reverse().map((e, i) => (
            <Text key={i} style={{ color: t.text, fontSize: 13 }}>
              {e.t} — servo {MODE_LABEL[e.mode] ?? e.mode}, PAN {e.pan}° TILT {e.tilt}°
            </Text>
          ))}
        </View>
      )}

      <View style={[s.row, { marginTop: 12, justifyContent: 'space-between' }]}>
        <Text style={s.h3}>Đo xung trên chân 32/33</Text>
        <Btn t={t} label={busy === 'Đo xung' ? 'Đang đo…' : 'Đo'} onPress={() => run('measure', {}, 'Đo xung')} disabled={!!busy} />
      </View>
      {m && (m.error ? <Text style={{ color: t.danger }}>{m.error}</Text> : (
        <View style={{ marginTop: 4 }}>
          {(['pan', 'tilt'] as const).map((k) => m[k] && (
            <Text key={k} style={{ color: t.text, fontVariant: ['tabular-nums'] }}>
              {k.toUpperCase()}: xung {m[k]!.pulse_ms} ms ≈ {m[k]!.angle_est}° (lệnh {m[k]!.angle_cmd}°)
            </Text>
          ))}
          <Text style={s.sub}>{m.t} · {m.samples} mẫu{m.seconds ? ` trong ${m.seconds}s` : ''}</Text>
        </View>
      ))}
    </Card>
  );
}

// ------------------------------------------------------------- Điều khiển tay
function ManualCard({ t, s, st, run, locked }: CardProps & { locked: boolean }) {
  const sv = st.servo;
  const [pan, setPan] = useState(sv.target[0]);
  const [tilt, setTilt] = useState(sv.target[1]);
  const [speed, setSpeed] = useState(25);
  const dragging = useRef(false);
  const lastSend = useRef(0);

  useEffect(() => {
    if (!dragging.current) { setPan(sv.target[0]); setTilt(sv.target[1]); }
  }, [sv.target[0], sv.target[1]]);

  const send = (p: number, ti: number, force = false) => {
    const now = Date.now();
    if (!force && now - lastSend.current < 160) return;
    lastSend.current = now;
    run('goto', { pan: Math.round(p), tilt: Math.round(ti), speed });
  };
  const nudge = (dpan: number, dtilt: number) => run('nudge', { dpan, dtilt, speed });

  return (
    <Card t={t} title="Điều khiển tay">
      {locked && <Locked t={t} />}
      <SliderRow t={t} label="PAN" value={pan} min={sv.limits.pan_min} max={sv.limits.pan_max} disabled={locked}
        onStart={() => (dragging.current = true)}
        onChange={(v) => { setPan(v); send(v, tilt); }}
        onEnd={(v) => { dragging.current = false; setPan(v); send(v, tilt, true); }} />
      <SliderRow t={t} label="TILT" value={tilt} min={sv.limits.tilt_min} max={sv.limits.tilt_max} disabled={locked}
        onStart={() => (dragging.current = true)}
        onChange={(v) => { setTilt(v); send(pan, v); }}
        onEnd={(v) => { dragging.current = false; setTilt(v); send(pan, v, true); }} />
      <SliderRow t={t} label="Tốc độ" unit="°/s" value={speed} min={5} max={90} disabled={locked}
        onChange={setSpeed} onEnd={setSpeed} />

      <View style={[s.row, { justifyContent: 'center', marginTop: 8 }]}>
        <View style={{ alignItems: 'center', gap: 6 }}>
          <Btn t={t} label="▲ TILT +2" onPress={() => nudge(0, 2)} disabled={locked} />
          <View style={[s.row, { gap: 6 }]}>
            <Btn t={t} label="◀ PAN −5" onPress={() => nudge(-5, 0)} disabled={locked} />
            <Btn t={t} label="⌂" onPress={() => run('home', { speed })} disabled={locked} />
            <Btn t={t} label="PAN +5 ▶" onPress={() => nudge(5, 0)} disabled={locked} />
          </View>
          <Btn t={t} label="▼ TILT −2" onPress={() => nudge(0, -2)} disabled={locked} />
        </View>
      </View>
      <View style={[s.row, { gap: 8, marginTop: 12 }]}>
        <Btn t={t} label="Giữ yên" onPress={() => run('hold', {}, 'Giữ yên')} disabled={locked} grow />
        <Btn t={t} label="Tắt xung" onPress={() => run('release', {}, 'Tắt xung')} grow />
      </View>
      <Text style={[s.sub, { marginTop: 6 }]}>Servo luôn trượt êm tới góc chọn. Vòi bị cấn thì bấm Tắt xung ngay.</Text>
    </Card>
  );
}

// ------------------------------------------------------------- Quét thử
function SweepCard({ t, s, st, run, locked }: CardProps & { locked: boolean }) {
  const [f, setF] = useState<Record<string, string>>({
    pan_min: '45', pan_max: '135', tilt_min: '0', tilt_max: '20', pan_period: '20', tilt_period: '12',
  });
  useEffect(() => { load('sweep', f).then(setF); }, []);
  const upd = (k: string, v: string) => setF((o) => { const n = { ...o, [k]: v }; save('sweep', n); return n; });
  const num = (k: string) => Number(f[k].replace(',', '.'));
  const vPan = (Math.PI * Math.abs(num('pan_max') - num('pan_min'))) / 2 / Math.max(4, num('pan_period'));
  const vTilt = (Math.PI * Math.abs(num('tilt_max') - num('tilt_min'))) / 2 / Math.max(4, num('tilt_period'));
  const fields: [string, string][] = [
    ['pan_min', 'PAN từ'], ['pan_max', 'PAN đến'], ['pan_period', 'Chu kỳ PAN (s)'],
    ['tilt_min', 'TILT từ'], ['tilt_max', 'TILT đến'], ['tilt_period', 'Chu kỳ TILT (s)'],
  ];
  const sweeping = st.servo.mode === 'sweep' || st.servo.mode === 'sweep_enter';
  return (
    <Card t={t} title="Quét thử liên tục" right={sweeping ? <Badge t={t} text="Đang quét" tone="accent" /> : undefined}>
      {locked && <Locked t={t} />}
      <View style={s.grid}>
        {fields.map(([k, label]) => (
          <View key={k} style={s.cell}>
            <Text style={s.label}>{label}</Text>
            <TextInput style={s.input} value={f[k]} onChangeText={(v) => upd(k, v)} keyboardType="numeric" editable={!locked} />
          </View>
        ))}
      </View>
      <Text style={[s.sub, { marginTop: 6 }]}>
        Chạy dạng sin, chậm dần ở hai biên. Tốc độ lớn nhất: PAN {isFinite(vPan) ? vPan.toFixed(0) : '—'}°/s · TILT {isFinite(vTilt) ? vTilt.toFixed(0) : '—'}°/s
      </Text>
      <View style={[s.row, { gap: 8, marginTop: 10 }]}>
        <Btn t={t} kind="primary" label="Bắt đầu quét" grow disabled={locked} onPress={() => {
          const body: Record<string, number> = {};
          for (const [k] of fields) body[k] = num(k);
          if (Object.values(body).some((x) => !isFinite(x))) return Alert.alert('Số không hợp lệ');
          run('sweep', body, 'Quét');
        }} />
        <Btn t={t} label="Dừng quét (giữ)" grow disabled={locked} onPress={() => run('hold', {}, 'Giữ yên')} />
      </View>
    </Card>
  );
}

// ------------------------------------------------------------- Hiệu chỉnh
function CalibCard({ t, s, st, run, locked }: CardProps & { locked: boolean }) {
  const L = st.servo.limits;
  const [lim, setLim] = useState({ ...L });
  useEffect(() => { setLim({ ...L }); }, [L.pan_min, L.pan_max, L.tilt_min, L.tilt_max]);
  const c = st.suggest.constants;
  return (
    <Card t={t} title="Hiệu chỉnh góc">
      {locked && <Locked t={t} />}
      <Text style={s.sub}>Đưa vòi tới từng vị trí bằng Điều khiển tay rồi bấm Lưu. App gợi ý hằng số cho fire_tracker.py (chỉ gợi ý, không tự sửa code).</Text>
      {Object.entries(st.calib_labels).map(([k, label]) => {
        const v = st.calib[k];
        return (
          <View key={k} style={[s.row, s.calibRow]}>
            <View style={{ flex: 1 }}>
              <Text style={{ color: t.text }}>{label}</Text>
              <Text style={s.sub}>{v ? `PAN ${v.pan}° · TILT ${v.tilt}° · ${v.t}` : 'chưa lưu'}</Text>
            </View>
            <Btn t={t} label="Lưu" onPress={() => run('calib', { key: k }, 'Lưu điểm')} disabled={locked} />
          </View>
        );
      })}
      {Object.keys(c).length > 0 && (
        <View style={[s.box, { backgroundColor: t.accentSoft }]}>
          <Text style={[s.h3, { marginBottom: 4 }]}>Gợi ý cho fire_tracker.py</Text>
          {Object.entries(c).map(([k, v]) => (
            <Text key={k} style={{ color: t.text, fontFamily: Platform.select({ ios: 'Menlo', default: 'monospace' }) }}>{k} = {v}</Text>
          ))}
        </View>
      )}
      {st.suggest.notes.map((n, i) => <Text key={i} style={{ color: t.warn, marginTop: 4 }}>• {n}</Text>)}

      <Text style={[s.h3, { marginTop: 14 }]}>Giới hạn an toàn của app</Text>
      <View style={s.grid}>
        {(['pan_min', 'pan_max', 'tilt_min', 'tilt_max'] as const).map((k) => (
          <View key={k} style={[s.cell, { width: '47%' }]}>
            <Text style={s.label}>{k.replace('_', ' ').toUpperCase()}</Text>
            <TextInput style={s.input} keyboardType="numeric" value={String(lim[k])}
              onChangeText={(v) => setLim((o) => ({ ...o, [k]: v as unknown as number }))} />
          </View>
        ))}
      </View>
      <View style={[s.row, { gap: 8, marginTop: 8 }]}>
        <Btn t={t} label="Áp dụng giới hạn" grow onPress={() => run('limits', {
          pan_min: Number(lim.pan_min), pan_max: Number(lim.pan_max), tilt_min: Number(lim.tilt_min), tilt_max: Number(lim.tilt_max),
        }, 'Giới hạn')} />
        <Btn t={t} label="Xoá điểm đã lưu" grow onPress={() => Alert.alert('Xoá các điểm hiệu chỉnh?', '', [
          { text: 'Huỷ', style: 'cancel' },
          { text: 'Xoá', style: 'destructive', onPress: () => run('calib', { key: '_clear' }, 'Xoá điểm') },
        ])} />
      </View>
    </Card>
  );
}

// ------------------------------------------------------------- Chương trình chính
function TrackerCard({ t, s, st, run, busy }: CardProps & { busy: string | null }) {
  const tr = st.tracker;
  const tail = tr.tail.slice(-8);
  const last = [...tr.tail].reverse().find((l) => /Pan \d+/.test(l)) ?? '';
  const fire = /TRACKING|LOCKED/.test(last);
  return (
    <Card t={t} title="Chương trình tìm lửa"
      right={<Badge t={t} text={tr.running ? (fire ? 'Đang bám lửa' : 'Đang chạy') : 'Đang tắt'} tone={tr.running ? (fire ? 'warn' : 'ok') : 'sub'} />}>
      <Text style={s.sub}>Chạy fire_tracker.py với servo PWM phần cứng, LUÔN không bơm. Khi chương trình chạy, app nhả servo để hai bên không giành nhau.</Text>
      <View style={[s.row, { gap: 8, marginTop: 10 }]}>
        <Btn t={t} kind="primary" grow label={busy === 'Bật chương trình' ? 'Đang bật…' : 'Bật (không bơm)'} disabled={tr.running || !!busy}
          onPress={() => run('tracker', { action: 'start' }, 'Bật chương trình')} />
        <Btn t={t} grow label={busy === 'Dừng chương trình' ? 'Đang dừng…' : 'Dừng'} disabled={!tr.running || !!busy}
          onPress={() => run('tracker', { action: 'stop' }, 'Dừng chương trình')} />
      </View>
      {tail.length > 0 && (
        <View style={[s.log, { backgroundColor: t.input }]}>
          {tail.map((l, i) => (
            <Text key={i} style={s.logLine} numberOfLines={2}>{l}</Text>
          ))}
        </View>
      )}
    </Card>
  );
}

// ------------------------------------------------------------- mảnh nhỏ
function Card({ t, title, right, children }: { t: Theme; title: string; right?: React.ReactNode; children: React.ReactNode }) {
  return (
    <View style={{ backgroundColor: t.card, borderRadius: 16, padding: 14, marginBottom: 12, borderWidth: StyleSheet.hairlineWidth, borderColor: t.line }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
        <Text style={{ color: t.text, fontSize: 17, fontWeight: '700' }}>{title}</Text>
        {right}
      </View>
      {children}
    </View>
  );
}

function Btn({ t, label, onPress, disabled, kind, grow }: {
  t: Theme; label: string; onPress: () => void; disabled?: boolean; kind?: 'primary'; grow?: boolean;
}) {
  const primary = kind === 'primary';
  return (
    <Pressable onPress={onPress} disabled={disabled} accessibilityRole="button" accessibilityState={{ disabled }}
      style={({ pressed }) => ({
        flexGrow: grow ? 1 : 0, flexBasis: grow ? 0 : undefined, minHeight: 44, paddingHorizontal: 14,
        borderRadius: 10, alignItems: 'center', justifyContent: 'center',
        backgroundColor: primary ? t.accent : t.accentSoft, opacity: disabled ? 0.4 : pressed ? 0.75 : 1,
      })}>
      <Text style={{ color: primary ? '#fff' : t.accent, fontWeight: '600', fontSize: 15 }}>{label}</Text>
    </Pressable>
  );
}

function Badge({ t, text, tone }: { t: Theme; text: string; tone: 'ok' | 'warn' | 'accent' | 'sub' | 'danger' }) {
  const fg = tone === 'sub' ? t.sub : t[tone];
  const bg = tone === 'ok' ? t.okSoft : tone === 'warn' ? t.warnSoft : tone === 'danger' ? t.dangerSoft : tone === 'accent' ? t.accentSoft : t.input;
  return (
    <View style={{ backgroundColor: bg, borderRadius: 999, paddingHorizontal: 10, paddingVertical: 4 }}>
      <Text style={{ color: fg, fontSize: 13, fontWeight: '600' }}>{text}</Text>
    </View>
  );
}

function Stat({ t, label, value, tone }: { t: Theme; label: string; value: string; tone: 'ok' | 'warn' | 'danger' }) {
  const bg = tone === 'ok' ? t.okSoft : tone === 'warn' ? t.warnSoft : t.dangerSoft;
  return (
    <View style={{ backgroundColor: bg, borderRadius: 10, paddingHorizontal: 10, paddingVertical: 6, flexGrow: 1 }}>
      <Text style={{ color: t.sub, fontSize: 12 }}>{label}</Text>
      <Text style={{ color: t[tone], fontWeight: '700', fontVariant: ['tabular-nums'] }}>{value}</Text>
    </View>
  );
}

function Gauge({ t, label, value, min, max, on }: { t: Theme; label: string; value: number; min: number; max: number; on: boolean }) {
  const frac = Math.max(0, Math.min(1, value / 180));
  const lo = Math.max(0, Math.min(1, min / 180)), hi = Math.max(0, Math.min(1, max / 180));
  return (
    <View style={{ flex: 1, backgroundColor: t.input, borderRadius: 12, padding: 10 }}>
      <Text style={{ color: t.sub, fontSize: 12 }}>{label}</Text>
      <Text style={{ color: on ? t.text : t.sub, fontSize: 28, fontWeight: '700', fontVariant: ['tabular-nums'] }}>{value.toFixed(0)}°</Text>
      <View style={{ height: 8, borderRadius: 4, backgroundColor: t.line, marginTop: 6, overflow: 'hidden' }}>
        <View style={{ position: 'absolute', left: `${lo * 100}%`, width: `${(hi - lo) * 100}%`, top: 0, bottom: 0, backgroundColor: t.accentSoft }} />
        <View style={{ position: 'absolute', left: `${frac * 100}%`, marginLeft: -2, width: 4, top: 0, bottom: 0, backgroundColor: on ? t.accent : t.sub }} />
      </View>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
        <Text style={{ color: t.sub, fontSize: 11 }}>0°</Text>
        <Text style={{ color: t.sub, fontSize: 11 }}>180°</Text>
      </View>
    </View>
  );
}

function SliderRow({ t, label, value, min, max, unit = '°', disabled, onStart, onChange, onEnd }: {
  t: Theme; label: string; value: number; min: number; max: number; unit?: string; disabled?: boolean;
  onStart?: () => void; onChange: (v: number) => void; onEnd: (v: number) => void;
}) {
  return (
    <View style={{ marginTop: 6 }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
        <Text style={{ color: t.text, fontWeight: '600' }}>{label}</Text>
        <Text style={{ color: t.accent, fontWeight: '700', fontVariant: ['tabular-nums'] }}>{Math.round(value)}{unit}</Text>
      </View>
      <Slider
        style={{ height: 40 }}
        minimumValue={min}
        maximumValue={max}
        step={1}
        value={Math.max(min, Math.min(max, value))}
        disabled={disabled}
        minimumTrackTintColor={t.accent}
        maximumTrackTintColor={t.line}
        thumbTintColor={Platform.OS === 'android' ? t.accent : undefined}
        onSlidingStart={onStart}
        onValueChange={onChange}
        onSlidingComplete={onEnd}
      />
    </View>
  );
}

function Locked({ t }: { t: Theme }) {
  return (
    <View style={{ backgroundColor: t.warnSoft, borderRadius: 10, padding: 8, marginBottom: 8 }}>
      <Text style={{ color: t.warn }}>Chương trình tìm lửa đang dùng servo. Dừng nó trước khi điều khiển tay.</Text>
    </View>
  );
}

type Styles = ReturnType<typeof makeStyles>;
function makeStyles(t: Theme) {
  return StyleSheet.create({
    root: { flex: 1, backgroundColor: t.bg },
    header: {
      flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 16, paddingVertical: 10,
      backgroundColor: t.card, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: t.line,
    },
    headLeft: { flex: 1 },
    title: { color: t.text, fontSize: 20, fontWeight: '800' },
    sub: { color: t.sub, fontSize: 13, flexShrink: 1 },
    h3: { color: t.text, fontSize: 15, fontWeight: '700' },
    row: { flexDirection: 'row', alignItems: 'center' },
    dot: { width: 8, height: 8, borderRadius: 4, marginRight: 6 },
    estop: { backgroundColor: t.danger, borderRadius: 12, paddingHorizontal: 18, minHeight: 48, justifyContent: 'center' },
    estopText: { color: '#fff', fontWeight: '800', fontSize: 17, letterSpacing: 1 },
    toast: { marginHorizontal: 16, marginTop: 8, borderRadius: 10, padding: 10 },
    scroll: { padding: 16, paddingBottom: 40 },
    input: {
      backgroundColor: t.input, color: t.text, borderRadius: 10, borderWidth: StyleSheet.hairlineWidth,
      borderColor: t.line, paddingHorizontal: 10, minHeight: 44, fontSize: 16,
    },
    grid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
    cell: { width: '31%', flexGrow: 1 },
    label: { color: t.sub, fontSize: 12, marginBottom: 3 },
    box: { borderRadius: 10, padding: 10, marginTop: 10 },
    calibRow: { gap: 8, paddingVertical: 8, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: t.line },
    log: { borderRadius: 10, padding: 8, marginTop: 10 },
    logLine: { color: t.text, fontSize: 11, fontFamily: Platform.select({ ios: 'Menlo', default: 'monospace' }) },
  });
}
