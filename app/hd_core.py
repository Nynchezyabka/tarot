"""Расчёт бодиграфа на Skyfield (эфемериды JPL DE421, файл лежит в папке ephem).

Позиции – геоцентрические видимые эклиптические долготы на дату (эклиптика даты).
Северный узел – истинный, по моменту Луны (r x v). Skyfield узлов не считает, поэтому формула своя.
Дизайн – момент, когда Солнце на 88° дуги раньше, чем при рождении.
Лицензия: Skyfield – MIT, DE421 – открытые данные NASA.
"""
import math
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from skyfield.api import Loader

EPH_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ephem")
EPH_FILE = "de421.bsp"

W = [41, 19, 13, 49, 30, 55, 37, 63, 22, 36, 25, 17, 21, 51, 42, 3, 27, 24, 2, 23, 8, 20, 16, 35, 45, 12, 15, 52, 39, 53, 62, 56, 31, 33, 7, 4, 29, 59, 40, 64, 47, 6, 46, 18, 48, 57, 32, 50, 28, 44, 1, 43, 14, 34, 9, 5, 26, 11, 10, 58, 38, 54, 61, 60]
assert sorted(W) == list(range(1, 65))
C = {'Голова': [64, 61, 63], 'Аджна': [47, 24, 4, 17, 43, 11], 'Горло': [62, 23, 56, 35, 12, 45, 33, 8, 31, 20, 16], 'G': [1, 13, 25, 46, 2, 15, 10, 7], 'Эго': [21, 40, 26, 51], 'Сакральный': [34, 5, 14, 29, 59, 9, 3, 42, 27], 'Эмоциональный': [36, 22, 37, 6, 49, 55, 30], 'Селезёнка': [48, 57, 44, 50, 32, 28, 18], 'Корень': [53, 60, 52, 19, 39, 41, 58, 38, 54]}
G = {g: c for c, l in C.items() for g in l}
assert len(G) == 64
CH = [(1, 8), (2, 14), (3, 60), (4, 63), (5, 15), (6, 59), (7, 31), (9, 52), (10, 20), (10, 34), (10, 57), (11, 56), (12, 22), (13, 33), (16, 48), (17, 62), (18, 58), (19, 49), (20, 34), (20, 57), (21, 45), (23, 43), (24, 61), (25, 51), (26, 44), (27, 50), (28, 38), (29, 46), (30, 41), (32, 54), (34, 57), (35, 36), (37, 40), (39, 55), (42, 53), (47, 64)]
assert len(CH) == 36

# имя планеты -> тело в DE421: Меркурий и Венера – центры, остальные – барицентры
BODIES = {'Солнце': 'sun', 'Луна': 'moon', 'Меркурий': 'mercury', 'Венера': 'venus',
          'Марс': 'mars barycenter', 'Юпитер': 'jupiter barycenter', 'Сатурн': 'saturn barycenter',
          'Уран': 'uranus barycenter', 'Нептун': 'neptune barycenter', 'Плутон': 'pluto barycenter'}
PLANETS = ['Солнце', 'Луна', 'Меркурий', 'Венера', 'Марс', 'Юпитер', 'Сатурн', 'Уран', 'Нептун', 'Плутон']
PL = [('Солнце', 0), ('Земля', None), ('Луна', 1), ('Сев.узел', 11), ('Юж.узел', None), ('Меркурий', 2), ('Венера', 3), ('Марс', 4), ('Юпитер', 5), ('Сатурн', 6), ('Уран', 7), ('Нептун', 8), ('Плутон', 9)]

_eph = None
_ts = None


def _load():
    """Загружает эфемериды из папки программы. В сеть не ходит."""
    global _eph, _ts
    if _eph is None:
        path = os.path.join(EPH_DIR, EPH_FILE)
        if not os.path.exists(path):
            raise FileNotFoundError(f"нет файла эфемерид: {path}")
        loader = Loader(EPH_DIR, verbose=False)
        _eph = loader(EPH_FILE)
        _ts = loader.timescale(builtin=True)
    return _eph, _ts


def delta_t(year):
    """ΔT в секундах по приближению Espenak–Meeus. Точности секунд хватает: Солнце за секунду проходит доли угловой секунды."""
    y = year
    if 1986 <= y < 2005:
        t = y - 2000
        return 63.86 + 0.3345 * t - 0.060374 * t ** 2 + 0.0017275 * t ** 3 + 0.000651814 * t ** 4 + 0.00002373599 * t ** 5
    if 2005 <= y < 2050:
        t = y - 2000
        return 62.92 + 0.32217 * t + 0.005589 * t ** 2
    if 1961 <= y < 1986:
        t = y - 1975
        return 45.45 + 1.067 * t - t ** 2 / 260 - t ** 3 / 718
    if 1941 <= y < 1961:
        t = y - 1950
        return 29.07 + 0.407 * t - t ** 2 / 233 + t ** 3 / 2547
    if 1920 <= y < 1941:
        t = y - 1920
        return 21.20 + 0.84493 * t - 0.076100 * t ** 2 + 0.0020936 * t ** 3
    if 1900 <= y < 1920:
        t = y - 1900
        return -2.79 + 1.494119 * t - 0.0598939 * t ** 2 + 0.0061966 * t ** 3 - 0.000197 * t ** 4
    return 60.0  # до 1900 и после 2050: для бодиграфа разница незначима


def jd_from_utc(u):
    """Юлианская дата из наивного UTC-datetime."""
    y, m = u.year, u.month
    d = u.day + (u.hour + u.minute / 60 + u.second / 3600) / 24
    if m <= 2:
        y, m = y - 1, m + 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5


def utc_from_jd(jd):
    """Наивный UTC-datetime из юлианской даты."""
    jd += 0.5
    z = int(jd)
    f = jd - z
    if z < 2299161:
        a = z
    else:
        alpha = int((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - alpha // 4
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day = b - d - int(30.6001 * e) + f
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    base = datetime(year, month, int(day))
    return base + timedelta(days=day - int(day))


def _tt(jd_ut):
    _, ts = _load()
    return ts.tt_jd(jd_ut + delta_t(utc_from_jd(jd_ut).year) / 86400)


def _ecl(jd_ut, body):
    """Видимая эклиптическая долгота и широта тела относительно Земли, эклиптика даты."""
    eph, _ = _load()
    t = _tt(jd_ut)
    ap = eph['earth'].at(t).observe(eph[body]).apparent()
    lat, lon, dist = ap.ecliptic_latlon(epoch='date')
    return lon.degrees % 360, lat.radians, dist.au


def lon(jd_ut, pid):
    """Долгота по номеру: 0 Солнце, 1 Луна, 2 Меркурий ... 9 Плутон."""
    name = PLANETS[pid]
    return _ecl(jd_ut, BODIES[name])[0]


def north_node(jd_ut):
    """Истинный Северный узел: направление z x (r x v) по положению Луны в эклиптике даты."""
    def vec(j):
        lo, la, r = _ecl(j, 'moon')
        return (r * math.cos(la) * math.cos(math.radians(lo)),
                r * math.cos(la) * math.sin(math.radians(lo)),
                r * math.sin(la))
    dt = 1.0 / 1440  # минута
    r = vec(jd_ut)
    a = vec(jd_ut + dt)
    b = vec(jd_ut - dt)
    v = tuple((a[i] - b[i]) / (2 * dt) for i in range(3))
    h = (r[1] * v[2] - r[2] * v[1], r[2] * v[0] - r[0] * v[2], r[0] * v[1] - r[1] * v[0])
    n = (-h[1], h[0], 0.0)
    return math.degrees(math.atan2(n[1], n[0])) % 360


def gl(x):
    y = (x - 302) % 360
    g = int(y // 5.625)
    return W[g], int((y - g * 5.625) // 0.9375) + 1


def pos(jd):
    r = {}
    for n, p in PL:
        if p is not None and p != 11:  # узел считается отдельно
            r[n] = lon(jd, p)
    r['Земля'] = (r['Солнце'] + 180) % 360
    r['Сев.узел'] = north_node(jd)
    r['Юж.узел'] = (r['Сев.узел'] + 180) % 360
    return {n: r[n] for n, _ in PL}


def jd(u):
    return jd_from_utc(u)


def design(j):
    s = (lon(j, 0) - 88) % 360
    a, b = j - 95, j - 84
    for _ in range(80):
        m = (a + b) / 2
        if ((lon(m, 0) - s + 180) % 360 - 180) < 0:
            a = m
        else:
            b = m
    return (a + b) / 2


def chart(u):
    j = jd(u)
    dj = design(j)
    P = {n: gl(x) for n, x in pos(j).items()}
    D = {n: gl(x) for n, x in pos(dj).items()}
    act = {g for g, _ in P.values()} | {g for g, _ in D.values()}
    ch = [c for c in CH if c[0] in act and c[1] in act]
    adj = {c: set() for c in C}
    for a, b in ch:
        adj[G[a]].add(G[b])
        adj[G[b]].add(G[a])
    de = {c for c in C if adj[c]}
    seen = set()
    comps = []
    for c in de:
        if c in seen:
            continue
        st = [c]
        k = set()
        while st:
            x = st.pop()
            if x in k:
                continue
            k.add(x)
            st += adj[x]
        seen |= k
        comps.append(k)
    thr = next((k for k in comps if 'Горло' in k), set())
    mot = {'Эго', 'Сакральный', 'Эмоциональный', 'Корень'}
    mt = bool(thr & mot)
    if not de:
        t = 'Рефлектор'
    elif 'Сакральный' in de:
        t = 'Манифестирующий генератор' if mt else 'Генератор'
    else:
        t = 'Манифестор' if mt else 'Проектор'
    if not de:
        a = 'Лунный'
    elif 'Эмоциональный' in de:
        a = 'Эмоциональный'
    elif 'Сакральный' in de:
        a = 'Сакральный'
    elif 'Селезёнка' in de:
        a = 'Селезёночный'
    elif 'Эго' in de:
        a = 'Эго'
    elif 'G' in de:
        a = 'Самопроецируемый'
    else:
        a = 'Ментальный'
    du = utc_from_jd(dj)
    return dict(type=t, auth=a, prof=f"{P['Солнце'][1]}/{D['Солнце'][1]}", defn=len(comps),
                centers=sorted(de), open=[c for c in C if c not in de], ch=ch, P=P, D=D,
                cross=(P['Солнце'][0], P['Земля'][0], D['Солнце'][0], D['Земля'][0]),
                dj=(du.year, du.month, du.day, du.hour + du.minute / 60 + du.second / 3600),
                comps=comps, act=act)


def loc(y, m, d, h, mi, tz):
    return datetime(y, m, d, h, mi, tzinfo=ZoneInfo(tz)).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
