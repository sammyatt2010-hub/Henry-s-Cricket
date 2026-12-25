# Henry's Cricket Pavilion
# Live & upcoming cricket, his own match log and stats, and match-day weather for his ground.
#
# Live scores: CricketData.org (free key, 100 updates a day) -> put CRICKET_API_KEY in Streamlit Secrets.
# Weather: Open-Meteo (free, no key).
# Optional: APP_PIN in Streamlit Secrets to lock the app with a PIN.
# His match log is saved in his phone's browser (plus a backup file he can download).

import datetime as dt
import hashlib
import json
import uuid
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import requests
import streamlit as st
from streamlit_js_eval import streamlit_js_eval

# ---------------------------------------------------------------------------
# Personalise here
# ---------------------------------------------------------------------------
NAME = "Henry"
APP_TITLE = f"{NAME}'s Cricket Pavilion"
GIFT_FROM = "Uncle Sam"
STORE_KEY = "henry_pavilion_v1"  # where his data lives in the browser
TZ = ZoneInfo("Europe/London")

CRIC_BASE = "https://api.cricapi.com/v1"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"

st.set_page_config(page_title=APP_TITLE, page_icon="🏏", layout="wide")


# ---------------------------------------------------------------------------
# Helpers: secrets, theme
# ---------------------------------------------------------------------------
def get_secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


PALETTES = {
    "light": {"bg": "#f6f1e4", "text": "#1d2a22", "muted": "rgba(29,42,34,.66)", "heading": "#1f5130",
              "card": "rgba(255,255,255,.78)", "border": "rgba(31,81,48,.16)", "shadow": "rgba(31,81,48,.10)",
              "stripe": "rgba(31,81,48,.045)", "chip": "rgba(31,81,48,.08)"},
    "dark": {"bg": "#0d1712", "text": "#eef2ea", "muted": "rgba(238,242,234,.66)", "heading": "#ecdca4",
             "card": "rgba(22,40,30,.82)", "border": "rgba(236,220,164,.16)", "shadow": "rgba(0,0,0,.35)",
             "stripe": "rgba(120,200,140,.035)", "chip": "rgba(236,220,164,.10)"},
}


def theme_mode() -> str:
    try:
        return "dark" if st.context.theme.type == "dark" else "light"
    except Exception:
        return "light"


def apply_theme():
    p = PALETTES[theme_mode()]
    css = """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Oswald:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');
      :root {
        --green: #1f5130; --green2: #2e7a49; --red: #b3202a; --gold: #c9a227; --cream: #f6f1e4;
        --bg: __bg__; --text: __text__; --muted: __muted__; --heading: __heading__; --card: __card__;
        --border: __border__; --shadow: __shadow__; --chip: __chip__;
      }
      /* Mown-outfield stripes */
      .stApp {
        background: repeating-linear-gradient(90deg, __stripe__ 0 70px, transparent 70px 140px), var(--bg) !important;
        color: var(--text);
      }
      .stApp, .stApp p, .stApp li, .stApp label, .stCaption, .stMarkdown {font-family: 'Inter', sans-serif;}
      .stApp p, .stApp li, .stApp label, .stMarkdown {color: var(--text) !important;}
      .stCaption, .stCaption p, .muted {color: var(--muted) !important;}
      .stApp a {color: var(--heading) !important;}
      h1, h2, h3, .head {font-family: 'Oswald', sans-serif !important; color: var(--heading) !important;
                         text-transform: uppercase; letter-spacing: .02em;}
      h1 {font-size: 2.6rem !important; font-weight: 700 !important;}
      h3 {font-size: 1.45rem !important;}
      .block-container {padding-top: 1.4rem; max-width: 1100px;}
      header[data-testid="stHeader"] {background: transparent !important;}

      /* Tab bar */
      .st-key-navbar {border-bottom: 1px solid var(--border); padding-bottom: 6px;}
      .st-key-navbar a {border-radius: 999px !important; padding: 4px 14px !important;
                        border: 1px solid var(--border); background: var(--card);}
      .st-key-navbar a p {font-weight: 700 !important;}
      [class*="st-key-navlink_on"] a {background: var(--green) !important; border-color: var(--green) !important;}
      [class*="st-key-navlink_on"] a p {color: #fff !important;}

      /* Cards */
      [class*="st-key-card"] {
        background: var(--card); border: 1px solid var(--border); border-radius: 20px;
        padding: 18px 20px 20px 20px; box-shadow: 0 6px 18px var(--shadow);
      }
      [class*="st-key-card"] h3 {margin-top: 0 !important; padding-top: 0 !important;}

      /* Hero */
      .hero {border-radius: 24px; padding: 24px 26px; color: #fff; margin-bottom: 12px;
             background: radial-gradient(circle at 88% 20%, rgba(201,162,39,.35), transparent 40%),
                         linear-gradient(135deg, #143822 0%, #1f5130 55%, #2e7a49 100%);
             box-shadow: 0 10px 28px var(--shadow); position: relative; overflow: hidden;}
      .hero::after {content: ""; position: absolute; right: -40px; top: -40px; width: 160px; height: 160px;
                    border-radius: 50%; background: radial-gradient(circle at 35% 35%, #e0484f, #8e1820);
                    box-shadow: inset -12px -12px 0 rgba(0,0,0,.18); opacity: .9;}
      .hero::before {content: ""; position: absolute; right: 8px; top: -30px; width: 6px; height: 150px;
                     border-left: 2px dashed rgba(255,255,255,.8); border-right: 2px dashed rgba(255,255,255,.8);
                     transform: rotate(35deg); z-index: 2;}
      .stApp .hero, .stApp .hero * {color: #fff !important;}
      .hero .big {font-family: 'Bebas Neue', sans-serif; font-size: 3.4rem; line-height: .95; letter-spacing: .02em;}
      .hero .sub {font-size: 1.02rem; opacity: .92; max-width: 75%;}

      /* Scoreboard tiles */
      .stats {display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin: 6px 0 14px 0;}
      .stat {background: #143822; border-radius: 14px; padding: 10px 12px; border: 2px solid #0c2416;
             box-shadow: inset 0 0 0 1px rgba(255,255,255,.06);}
      .stApp .stat .label {color: #cfe3d2 !important; font-size: .78rem; text-transform: uppercase; letter-spacing: .06em;}
      .stApp .stat .value {color: #fff8dc !important; font-family: 'Bebas Neue', sans-serif; font-size: 2.1rem; line-height: 1.05;}
      .stApp .stat .note {color: #a9c7ae !important; font-size: .75rem;}

      /* Match cards */
      .match {border: 1px solid var(--border); border-radius: 16px; padding: 12px 14px; margin: 8px 0;
              background: var(--card);}
      .match .top {display: flex; justify-content: space-between; gap: 8px; align-items: center; flex-wrap: wrap;}
      .chip {display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: .74rem; font-weight: 700;
             background: var(--chip); color: var(--heading); letter-spacing: .04em;}
      .chip.live {background: var(--red); color: #fff !important; animation: pulse 1.6s infinite;}
      @keyframes pulse {0%,100% {opacity: 1;} 50% {opacity: .55;}}
      .match .name {font-size: .82rem; color: var(--muted); margin: 6px 0 4px 0;}
      .team {display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 3px 0;}
      .team .tn {display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 1.02rem; color: var(--text);}
      .team img {width: 26px; height: 26px; border-radius: 50%; object-fit: cover; border: 1px solid var(--border);}
      .team .sc {font-family: 'Bebas Neue', sans-serif; font-size: 1.45rem; color: var(--text); text-align: right;}
      .team .sc small {font-family: 'Inter', sans-serif; font-size: .75rem; color: var(--muted);}
      .match .status {margin-top: 6px; font-size: .9rem; font-weight: 600; color: var(--green2);}
      .match .meta {font-size: .78rem; color: var(--muted); margin-top: 2px;}

      .tip {border-radius: 14px; padding: 11px 14px; margin: 6px 0; background: var(--card);
            border: 1px solid var(--border); border-left: 5px solid var(--green2); color: var(--text);}
      .tip.warn {border-left-color: var(--gold);} .tip.bad {border-left-color: var(--red);}

      .badges {display: flex; flex-wrap: wrap; gap: 8px;}
      .badge {border-radius: 999px; padding: 6px 12px; font-weight: 700; font-size: .9rem;
              background: linear-gradient(135deg, rgba(201,162,39,.25), rgba(201,162,39,.08));
              border: 1px solid rgba(201,162,39,.5); color: var(--text);}
      .badge.locked {opacity: .45; filter: grayscale(1);}

      .day {display: grid; grid-template-columns: 90px 40px 1fr 120px; align-items: center; gap: 8px;
            padding: 9px 4px; border-bottom: 1px solid var(--border); color: var(--text);}
      .day:last-child {border-bottom: none;}
      .day .d {font-weight: 700; color: var(--heading);} .day .i {font-size: 1.6rem; text-align: center;}
      .day .v {font-weight: 600;} .day .w {font-size: .85rem; color: var(--muted); text-align: right;}

      [class*="st-key-jsbridge"] {height: 0 !important; overflow: hidden; margin: 0 !important; padding: 0 !important;}
      .footer {text-align: center; font-size: .85rem; color: var(--muted); padding: 10px 0;}

      @media (max-width: 640px) {
        .block-container {padding: 2.6rem .7rem 2rem .7rem !important;}
        h1 {font-size: 2rem !important;}
        .hero {padding: 18px 18px;} .hero .big {font-size: 2.6rem;} .hero .sub {max-width: 70%; font-size: .95rem;}
        .hero::after {width: 120px; height: 120px; right: -36px; top: -36px;}
        .stats {grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px;}
        .stApp .stat .value {font-size: 1.8rem;}
        [class*="st-key-card"] {padding: 14px 12px;}
        .day {grid-template-columns: 72px 30px 1fr 64px; font-size: .9rem;}
        .day .w {font-size: .74rem; line-height: 1.3;}
      }
    </style>
    """
    for k, v in p.items():
        css = css.replace(f"__{k}__", v)
    st.markdown(css, unsafe_allow_html=True)


def stats_html(items) -> str:
    tiles = "".join(
        f"<div class='stat'><div class='label'>{label}</div><div class='value'>{value}</div>"
        + (f"<div class='note'>{note}</div>" if note else "") + "</div>"
        for label, value, note in items
    )
    return f"<div class='stats'>{tiles}</div>"


# ---------------------------------------------------------------------------
# Saving: his data lives in the browser's local storage
# ---------------------------------------------------------------------------
def load_store() -> dict:
    if "store" in st.session_state:
        return st.session_state.store
    with st.container(key="jsbridge_load"):
        raw = streamlit_js_eval(js_expressions=f"localStorage.getItem('{STORE_KEY}') || '{{}}'", key="store_load")
    if raw is None:
        st.markdown("<div class='footer'>🏏 Walking out to bat…</div>", unsafe_allow_html=True)
        if st.button("Stuck? Carry on without saving"):
            st.session_state.store, st.session_state.no_save = {}, True
            st.rerun()
        st.stop()
    try:
        data = json.loads(raw)
    except Exception:
        data = {}
    st.session_state.store = data if isinstance(data, dict) else {}
    return st.session_state.store


def persist():
    if st.session_state.get("no_save"):
        return
    data = json.dumps(st.session_state.store, separators=(",", ":"))
    h = hashlib.md5(data.encode()).hexdigest()[:12]
    with st.container(key="jsbridge_save"):
        streamlit_js_eval(js_expressions=f"localStorage.setItem('{STORE_KEY}', {json.dumps(data)}); 1",
                          key=f"store_save_{h}")


def pin_gate():
    pin = get_secret("APP_PIN")
    if not pin or st.session_state.get("pin_ok"):
        return
    st.markdown(f"<div class='hero'><div class='big'>🏏 {APP_TITLE}</div>"
                "<div class='sub'>Members only. Pads on, PIN in.</div></div>", unsafe_allow_html=True)
    with st.form("pin"):
        v = st.text_input("PIN", type="password")
        if st.form_submit_button("Walk out to bat", type="primary"):
            if v.strip() == str(pin).strip():
                st.session_state.pin_ok = True
                st.rerun()
            st.error("Wrong PIN — that's a golden duck 🦆")
    st.stop()


# ---------------------------------------------------------------------------
# Live cricket (CricketData.org)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=900, show_spinner=False)  # 15 minutes -> stays well inside 100 updates a day
def current_matches(key: str) -> dict:
    return _cric("currentMatches", key)


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def all_matches(key: str) -> dict:
    return _cric("matches", key)


def _cric(endpoint: str, key: str) -> dict:
    r = requests.get(f"{CRIC_BASE}/{endpoint}", params={"apikey": key, "offset": 0}, timeout=20)
    r.raise_for_status()
    js = r.json()
    if js.get("status") != "success":
        raise RuntimeError(js.get("reason") or "The cricket service said no")
    return js


def match_state(m: dict) -> str:
    if "matchStarted" in m or "matchEnded" in m:
        if m.get("matchEnded"):
            return "result"
        return "live" if m.get("matchStarted") else "upcoming"
    s = (m.get("status") or "").lower()
    if any(w in s for w in ("won", "draw", "tied", "no result", "abandon")):
        return "result"
    if "not started" in s or "starts" in s:
        return "upcoming"
    return "live"


def match_time(m: dict):
    raw = m.get("dateTimeGMT")
    if not raw:
        return None
    try:
        t = dt.datetime.fromisoformat(raw.replace("Z", ""))
        return t.replace(tzinfo=dt.timezone.utc).astimezone(TZ)
    except Exception:
        return None


def esc(s) -> str:
    return (str(s or "")).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def match_card(m: dict, state: str) -> str:
    teams = m.get("teams") or []
    info = {t.get("name"): t for t in (m.get("teamInfo") or []) if isinstance(t, dict)}
    scores = m.get("score") or []
    rows = []
    for team in teams[:2]:
        ti = info.get(team, {})
        img = f"<img src='{esc(ti.get('img'))}' alt=''>" if ti.get("img") else "<span>🏏</span>"
        mine = [s for s in scores if str(s.get("inning", "")).lower().startswith(team.lower())]
        parts = []
        for s in mine:
            wk = s.get("w")
            txt = f"{s.get('r', 0)}" + (f"/{wk}" if wk not in (None, 10) else "")
            parts.append(f"{txt} <small>({s.get('o', 0)} ov)</small>")
        sc = " &amp; ".join(parts) if parts else ("<small>yet to bat</small>" if state == "live" else "")
        rows.append(f"<div class='team'><div class='tn'>{img}{esc(team if len(team) <= 18 else (ti.get('shortname') or team))}</div>"
                    f"<div class='sc'>{sc}</div></div>")
    fmt = esc((m.get("matchType") or "").upper())
    chip = "<span class='chip live'>● LIVE</span>" if state == "live" else (
        "<span class='chip'>RESULT</span>" if state == "result" else "<span class='chip'>UPCOMING</span>")
    t = match_time(m)
    when = t.strftime("%a %d %b, %H:%M") if t else esc(m.get("date"))
    return (
        f"<div class='match'><div class='top'><div>{chip} <span class='chip'>{fmt}</span></div>"
        f"<div class='meta'>{when}</div></div>"
        f"<div class='name'>{esc(m.get('name'))}</div>{''.join(rows)}"
        f"<div class='status'>{esc(m.get('status'))}</div>"
        f"<div class='meta'>📍 {esc(m.get('venue'))}</div></div>"
    )


def setup_card():
    with st.container(key="card_setup"):
        st.subheader("🔑 One-time setup: live scores")
        st.markdown(
            "Live scores come from **CricketData.org**. Their free plan is free forever and gives "
            "**100 updates a day**. This app saves each update for 15 minutes, so that's plenty."
        )
        st.markdown(
            "1. Sign up for free at **[cricketdata.org](https://cricketdata.org/signup.aspx)**\n"
            "2. Copy the **API key** from your dashboard (it looks like `1a2b3c4d-....`)\n"
            "3. In Streamlit Cloud open this app → **⋮ → Settings → Secrets** and paste:"
        )
        st.code('CRICKET_API_KEY = "paste-your-key-here"', language="toml")
        st.caption("Save it, and the app restarts with live scores switched on. Everything else works without it.")


def live_page():
    st.title("🔴 Live cricket")
    key = get_secret("CRICKET_API_KEY")
    if not key:
        setup_card()
        return

    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    fmt = c1.segmented_control("Format", ["All", "Test", "ODI", "T20"], default="All",
                               label_visibility="collapsed") or "All"
    if c2.button("🔄 Refresh", width="stretch"):
        current_matches.clear()
    eng_first = st.toggle("England matches first 🏴󠁧󠁢󠁥󠁮󠁧󠁿", value=True)

    try:
        with st.spinner("Checking the scoreboard…"):
            cur = current_matches(key)
    except Exception as e:
        msg = str(e)
        if "hits" in msg.lower() or "limit" in msg.lower():
            st.warning("We've used today's 100 free updates — scores will be back tomorrow. Rain stopped play ☔")
        else:
            st.error("Couldn't reach the cricket scores just now. Try Refresh in a minute.")
            st.caption(f"Details: {msg}")
        return
    try:
        upcoming_src = all_matches(key).get("data", [])
    except Exception:
        upcoming_src = []

    seen, matches = set(), []
    for m in (cur.get("data") or []) + upcoming_src:
        if m.get("id") in seen:
            continue
        seen.add(m.get("id"))
        if fmt != "All" and (m.get("matchType") or "").lower() != fmt.lower():
            continue
        matches.append(m)

    def order(m):
        t = match_time(m)
        eng = 0 if (eng_first and any("england" in x.lower() for x in (m.get("teams") or []))) else 1
        return eng, (t.timestamp() if t else 0)

    now = dt.datetime.now(TZ)
    live = sorted([m for m in matches if match_state(m) == "live"], key=order)
    results = sorted([m for m in matches if match_state(m) == "result"],
                     key=lambda m: (order(m)[0], -(order(m)[1])))[:12]
    upcoming = sorted([m for m in matches if match_state(m) == "upcoming"
                       and (match_time(m) is None or match_time(m) > now - dt.timedelta(hours=2))], key=order)[:15]

    with st.container(key="card_live"):
        st.subheader(f"🔴 Live now ({len(live)})")
        if live:
            st.markdown("".join(match_card(m, "live") for m in live), unsafe_allow_html=True)
        else:
            st.markdown("<div class='tip'>No matches in play right now. Bad light, maybe? 🌘</div>", unsafe_allow_html=True)

    with st.container(key="card_upcoming"):
        st.subheader("📅 Coming up")
        if upcoming:
            st.markdown("".join(match_card(m, "upcoming") for m in upcoming), unsafe_allow_html=True)
        else:
            st.markdown("<div class='tip'>Nothing in the fixture list here yet.</div>", unsafe_allow_html=True)

    with st.container(key="card_results"):
        st.subheader("🏆 Recent results")
        if results:
            st.markdown("".join(match_card(m, "result") for m in results), unsafe_allow_html=True)
        else:
            st.markdown("<div class='tip'>No recent results to show.</div>", unsafe_allow_html=True)

    info = cur.get("info") or {}
    if info.get("hitsToday") is not None:
        st.caption(f"Scores update every 15 minutes · {info.get('hitsToday')} of {info.get('hitsLimit', 100)} "
                   "free updates used today · Data: CricketData.org")


# ---------------------------------------------------------------------------
# My cricket: match log and stats
# ---------------------------------------------------------------------------
HOW_OUT = ["Not out", "Bowled", "Caught", "LBW", "Run out", "Stumped", "Hit wicket", "Retired out", "Retired not out"]
NOT_OUT = {"Not out", "Retired not out"}
FORMATS = ["T20", "40 overs", "50 overs", "Declaration / timed", "Indoor", "Nets / practice", "Other"]
RESULTS = ["Won", "Lost", "Draw", "Tied", "No result"]


def overs_to_balls(ov: float) -> int:
    whole = int(ov)
    part = int(round((ov - whole) * 10))
    return whole * 6 + min(part, 5)


def balls_to_overs(b: int) -> str:
    return f"{b // 6}.{b % 6}" if b % 6 else f"{b // 6}"


def batting(ms: list[dict]) -> dict:
    inns = [m for m in ms if m.get("batted")]
    runs = sum(m["runs"] for m in inns)
    balls = sum(m.get("balls", 0) for m in inns)
    outs = sum(1 for m in inns if m.get("how_out") not in NOT_OUT)
    hs = max(inns, key=lambda m: (m["runs"], m.get("how_out") in NOT_OUT), default=None)
    return {
        "inns": len(inns), "runs": runs, "outs": outs,
        "avg": (runs / outs) if outs else None,
        "sr": (runs / balls * 100) if balls else None,
        "hs": f"{hs['runs']}{'*' if hs.get('how_out') in NOT_OUT else ''}" if hs else "–",
        "fifties": sum(1 for m in inns if 50 <= m["runs"] < 100),
        "hundreds": sum(1 for m in inns if m["runs"] >= 100),
        "fours": sum(m.get("fours", 0) for m in inns), "sixes": sum(m.get("sixes", 0) for m in inns),
        "ducks": sum(1 for m in inns if m["runs"] == 0 and m.get("how_out") not in NOT_OUT),
    }


def bowling(ms: list[dict]) -> dict:
    sp = [m for m in ms if m.get("bowled")]
    balls = sum(m.get("bowl_balls", 0) for m in sp)
    conc = sum(m.get("conceded", 0) for m in sp)
    wk = sum(m.get("wickets", 0) for m in sp)
    best = max(sp, key=lambda m: (m.get("wickets", 0), -m.get("conceded", 0)), default=None)
    return {
        "spells": len(sp), "overs": balls_to_overs(balls), "wkts": wk, "runs": conc,
        "avg": (conc / wk) if wk else None,
        "econ": (conc / (balls / 6)) if balls else None,
        "best": f"{best['wickets']}/{best['conceded']}" if best else "–",
        "maidens": sum(m.get("maidens", 0) for m in sp),
        "fivefors": sum(1 for m in sp if m.get("wickets", 0) >= 5),
    }


def fmt_num(x, d=1):
    return "–" if x is None else f"{x:.{d}f}"


def badges(ms: list[dict]) -> list[tuple[str, bool]]:
    inns = [m for m in ms if m.get("batted")]
    sp = [m for m in ms if m.get("bowled")]
    return [
        ("🏏 First match logged", len(ms) >= 1),
        ("⭐ Maiden fifty", any(m["runs"] >= 50 for m in inns)),
        ("💯 Centurion", any(m["runs"] >= 100 for m in inns)),
        ("🚀 Six machine (3+ sixes)", any(m.get("sixes", 0) >= 3 for m in inns)),
        ("🧱 The Wall (50+ balls faced)", any(m.get("balls", 0) >= 50 for m in inns)),
        ("🎯 3-for", any(m.get("wickets", 0) >= 3 for m in sp)),
        ("🔥 Five-for", any(m.get("wickets", 0) >= 5 for m in sp)),
        ("🧤 Safe hands (3 catches)", any(m.get("catches", 0) >= 3 for m in ms)),
        ("🏆 Player of the match", any(m.get("potm") for m in ms)),
        ("🦆 Golden duck club (it happens)", any(m["runs"] == 0 and m.get("balls", 0) == 1
                                              and m.get("how_out") not in NOT_OUT for m in inns)),
        ("📒 10 matches logged", len(ms) >= 10),
    ]


def add_match():
    s = st.session_state
    store = s.store
    batted = s.f_batted
    bowled = s.f_bowled
    entry = {
        "id": uuid.uuid4().hex[:8],
        "date": s.f_date.isoformat(),
        "opponent": (s.f_opp or "Opposition").strip(),
        "format": s.f_format,
        "result": s.f_result,
        "batted": batted,
        "runs": int(s.f_runs) if batted else 0,
        "balls": int(s.f_balls) if batted else 0,
        "fours": int(s.f_fours) if batted else 0,
        "sixes": int(s.f_sixes) if batted else 0,
        "how_out": s.f_howout if batted else "Not out",
        "bowled": bowled,
        "bowl_balls": overs_to_balls(s.f_overs) if bowled else 0,
        "maidens": int(s.f_maidens) if bowled else 0,
        "conceded": int(s.f_conceded) if bowled else 0,
        "wickets": int(s.f_wkts) if bowled else 0,
        "catches": int(s.f_catches),
        "runouts": int(s.f_runouts),
        "potm": bool(s.f_potm),
        "notes": (s.f_notes or "").strip(),
    }
    store.setdefault("matches", []).append(entry)
    s.flash = f"Logged vs {entry['opponent']} ✅"
    if entry["runs"] >= 100:
        s.flash += " — a HUNDRED! Helmet off, bat raised 💯"
    elif entry["runs"] >= 50:
        s.flash += " — a FIFTY! 🎉"
    elif entry["wickets"] >= 3:
        s.flash += " — wickets galore! 🔥"


def delete_match(mid: str):
    st.session_state.store["matches"] = [m for m in st.session_state.store.get("matches", []) if m["id"] != mid]


def restore_backup():
    f = st.session_state.get("restore_file")
    if not f:
        return
    try:
        data = json.loads(f.getvalue().decode("utf-8"))
        if isinstance(data, dict):
            st.session_state.store = data
            st.session_state.flash = "Backup restored ✅"
    except Exception:
        st.session_state.flash = "That file didn't look like a backup from this app."


def my_cricket_page():
    store = st.session_state.store
    ms = sorted(store.get("matches", []), key=lambda m: m["date"])
    bat, bowl = batting(ms), bowling(ms)
    club = store.get("club") or ""

    st.markdown(
        f"<div class='hero'><div class='sub' style='text-transform:uppercase;letter-spacing:.1em'>{NAME}'s career</div>"
        f"<div class='big'>{bat['runs']} RUNS<br>{bowl['wkts']} WICKETS</div>"
        f"<div class='sub'>{len(ms)} match{'es' if len(ms) != 1 else ''} logged"
        f"{' for ' + esc(club) if club else ''}. "
        f"{'The stats don’t lie 📈' if ms else 'Log your first match below and start building your stats.'}</div></div>",
        unsafe_allow_html=True,
    )
    if st.session_state.get("flash"):
        st.success(st.session_state.pop("flash"))

    with st.container(key="card_bat"):
        st.subheader("🏏 Batting")
        st.markdown(stats_html([
            ("Runs", bat["runs"], f"{bat['inns']} innings"),
            ("Average", fmt_num(bat["avg"], 2), f"{bat['outs']} dismissals"),
            ("High score", bat["hs"], "* = not out"),
            ("Strike rate", fmt_num(bat["sr"], 1), "runs per 100 balls"),
            ("50s / 100s", f"{bat['fifties']} / {bat['hundreds']}", ""),
            ("4s / 6s", f"{bat['fours']} / {bat['sixes']}", ""),
            ("Ducks", bat["ducks"], "we don't talk about these"),
            ("Catches", sum(m.get("catches", 0) for m in ms), f"{sum(m.get('runouts', 0) for m in ms)} run outs"),
        ]), unsafe_allow_html=True)

    with st.container(key="card_bowl"):
        st.subheader("🔴 Bowling")
        st.markdown(stats_html([
            ("Wickets", bowl["wkts"], f"{bowl['overs']} overs"),
            ("Average", fmt_num(bowl["avg"], 2), "runs per wicket"),
            ("Economy", fmt_num(bowl["econ"], 2), "runs per over"),
            ("Best", bowl["best"], f"{bowl['fivefors']} five-fors"),
        ]), unsafe_allow_html=True)

    with st.container(key="card_add"):
        st.subheader("➕ Log a match")
        with st.form("add_match", clear_on_submit=True):
            c1, c2 = st.columns(2)
            c1.date_input("Date", value=dt.date.today(), key="f_date", format="DD/MM/YYYY")
            c2.text_input("Opponent", key="f_opp", placeholder="e.g. Stone CC U15")
            c1.selectbox("Format", FORMATS, key="f_format")
            c2.selectbox("Result", RESULTS, key="f_result")

            st.markdown("**Batting**")
            st.toggle("I batted", value=True, key="f_batted")
            b1, b2, b3, b4 = st.columns(4)
            b1.number_input("Runs", 0, 400, 0, key="f_runs")
            b2.number_input("Balls", 0, 500, 0, key="f_balls")
            b3.number_input("4s", 0, 60, 0, key="f_fours")
            b4.number_input("6s", 0, 40, 0, key="f_sixes")
            st.selectbox("How out", HOW_OUT, key="f_howout")

            st.markdown("**Bowling**")
            st.toggle("I bowled", value=False, key="f_bowled")
            w1, w2, w3, w4 = st.columns(4)
            w1.number_input("Overs", 0.0, 50.0, 0.0, step=0.1, format="%.1f", key="f_overs",
                            help="e.g. 3.4 = 3 overs and 4 balls")
            w2.number_input("Maidens", 0, 20, 0, key="f_maidens")
            w3.number_input("Runs given", 0, 300, 0, key="f_conceded")
            w4.number_input("Wickets", 0, 10, 0, key="f_wkts")

            st.markdown("**Fielding & extras**")
            f1, f2 = st.columns(2)
            f1.number_input("Catches", 0, 10, 0, key="f_catches")
            f2.number_input("Run outs", 0, 10, 0, key="f_runouts")
            st.checkbox("Player of the match 🏆", key="f_potm")
            st.text_input("Notes", key="f_notes", placeholder="e.g. cover drive was SILKY")
            st.form_submit_button("Save match", type="primary", on_click=add_match, width="stretch")

    if ms:
        with st.container(key="card_charts"):
            st.subheader("📈 Form guide")
            df = pd.DataFrame([m for m in ms if m.get("batted")])
            if not df.empty:
                df["label"] = pd.to_datetime(df["date"]).dt.strftime("%d %b") + " v " + df["opponent"].str.slice(0, 14)
                df["n"] = range(1, len(df) + 1)
                df["Not out"] = df["how_out"].isin(NOT_OUT).map({True: "Not out", False: "Out"})
                st.markdown("**Runs per innings**")
                st.altair_chart(
                    alt.Chart(df).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
                        alt.X("n:O", title=None, axis=alt.Axis(labels=False, ticks=False)),
                        alt.Y("runs:Q", title="Runs"),
                        alt.Color("Not out:N", title=None, legend=alt.Legend(orient="top"),
                                  scale=alt.Scale(domain=["Out", "Not out"], range=["#2e7a49", "#c9a227"])),
                        tooltip=[alt.Tooltip("label:N", title="Match"), "runs:Q", "balls:Q", "how_out:N"],
                    ).properties(height=220), width="stretch")
            bw = pd.DataFrame([m for m in ms if m.get("bowled")])
            if not bw.empty:
                bw["label"] = pd.to_datetime(bw["date"]).dt.strftime("%d %b") + " v " + bw["opponent"].str.slice(0, 14)
                bw["n"] = range(1, len(bw) + 1)
                st.markdown("**Wickets per match**")
                st.altair_chart(
                    alt.Chart(bw).mark_bar(color="#b3202a", cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
                        alt.X("n:O", title=None, axis=alt.Axis(labels=False, ticks=False)),
                        alt.Y("wickets:Q", title="Wickets", axis=alt.Axis(tickMinStep=1)),
                        tooltip=[alt.Tooltip("label:N", title="Match"), "wickets:Q", "conceded:Q"],
                    ).properties(height=180), width="stretch")

    with st.container(key="card_badges"):
        st.subheader("🏅 Badges")
        st.markdown("<div class='badges'>" + "".join(
            f"<span class='badge{'' if got else ' locked'}'>{name}</span>" for name, got in badges(ms)
        ) + "</div>", unsafe_allow_html=True)

    if ms:
        with st.container(key="card_history"):
            st.subheader("📒 Match history")
            for m in reversed(ms):
                d = dt.date.fromisoformat(m["date"]).strftime("%a %d %b %Y")
                bat_txt = (f"{m['runs']}{'*' if m['how_out'] in NOT_OUT else ''} ({m['balls']}b)"
                           if m.get("batted") else "DNB")
                bowl_txt = f" · {m['wickets']}/{m['conceded']} ({balls_to_overs(m['bowl_balls'])} ov)" if m.get("bowled") else ""
                with st.expander(f"{d} · v {m['opponent']} · {bat_txt}{bowl_txt}"):
                    st.markdown(f"**{m['format']}** · {m['result']}"
                                f"{' · 🏆 Player of the match' if m.get('potm') else ''}")
                    if m.get("batted"):
                        st.markdown(f"🏏 {m['runs']} off {m['balls']} · {m['fours']}×4, {m['sixes']}×6 · {m['how_out']}")
                    if m.get("bowled"):
                        st.markdown(f"🔴 {balls_to_overs(m['bowl_balls'])}-{m['maidens']}-{m['conceded']}-{m['wickets']}")
                    if m.get("catches") or m.get("runouts"):
                        st.markdown(f"🧤 {m.get('catches', 0)} catches · {m.get('runouts', 0)} run outs")
                    if m.get("notes"):
                        st.caption(m["notes"])
                    st.button("🗑️ Delete this match", key=f"del_{m['id']}", on_click=delete_match, args=(m["id"],))

    with st.expander("⚙️ Settings & backup"):
        st.text_input("My club / team", value=club, key="club_input",
                      on_change=lambda: st.session_state.store.update(club=st.session_state.club_input.strip()))
        st.caption("Your matches are saved on this phone. Download a backup now and then, just in case.")
        st.download_button("⬇️ Download backup", json.dumps(store, indent=2),
                           file_name=f"{NAME.lower()}-cricket-backup.json", mime="application/json")
        st.file_uploader("Restore from a backup file", type=["json"], key="restore_file", on_change=restore_backup)


# ---------------------------------------------------------------------------
# Match day weather
# ---------------------------------------------------------------------------
WMO = {0: "☀️", 1: "🌤️", 2: "⛅", 3: "☁️", 45: "🌫️", 48: "🌫️", 51: "🌦️", 53: "🌦️", 55: "🌧️", 56: "🌧️",
       57: "🌧️", 61: "🌦️", 63: "🌧️", 65: "🌧️", 66: "🌧️", 67: "🌧️", 71: "🌨️", 73: "🌨️", 75: "❄️",
       77: "🌨️", 80: "🌦️", 81: "🌧️", 82: "⛈️", 85: "🌨️", 86: "❄️", 95: "⛈️", 96: "⛈️", 99: "⛈️"}


@st.cache_data(ttl=86400, show_spinner=False)
def geocode(q: str) -> list[dict]:
    r = requests.get(GEOCODE_URL, params={"name": q, "count": 6, "language": "en", "format": "json"}, timeout=15)
    r.raise_for_status()
    return r.json().get("results") or []


@st.cache_data(ttl=900, show_spinner=False)
def forecast(lat: float, lon: float) -> dict:
    r = requests.get(FORECAST_URL, params={
        "latitude": lat, "longitude": lon, "timezone": "Europe/London", "wind_speed_unit": "mph", "forecast_days": 7,
        "hourly": "temperature_2m,precipitation_probability,precipitation,cloud_cover,relative_humidity_2m,wind_speed_10m",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max",
    }, timeout=20)
    r.raise_for_status()
    return r.json()


def day_verdicts(hourly: pd.DataFrame, day: dt.date) -> dict:
    h = hourly[(hourly["time"].dt.date == day) & (hourly["time"].dt.hour.between(10, 19))]
    if h.empty:
        return {}
    wet = int(((h["precipitation"] >= 0.5) | ((h["precipitation"] >= 0.2) & (h["precipitation_probability"] >= 60))).sum())
    cloud, hum = h["cloud_cover"].mean(), h["relative_humidity_2m"].mean()
    temp, wind = h["temperature_2m"].mean(), h["wind_speed_10m"].max()
    if wet <= 1:
        play = ("✅ Game on", "tip")
    elif wet <= 3:
        play = ("⏸️ Rain breaks likely — covers on standby", "tip warn")
    else:
        play = ("☔ Washout risk — rain stopped play", "tip bad")
    notes = []
    if cloud >= 60 and hum >= 70:
        notes.append("🌀 Overcast & muggy — swing bowler's dream")
    elif cloud <= 35 and temp >= 17:
        notes.append("🏏 Sunny & dry — flat deck, batting paradise")
    if wind >= 20:
        notes.append(f"💨 Gusty ({wind:.0f} mph) — pity whoever's bowling into it")
    if temp < 9:
        notes.append("🧤 Cold one — thermals under the whites")
    if temp >= 25:
        notes.append("🥤 Hot — drinks breaks and sun cream")
    return {"play": play, "notes": notes, "wet": wet}


def set_ground(res: dict):
    st.session_state.store["ground"] = {"name": res["label"], "lat": res["lat"], "lon": res["lon"]}


def match_day_page():
    st.title("⛅ Match day")
    store = st.session_state.store
    ground = store.get("ground")

    with st.expander("📍 Choose your ground" if not ground else f"📍 {ground['name']} — change ground", expanded=not ground):
        q = st.text_input("Town or village", key="ground_q", placeholder="e.g. Stone, Staffordshire")
        if q.strip():
            try:
                res = geocode(q.strip())
            except Exception:
                res = []
                st.error("Couldn't search right now — try again in a moment.")
            for i, r in enumerate(res):
                label = ", ".join(x for x in [r.get("name"), r.get("admin2") or r.get("admin1"), r.get("country_code")] if x)
                st.button(f"Use {label}", key=f"g_{i}", on_click=set_ground,
                          args=({"label": label, "lat": r["latitude"], "lon": r["longitude"]},))
    if not ground:
        st.info("Pick your home ground above to get the match-day forecast.")
        return

    try:
        data = forecast(ground["lat"], ground["lon"])
    except Exception as e:
        st.error("Couldn't reach the weather service. Try again shortly.")
        st.caption(str(e))
        return
    hourly = pd.DataFrame(data["hourly"])
    hourly["time"] = pd.to_datetime(hourly["time"])
    hourly["precipitation_probability"] = hourly["precipitation_probability"].fillna(0)
    daily = pd.DataFrame(data["daily"])
    daily["time"] = pd.to_datetime(daily["time"])

    today = dt.datetime.now(TZ).date()
    month = today.month
    if month in (10, 11, 12, 1, 2, 3):
        st.markdown("<div class='tip warn'>❄️ It's the off-season — perfect for indoor nets. "
                    "Here's the outlook anyway, for training runs and dreaming of April.</div>", unsafe_allow_html=True)

    v = day_verdicts(hourly, today) or day_verdicts(hourly, today + dt.timedelta(days=1))
    with st.container(key="card_today"):
        st.subheader(f"🏟️ {ground['name']}")
        if v:
            st.markdown(f"<div class='{v['play'][1]}'><b>Today (10am–7pm): {v['play'][0]}</b></div>", unsafe_allow_html=True)
            for n in v["notes"]:
                st.markdown(f"<div class='tip'>{n}</div>", unsafe_allow_html=True)
        h = hourly[(hourly["time"] >= pd.Timestamp(dt.datetime.now(TZ).replace(tzinfo=None)).floor("h"))].head(12)
        st.markdown(stats_html([
            ("Now", f"{h.iloc[0]['temperature_2m']:.0f}°C", ""),
            ("Rain chance", f"{h['precipitation_probability'].max():.0f}%", "next 12 hours"),
            ("Wind", f"{h['wind_speed_10m'].max():.0f} mph", "max, next 12 hours"),
            ("Cloud", f"{h['cloud_cover'].mean():.0f}%", "swing-o-meter"),
        ]), unsafe_allow_html=True)

    with st.container(key="card_week"):
        st.subheader("📅 The week ahead")
        rows = []
        for _, r in daily.iterrows():
            d = r["time"].date()
            vv = day_verdicts(hourly, d)
            name = "Today" if d == today else ("Tomorrow" if d == today + dt.timedelta(days=1) else r["time"].strftime("%a %d"))
            verdict = vv["play"][0].split(" — ")[0] if vv else "–"
            rows.append(
                f"<div class='day'><div class='d'>{name}</div><div class='i'>{WMO.get(int(r['weather_code']), '🌡️')}</div>"
                f"<div class='v'>{verdict}</div>"
                f"<div class='w'>{r['temperature_2m_max']:.0f}° · 💧{(r['precipitation_probability_max'] or 0):.0f}%<br>"
                f"💨{r['wind_speed_10m_max']:.0f} mph</div></div>"
            )
        st.markdown("".join(rows), unsafe_allow_html=True)
        st.caption("Verdicts look at 10am–7pm, roughly match hours. Weather by Open-Meteo.")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
apply_theme()
LIVE = st.Page(live_page, title="Live", icon="🔴", url_path="live", default=True)
MINE = st.Page(my_cricket_page, title="My cricket", icon="📒", url_path="my-cricket")
DAY = st.Page(match_day_page, title="Match day", icon="⛅", url_path="match-day")
nav = st.navigation([LIVE, MINE, DAY], position="hidden")
pin_gate()
load_store()

st.markdown(f"<div class='head' style='font-size:1.05rem;margin-bottom:4px'>🏏 {APP_TITLE}</div>", unsafe_allow_html=True)
with st.container(horizontal=True, gap="small", key="navbar"):
    for page in (LIVE, MINE, DAY):
        state = "on" if page.url_path == nav.url_path else "off"
        with st.container(key=f"navlink_{state}_{page.url_path or 'home'}", width="content"):
            st.page_link(page, label=page.title, icon=page.icon, width="content")

nav.run()
st.markdown(f"<div class='footer'>Made with ❤️ for {NAME} by {GIFT_FROM} · Happy Christmas 🎄</div>", unsafe_allow_html=True)
persist()
