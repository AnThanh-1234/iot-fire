"""Bo bao chay: 5 s lien tuc moi bao, moi su co bao dung 1 lan."""

from fireturret.alarm import ALERTED, IDLE, PENDING, AlarmCfg, FireAlarm


def _run(alarm, pattern, t0=0.0, dt=0.05):
    """pattern: list (so_giay, thay_lua). Tra ve (t_cuoi, list hanh dong kem thoi diem)."""
    t, out = t0, []
    for dur, seen in pattern:
        end = t + dur
        while t < end - 1e-9:
            t += dt
            out += [(round(t, 2), a) for a in alarm.update(t, seen)]
    return t, out


def _ids():
    n = iter(range(1000))
    return lambda: f"inc{next(n)}"


def test_khong_bao_truoc_5_giay():
    a = FireAlarm(AlarmCfg(), _ids())
    _, out = _run(a, [(4.8, True)])
    assert out == [] and a.state == PENDING


def test_bao_sau_5_giay_dung_mot_lan():
    a = FireAlarm(AlarmCfg(), _ids())
    _, out = _run(a, [(5.2, True)])
    assert [x[1].kind for x in out] == ["fire"]
    assert 5.0 <= out[0][0] <= 5.15
    _, more = _run(a, [(60, True)], t0=5.2)        # chay tiep 1 phut: khong bao them
    assert more == [] and a.state == ALERTED


def test_lua_thoang_qua_khong_bao():
    a = FireAlarm(AlarmCfg(), _ids())
    _, out = _run(a, [(3, True), (1.5, False), (3, True), (2, False)])
    assert out == [] and a.state == IDLE


def test_chap_chon_ngan_van_tinh_lien_tuc():
    # mat lua 0,5 s (khoi, camera quay) khong lam lai tu dau
    a = FireAlarm(AlarmCfg(), _ids())
    pat = [(1.4, True), (0.5, False)] * 4
    _, out = _run(a, pat)
    assert [x[1].kind for x in out] == ["fire"]


def test_ti_le_qua_thap_khong_bao():
    # nhay 0,3 s thay / 0,9 s khong: ho < gap nhung chi thay 25% thoi gian -> nghi nhieu
    a = FireAlarm(AlarmCfg(), _ids())
    _, out = _run(a, [(0.3, True), (0.9, False)] * 10)
    assert out == []


def test_chap_chon_trong_su_co_khong_gui_trung():
    a = FireAlarm(AlarmCfg(clear_s=30), _ids())
    t, out = _run(a, [(6, True)])
    # lua tat 20 s roi bung lai, nhieu lan: van la 1 su co
    t, more = _run(a, [(20, False), (6, True), (25, False), (3, True)], t0=t)
    assert [x[1].kind for x in out + more] == ["fire"]


def test_het_lua_dong_su_co_roi_bao_su_co_moi():
    a = FireAlarm(AlarmCfg(clear_s=30), _ids())
    t, out = _run(a, [(6, True), (31, False), (6, True)])
    kinds = [(x[1].kind, x[1].incident) for x in out]
    assert kinds == [("fire", "inc0"), ("clear", "inc0"), ("fire", "inc1")]


def test_dem_nguoc_cho_giao_dien():
    a = FireAlarm(AlarmCfg(), _ids())
    _run(a, [(2.0, True)])
    assert 1.9 <= a.seconds_seen(2.0) <= 2.0
