# GeoCoro — Linux側
# 世界と日本の地震情報を集め、緯度経度をLED座標に変換してMCUへ送る。
#   EMSC  : 世界の地震(小さいものまで)   https://www.seismicportal.eu/
#   P2P   : 日本の地震(気象庁の発表、最大震度つき)  https://www.p2pquake.net/
#   USGS  : 世界のM4.5以上               https://earthquake.usgs.gov/
# 同じ地震は1つにまとめ、「いま起きた」ものだけを波紋にする。
# 過去24時間の再生(デモ)は、Web画面のボタンを押したときだけ。
# 4つのRGB LEDで状態を表示する（LED1・2はLinux、LED3・4はMCU）。

import gzip
import json
import math
import re
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from arduino.app_utils import App, Bridge, Leds
from arduino.app_bricks.web_ui import WebUI

# ---- 設定 ----
USE_EMSC, USE_P2P, USE_USGS = True, True, True
EMSC_URL = "https://www.seismicportal.eu/fdsnws/event/1/query?format=json&limit=1000&minmag={minmag}&start={start}"
P2P_URL = "https://api.p2pquake.net/v2/history?codes=551&limit={limit}"
P2P_LIMIT_FIRST = 100  # 起動時は過去24時間をそろえるため多めに
P2P_LIMIT = 20         # 以降は毎分取るので直近だけで足りる(1件に観測点ごとの震度が入っていて大きいため)
USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"

MIN_MAG = 2.0          # これ以上を扱う(日本の震度つきの地震は規模によらず扱う)
LIVE_MIN = 60          # 発生からこの分数以内なら「いま起きた」として波紋を出す。古いものは一覧に足すだけ
DEDUP_SEC = 90         # 発生時刻がこの秒数以内で、
DEDUP_KM = 300         # 震源がこの距離以内なら、同じ地震とみなす

LON_C, LAT_N, LAT_S = 140, 76, -60   # 太平洋中心、北76°〜南60°
COLS, ROWS = 13, 8
POLL_SEC = 60          # 取得の間隔
STEP_SEC = POLL_SEC / 4 # 監視中、RGB LEDを1つずつ消していく間隔(4つ→0で次の取得)
MARK_BLINK_MIN = 10    # 発生からこの分数以内の地震は、震源のマスを点滅
MARK_STEADY_MIN = 60   # この分数以内は点灯(Web画面の「新」と同じ基準)。それ以降は消す
MARK_MIN_MAG = 0.0     # 点滅・点灯で示す最小の規模(0 なら扱う地震すべて)
REPLAY_SEC = 60        # 過去24時間を何秒で再生するか(ボタンを押したときだけ)

# 撮影用シナリオ(Web画面の「撮影シナリオ」ボタン、または POST /shoot)。過去24時間の実データを使う
SHOOT_PICK = "jp"      # 「地震発生」に使う地震。"jp"=日本で最大震度(なければ最大) / "max"=最大の地震
SHOOT_STRONG = True    # True: 選んだ地震の規模によらず、赤を激しく明滅させる
SHOOT_STEPS = {        # 各場面の長さ(秒)
    "lead": 3,         # ① 開始前の通常表示(録画を始める余裕)
    "last_one": 4,     # ② 緑が最後の1個
    "fetch": 2,        # ③ 緑が全消灯(取得中)
    "after": 4,        # ⑥ 終了後の通常表示(緑が全灯)
}
SHOOT_REPLAY_SEC = 20  # ⑤ デモ(青のプログレスバー)の長さ。4等分で1→2→3→4
REPLAY_MIN_MAG = 4.0   # 再生するのはこの規模以上(と日本の震度つき)。小さいものまで流すと点滅だらけになるため

# 赤の警報: 規模か、日本の最大震度(P2Pの値。10=震度1, 20=2, 30=3, 40=4, 45=5弱, 50=5強, 55=6弱, 60=6強, 70=7)
ALARM_MIN_MAG = 4.5      # これ以上で赤(ゆっくり)
ALARM_STRONG_MAG = 6.0   # これ以上で赤(激しく)
ALARM_MIN_SCALE = 10     # 日本で震度1以上なら赤(ゆっくり)。体に感じた地震を見逃さない
ALARM_STRONG_SCALE = 45  # 震度5弱以上で赤(激しく)
ALARM_STRONG_SEC = 10
ALARM_WEAK_SEC = 3

# 色 (r, g, b)。各色オン・オフのみ
OFF, GREEN, RED, BLUE = (0, 0, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1)
JST = timezone(timedelta(hours=9))

ui = WebUI()
stats = {"bytes": 0, "since": time.time()}   # 受信したバイト数(通信量の目安。1時間ごとにログへ)
store = []                 # 過去24時間の地震(まとめ済み)。発生時刻の順
seen = set()               # 取り込み済みの元ID
primed = set()             # 最初の取得が済んだデータ源(起動直後の分は波紋にしない)
store_lock = threading.Lock()
replay_lock = threading.Lock()
bridge_lock = threading.Lock()   # Bridge.call を複数スレッドから同時に呼ばない

# ---- 状態(RGB LED用) ----
state = {
    "replaying": False,
    "replay_start": 0.0,
    "replay_sec": REPLAY_SEC,
    "shooting": False,
    "shoot_mark": None,    # 撮影中に点滅させるマス番号
    "fetching": False,
    "cycle_start": time.time(),
    "alarm_until": 0.0,
    "alarm_strong": False,
    "errors": {},
}


def bridge_call(*args):
    with bridge_lock:
        Bridge.call(*args)


def to_led(lon, lat):
    """緯度経度 → LED座標(小数)。xは東西につながる。"""
    x = ((lon - (LON_C - 180)) % 360) / (360 / COLS)
    y = (LAT_N - lat) / ((LAT_N - LAT_S) / ROWS)
    return x, min(max(y, 0.0), ROWS - 0.01)


def get_json(url):
    """JSONを取得する。通信量を減らすため gzip 圧縮で受け取る"""
    req = urllib.request.Request(url, headers={"User-Agent": "GeoCoro/1.1", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=15) as r:
        body = r.read()
        stats["bytes"] += len(body)                       # 実際に受け取った量(圧縮後)
        if r.headers.get("Content-Encoding", "").lower() == "gzip":
            body = gzip.decompress(body)
    return json.loads(body)


def iso_ms(s):
    """'2026-11-12T01:14:05.9Z' → ミリ秒(UTC)"""
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(\.\d+)?", s)
    y, mo, d, h, mi, sec = (int(m.group(i)) for i in range(1, 7))
    frac = float(m.group(7) or 0)
    return int((datetime(y, mo, d, h, mi, sec, tzinfo=timezone.utc).timestamp() + frac) * 1000)


def num(v):
    """数値、または 'N38.3' 'E141.7' '3.9' '50km' のような文字列 → float。読めなければ None"""
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"-?\d+(\.\d+)?", str(v or ""))
    if not m:
        return None
    x = float(m.group(0))
    return -x if str(v)[:1] in ("S", "W") else x


# ---- データ源 ----
def fetch_emsc():
    hours = 3 if "emsc" in primed else 24
    start = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")
    out = []
    for f in get_json(EMSC_URL.format(minmag=MIN_MAG, start=start)).get("features", []):
        p = f.get("properties", {})
        if p.get("mag") is None or p.get("evtype", "ke") not in ("ke", "se", "fe"):
            continue
        unid = p.get("unid") or f.get("id")
        out.append({"id": f"emsc:{unid}", "src": "EMSC", "t": iso_ms(p["time"]), "mag": float(p["mag"]),
                    "lat": float(p["lat"]), "lon": float(p["lon"]),
                    "depth": abs(float(p["depth"])) if p.get("depth") is not None else None,
                    "place": str(p.get("flynn_region", "")).title(), "scale": None,
                    "url": f"https://www.seismicportal.eu/eventdetails.html?unid={unid}"})
    return out


def fetch_p2p():
    best = {}
    for it in get_json(P2P_URL.format(limit=P2P_LIMIT if "p2p" in primed else P2P_LIMIT_FIRST)):
        eq = it.get("earthquake") or {}
        hyp = eq.get("hypocenter") or {}
        lat, lon, mag = num(hyp.get("latitude")), num(hyp.get("longitude")), num(hyp.get("magnitude"))
        if lat is None or lon is None or mag is None or lat < -90 or mag < 0:
            continue                                     # 震度速報など、震源がまだ無い報は飛ばす
        t = datetime.strptime(eq["time"][:19], "%Y/%m/%d %H:%M:%S").replace(tzinfo=JST)
        key = f'p2p:{eq["time"][:16]}:{hyp.get("name", "")}'
        scale = eq.get("maxScale")
        scale = scale if isinstance(scale, int) and scale > 0 else None
        depth = num(hyp.get("depth"))
        e = {"id": key, "src": "気象庁", "t": int(t.timestamp() * 1000), "mag": mag, "lat": lat, "lon": lon,
             "depth": depth if depth is not None and depth >= 0 else None,
             "place": hyp.get("name", ""), "scale": scale, "url": ""}
        if key not in best or (scale or 0) > (best[key]["scale"] or 0):
            best[key] = e                                # 同じ地震の続報は、震度が入っている方を採る
    return list(best.values())


def fetch_usgs():
    out = []
    for f in get_json(USGS_URL)["features"]:
        p, g = f["properties"], f["geometry"]["coordinates"]
        if p.get("mag") is None:
            continue
        out.append({"id": f'usgs:{f["id"]}', "src": "USGS", "t": p["time"], "mag": float(p["mag"]),
                    "lat": g[1], "lon": g[0], "depth": g[2] if len(g) > 2 else None,
                    "place": p.get("place", ""), "scale": None, "url": p.get("url", "")})
    return out


SOURCES = [(n, f) for n, f, on in (("p2p", fetch_p2p, USE_P2P), ("emsc", fetch_emsc, USE_EMSC),
                                    ("usgs", fetch_usgs, USE_USGS)) if on]


# ---- まとめ(重複の除去) ----
def km(a, b):
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dl = math.radians(a["lon"] - b["lon"])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 12742 * math.asin(min(1, math.sqrt(h)))


def merge(e):
    """store に取り込む。同じ地震が既にあれば情報を足して None、新しければその地震を返す。"""
    for o in store:
        if abs(o["t"] - e["t"]) <= DEDUP_SEC * 1000 and km(o, e) <= DEDUP_KM:
            if e["scale"] and (o["scale"] or 0) < e["scale"]:
                o["scale"] = e["scale"]
            if e["src"] == "気象庁":                      # 日本の地震は、地名と規模を気象庁の値に
                o["place"], o["mag"], o["jp"] = e["place"], e["mag"], True
            if not o["url"] and e["url"]:
                o["url"] = e["url"]
            if e["src"] not in o["srcs"]:
                o["srcs"].append(e["src"])
            return None
    e["srcs"] = [e["src"]]
    e["jp"] = e["src"] == "気象庁"
    store.append(e)
    store.sort(key=lambda x: x["t"])
    return e


def wanted(e):
    return e["mag"] >= MIN_MAG or e["scale"]


def event_json(e, replay=False):
    return {"id": e["id"], "t": e["t"], "mag": e["mag"], "lat": e["lat"], "lon": e["lon"],
            "depth": e["depth"], "place": e["place"], "url": e["url"], "scale": e["scale"],
            "jp": e["jp"], "srcs": e["srcs"], "replay": replay}


def send(e, replay=False):
    x, y = to_led(e["lon"], e["lat"])
    # MCUへは整数で渡す(小数の受け渡しで型が合わないことがあるため)
    bridge_call("quake", int(x * 100), int(y * 100), int(e["mag"] * 10))
    ui.send_message("quake", event_json(e, replay))
    if not replay:
        scale = e["scale"] or 0
        strong = e["mag"] >= ALARM_STRONG_MAG or scale >= ALARM_STRONG_SCALE
        if strong or e["mag"] >= ALARM_MIN_MAG or scale >= ALARM_MIN_SCALE:
            state["alarm_strong"] = strong
            state["alarm_until"] = time.time() + (ALARM_STRONG_SEC if strong else ALARM_WEAK_SEC)
    print(f'{"replay" if replay else "live  "} M{e["mag"]:.1f} {e["place"]} [{"+".join(e["srcs"])}] -> ({x:.2f}, {y:.2f})')


def poll():
    """全データ源を取りに行き、新しく「いま起きた」地震を返す。"""
    live = []
    state["fetching"] = True
    try:
        for name, fn in SOURCES:
            try:
                events = fn()
                state["errors"].pop(name, None)
            except Exception as ex:
                state["errors"][name] = str(ex)
                print(f"{name} の取得に失敗:", ex)
                continue
            now_ms = time.time() * 1000
            with store_lock:
                for e in sorted(events, key=lambda x: x["t"]):
                    if e["id"] in seen or not wanted(e) or e["t"] < now_ms - 86400000:
                        continue
                    seen.add(e["id"])
                    new = merge(e)
                    if new and name in primed and e["t"] >= now_ms - LIVE_MIN * 60000:
                        live.append(new)
                store[:] = [o for o in store if o["t"] >= now_ms - 86400000]
            if name not in primed:
                print(f"{name}: 過去24時間の {len(events)} 件を読み込み")
            primed.add(name)
    finally:
        time.sleep(1.0)                  # 全消灯(=取得中)を1秒は見せる
        state["fetching"] = False
        state["cycle_start"] = time.time()
    return live


def replay(seconds=None):
    """過去24時間を seconds 秒(既定 REPLAY_SEC)に圧縮して順に送る(Web画面のボタンから)。"""
    seconds = seconds or REPLAY_SEC
    if not replay_lock.acquire(blocking=False):
        return
    state["replay_sec"] = seconds
    state["replaying"] = True
    try:
        with store_lock:
            events = [dict(e) for e in store if e["mag"] >= REPLAY_MIN_MAG or e["scale"]]
        t_start = time.time() * 1000 - 86400000
        ui.send_message("replay", {"seconds": seconds, "count": len(events)})
        base = state["replay_start"] = time.time()
        for e in events:
            due = base + (e["t"] - t_start) / 86400000 * seconds
            time.sleep(max(0, due - time.time()))
            send(e, replay=True)
        time.sleep(max(0, base + seconds - time.time()))      # 最後まで走り切る(プログレスバーが4つ点いて終わる)
    finally:
        state["replaying"] = False
        replay_lock.release()


def worker():
    while True:
        if state["shooting"]:                              # 撮影中は取得しない(LEDの場面を乱さないため)
            time.sleep(1)
            continue
        try:
            for e in poll():
                send(e)
        except Exception as ex:
            print("poll failed:", ex)
        if time.time() - stats["since"] >= 3600:           # 1時間ごとに通信量をログへ
            mb = stats["bytes"] / 1e6
            print(f"通信量: 直近1時間 {mb:.1f} MB(1日あたり約 {mb * 24:.0f} MB)")
            stats["bytes"], stats["since"] = 0, time.time()
        time.sleep(max(1, POLL_SEC - (time.time() - state["cycle_start"])))


# ---- 直近の地震の印(マトリクスの点滅・点灯) ----
def marks_wanted():
    """いま印を付けるマス {番号: 1=点灯, 2=点滅}。番号 = 行×13 + 列"""
    now_ms = time.time() * 1000
    want = {}
    with store_lock:
        for e in store:
            age = max(0.0, (now_ms - e["t"]) / 60000)
            if age >= MARK_STEADY_MIN or (e["mag"] < MARK_MIN_MAG and not e["scale"]):
                continue
            x, y = to_led(e["lon"], e["lat"])
            idx = int(y) * COLS + int(x) % COLS
            want[idx] = max(want.get(idx, 0), 2 if age < MARK_BLINK_MIN else 1)
    if state["shoot_mark"] is not None:                    # 撮影シナリオの地震は、発生時刻によらず点滅
        want[state["shoot_mark"]] = 2
    return want


def marks_loop():
    sent, last_full = {}, 0.0
    while True:
        try:
            want = marks_wanted()
            if time.time() - last_full > 600:        # 10分ごとに全消去して送り直す(MCUだけ再起動した場合に備える)
                bridge_call("mark", -1, 0)
                sent, last_full = {}, time.time()
            for idx in sorted(set(want) | set(sent)):
                if sent.get(idx, 0) != want.get(idx, 0):
                    bridge_call("mark", idx, want.get(idx, 0))
            sent = want
        except Exception as ex:
            print("mark update failed:", ex)
        time.sleep(5)


# ---- RGB LED ----
def led_colors(now):
    """今の状態から4つのLEDの色を決める。優先: 地震 > デモ > 取得中 > 監視中"""
    if now < state["alarm_until"]:
        if state["alarm_strong"]:
            on = int(now / 0.2) % 2 == 0            # 毎秒2.5回
        else:
            on = int(now / 0.5) % 2 == 0            # 毎秒1回
        c = RED if on else OFF
        return [c, c, c, c]
    # LEDの並びは、使う向きで上から LED1・2・3・4
    if state["replaying"]:                         # デモ: 青のプログレスバー。下から 1→2→3→4 と増えて終了
        n = min(4, int((now - state["replay_start"]) / (state["replay_sec"] / 4)) + 1)
        return [BLUE if i >= 4 - n else OFF for i in range(4)]
    if state["fetching"]:                          # 取得中: 全消灯
        return [OFF] * 4
    # 監視中: 緑のカウントダウン。4つから上から順に消え、全部消えたら取得
    n = max(0, 4 - int((now - state["cycle_start"]) // STEP_SEC))
    return [GREEN if i >= 4 - n else OFF for i in range(4)]


def bits(c):
    return c[0] | (c[1] << 1) | (c[2] << 2)


def led_loop():
    prev = None
    while True:
        cs = led_colors(time.time())
        if cs != prev:
            try:
                if prev is None or cs[0] != prev[0]:
                    Leds.set_led1_color(*cs[0])
                if prev is None or cs[1] != prev[1]:
                    Leds.set_led2_color(*cs[1])
                if prev is None or cs[2:] != prev[2:]:
                    bridge_call("rgb34", bits(cs[2]), bits(cs[3]), 255)
                prev = cs
            except Exception as ex:
                print("LED update failed:", ex)
        time.sleep(0.05)


# ---- Web UI用のAPI ----
# 開いた瞬間に過去24時間を表示できるよう、履歴を返す
def on_events_request():
    with store_lock:
        events = [event_json(e) for e in store]
    return {"events": events,
            "fetched": int(state["cycle_start"] * 1000),
            "replaying": state["replaying"],
            "min_mag": MIN_MAG,
            "errors": state["errors"]}


ui.expose_api("GET", "/events", on_events_request)


# ---- 撮影用シナリオ ----
def pick_shoot_event():
    with store_lock:
        events = [dict(e) for e in store]
    if not events:
        return None
    jp = [e for e in events if e["jp"]]
    if SHOOT_PICK == "jp" and jp:
        return max(jp, key=lambda e: (e["scale"] or 0, e["mag"], e["t"]))
    return max(events, key=lambda e: (e["mag"], e["t"]))


def shoot():
    """① 通常 → ② 緑が最後の1個 → ③ 全消灯 → ④ 地震(赤・波紋・点滅) → ⑤ デモ(青 1→4) → ⑥ 通常(緑 全灯)"""
    e = pick_shoot_event()
    if e is None or state["shooting"]:
        return
    st = SHOOT_STEPS
    state["shooting"] = True
    print(f"撮影シナリオ開始: M{e['mag']:.1f} {e['place']}")
    ui.send_message("shoot", {"phase": "start", "place": e["place"], "mag": e["mag"]})
    try:
        while state["replaying"] or time.time() < state["alarm_until"]:   # 再生や警報の途中なら終わるのを待つ
            time.sleep(0.5)
        state["fetching"] = False
        state["cycle_start"] = time.time()                 # ① 通常表示(緑 全灯)
        time.sleep(st["lead"])
        state["cycle_start"] = time.time() - 3 * STEP_SEC  # ② 緑が最後の1個
        time.sleep(st["last_one"])
        state["fetching"] = True                           # ③ 全消灯(取得中)
        time.sleep(st["fetch"])
        state["fetching"] = False
        state["cycle_start"] = time.time()
        x, y = to_led(e["lon"], e["lat"])                  # ④ 地震発生
        state["shoot_mark"] = int(y) * COLS + int(x) % COLS
        send(e)
        bridge_call("mark", state["shoot_mark"], 2)        # 震源の点滅をすぐに始める(定期の更新を待たない)
        if SHOOT_STRONG:
            state["alarm_strong"] = True
            state["alarm_until"] = time.time() + ALARM_STRONG_SEC
        time.sleep(max(0, state["alarm_until"] - time.time()))
        replay(SHOOT_REPLAY_SEC)                           # ⑤ デモ(青 1→2→3→4)
        state["cycle_start"] = time.time()                 # ⑥ 通常表示(緑 全灯)
        time.sleep(st["after"])
    finally:
        state["shooting"] = False
        state["shoot_mark"] = None
        state["cycle_start"] = time.time()                 # ここから通常の監視に戻る
        ui.send_message("shoot", {"phase": "end"})
        print("撮影シナリオ終了")


def on_shoot_request():
    e = pick_shoot_event()
    if e is None:
        return {"ok": False, "error": "過去24時間のデータがまだありません"}
    if state["shooting"]:
        return {"ok": False, "error": "撮影シナリオの実行中です"}
    threading.Thread(target=shoot, daemon=True).start()
    st = SHOOT_STEPS
    total = st["lead"] + st["last_one"] + st["fetch"] + (ALARM_STRONG_SEC if SHOOT_STRONG else ALARM_WEAK_SEC) \
        + SHOOT_REPLAY_SEC + st["after"]
    return {"ok": True, "place": e["place"], "mag": e["mag"], "seconds": total}


ui.expose_api("POST", "/shoot", on_shoot_request)


# ---- Web UIの「過去24時間を再生」ボタン → /replay ----
def on_replay_request():
    threading.Thread(target=replay, daemon=True).start()
    return {"ok": True}


ui.expose_api("POST", "/replay", on_replay_request)

threading.Thread(target=worker, daemon=True).start()
threading.Thread(target=led_loop, daemon=True).start()
threading.Thread(target=marks_loop, daemon=True).start()
App.run()
