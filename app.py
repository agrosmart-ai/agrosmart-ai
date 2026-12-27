"""Neon AI irrigation dashboard — read-only, actual ESP32 values via Blynk."""
from datetime import datetime, timedelta, timezone
import math

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(page_title="AI Smart Irrigation", page_icon="🌱", layout="wide")

# Dashboard palette
BG = "#080F1D"
PANEL = "#101D30"
TEXT = "#E9F7FF"
MUTED = "#A4B8D0"
GRID = "#253A51"
GREEN = "#28FFC1"
AMBER = "#FFC35B"
BLUE = "#30D8FF"
PURPLE = "#C39BFF"
PINK = "#FF78C9"
CYAN = "#6AF5FF"

# Explicit colors keep the presentation consistent in light or dark system themes.
st.markdown("""
<style>
.stApp {
    background: radial-gradient(ellipse at 12% 0%, #133328 0%, transparent 38%),
                radial-gradient(ellipse at 94% 6%, #18284C 0%, transparent 40%),
                #080F1D;
    color: #E9F7FF;
    color-scheme: dark;
}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stAppViewContainer"] .block-container {
    max-width: 1440px; padding: 2.2rem 2.2rem 2.5rem;
}
h1,h2,h3,h4,p, label, [data-testid="stCaptionContainer"] {color: #E9F7FF;}
[data-testid="stCaptionContainer"] p {color: #A4B8D0;}
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #101D30; border-color: #28405B;
    border-radius: 18px;
}
[data-testid="stTabs"] button {color: #A4B8D0;}
[data-testid="stTabs"] button[aria-selected="true"] {color: #28FFC1;}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {background-color:#28FFC1;}
[data-testid="stDownloadButton"] button {
    background: #142B33; border: 1px solid #28FFC1; color: #D5FFF0;
    border-radius: 12px;
}
[data-testid="stDownloadButton"] button p {color: #D5FFF0;}
.hero {
    border: 1px solid #315961; border-radius: 22px;
    background: linear-gradient(115deg, #12352F, #102138 66%, #20214A);
    padding: 24px 28px; margin-bottom: 12px;
}
.hero .eyebrow {font-size: 11px; font-weight: 700; letter-spacing: 2px; color: #67F0C8;}
.hero h1 {font-size: clamp(1.6rem, 4vw, 2.8rem); margin: 8px 0 5px; padding: 0;
    color: #F0FFFF; letter-spacing: -0.035em; line-height:1.16;}
.hero .subtitle {color: #ADC9DC; font-size: .93rem; line-height:1.5;}
.statusbox {
    border: 1px solid #2F455F; border-radius: 14px; background: #101D30;
    padding: 16px 18px; min-height: 112px; box-sizing: border-box;
}
.statusbox .label {color:#A4B8D0; font-size: 0.76rem; font-weight: 600; text-transform: uppercase;
    letter-spacing: .08em; margin-bottom: 5px;}
.statusbox .value {font-size: 1.35rem; font-weight: 750; line-height:1.2; margin-bottom: 5px;}
.statusbox .hint {color:#A4B8D0; font-size:.78rem; line-height:1.4;}
.section-title {font-size:1.32rem; font-weight:700; color:#E9F7FF; margin:16px 0 2px;}
.section-hint {font-size:0.83rem; color:#A4B8D0; margin-bottom:8px;}
.gauge-label {font-size: 1rem; font-weight: 650; color:#E9F7FF; text-align:center; margin-top:8px;}
@media(max-width:768px){
  [data-testid="stAppViewContainer"] .block-container {padding: 1.1rem .85rem 2rem;}
  .hero {padding: 18px;}
  .statusbox {min-height: 100px;}
}
</style>
<div class="hero">
  <div class="eyebrow">SMART AGRICULTURE / EDGE AI</div>
  <h1>AI Smart Irrigation</h1>
  <div class="subtitle">Environmental monitoring · Soil moisture forecasting · ESP32 + Blynk Cloud</div>
</div>
""", unsafe_allow_html=True)

# Credentials remain in Streamlit Secrets. Never include the token in GitHub.
try:
    TOKEN = str(st.secrets["BLYNK_TOKEN"]).strip()
    SERVER = str(st.secrets.get("BLYNK_SERVER", "https://blynk.cloud")).rstrip("/")
except Exception:
    st.error("Blynk credentials are missing. Add BLYNK_TOKEN in Streamlit Secrets.")
    st.stop()

if not TOKEN or not SERVER.startswith("https://"):
    st.error("Check BLYNK_TOKEN and BLYNK_SERVER in Streamlit Secrets.")
    st.stop()

REFRESH_SECONDS = 15
MY_TIME = timezone(timedelta(hours=8))
CHART_CONFIG = {"displayModeBar": False, "responsive": True}

# Datastreams match the existing ESP32 and Blynk setup:
# V0 soil moisture, V1 temperature, V2 humidity, V3 pump command.
# V4/V5/V6 are 1/3/6-hour soil moisture forecasts.
# V7 optional irrigation recommendation. V8 forecast validity (1 = valid).


def blynk_read(endpoint):
    response = requests.get(
        f"{SERVER}/external/api/{endpoint}",
        params={"token": TOKEN},
        timeout=8,
    )
    response.raise_for_status()
    return response.json()


def number(data, pin, minimum=None, maximum=None):
    """Missing, invalid and nonfinite values remain unavailable."""
    try:
        v = float(data.get(pin))
    except (ValueError, TypeError):
        return None
    if not math.isfinite(v):
        return None
    if minimum is not None and v < minimum:
        return None
    if maximum is not None and v > maximum:
        return None
    return v


def section(title, hint):
    st.markdown(
        f'<div class="section-title">{title}</div>'
        f'<div class="section-hint">{hint}</div>',
        unsafe_allow_html=True,
    )


def status_card(label, value, color, hint):
    # Only fixed labels/status strings are passed here, not arbitrary API text.
    st.markdown(
        f'<div class="statusbox" style="border-top:2px solid {color}">'
        f'<div class="label">{label}</div>'
        f'<div class="value" style="color:{color}">{value}</div>'
        f'<div class="hint">{hint}</div></div>',
        unsafe_allow_html=True,
    )


def gauge(label, value, unit, maximum, color, key):
    """Neon semicircular gauge. Missing values never display a fake zero."""
    st.markdown(f'<div class="gauge-label">{label}</div>', unsafe_allow_html=True)
    valid = value is not None
    fig = go.Figure(go.Indicator(
        mode="gauge+number" if valid else "gauge",
        value=value if valid else 0,
        number={
            "suffix": unit,
            "valueformat": ".2f",
            "font": {"size": 32, "color": color},
        },
        gauge={
            "shape": "angular",
            "axis": {
                "range": [0, maximum],
                "tickmode": "array",
                "tickvals": [0, maximum / 2, maximum],
                "tickfont": {"size": 12, "color": MUTED},
                "tickcolor": GRID,
                "tickwidth": 1,
            },
            "bar": {"color": color if valid else "rgba(0,0,0,0)", "thickness": .72},
            "bgcolor": "#263A52",
            "borderwidth": 0,
        },
        domain={"x": [0.06, 0.94], "y": [0.08, 0.95]},
    ))
    if not valid:
        fig.add_annotation(x=.5, y=.22, xref="paper", yref="paper",
                           text="Unavailable", showarrow=False,
                           font={"color": MUTED, "size": 16})
    fig.update_layout(
        height=192,
        paper_bgcolor=PANEL,
        plot_bgcolor=PANEL,
        font={"family": "Arial, sans-serif", "color": TEXT},
        margin={"l": 15, "r": 15, "t": 8, "b": 3},
    )
    st.plotly_chart(fig, use_container_width=True, theme=None,
                    config=CHART_CONFIG, key=key)


def history_chart(df, column, label, unit, color, fill, background, key):
    """Plot API retrieval history; not the original sensor timestamps."""
    fig = go.Figure()
    if column in df:
        fig.add_trace(go.Scatter(
            x=df["Retrieved at (MYT)"],
            y=df[column],
            name=label,
            mode="lines+markers",
            line={"color": color, "width": 2.6},
            marker={"size": 4, "color": color},
            fill="tozeroy",
            fillcolor=fill,
            connectgaps=False,
            hovertemplate="%{x|%d %b %H:%M:%S}<br>%{y:.2f}" + unit + "<extra></extra>",
        ))
    fig.update_layout(
        height=330,
        paper_bgcolor=PANEL,
        plot_bgcolor=background,
        font={"family": "Arial, sans-serif", "color": TEXT, "size": 12},
        margin={"l": 16, "r": 22, "t": 15, "b": 16},
        hovermode="x unified",
        hoverlabel={"bgcolor": "#162940", "font_color": TEXT, "bordercolor": color},
        showlegend=False,
        xaxis={"title": "API retrieval time (MYT)", "gridcolor": GRID,
               "tickfont": {"color": MUTED}, "zeroline": False,
               "tickformat": "%H:%M:%S", "automargin": True},
        yaxis={"title": label + " (" + unit.strip() + ")", "gridcolor": GRID,
               "tickfont": {"color": MUTED}, "zeroline": False, "automargin": True},
    )
    if column in df:
        values = pd.to_numeric(df[column], errors="coerce").dropna()
        if not values.empty:
            low, high = float(values.min()), float(values.max())
            pad = max((high - low) * .18, 1.0)
            fig.update_yaxes(range=[max(0, low - pad), min(60 if unit.strip() == "°C" else 100, high + pad)])
    st.plotly_chart(fig, use_container_width=True, theme=None,
                    config=CHART_CONFIG, key=key)


if "reading_history" not in st.session_state:
    st.session_state.reading_history = []


@st.fragment(run_every=REFRESH_SECONDS)
def dashboard():
    try:
        online = blynk_read("isHardwareConnected") is True
        raw_data = blynk_read("getAll")
        if not isinstance(raw_data, dict) or "error" in raw_data:
            raise ValueError("Invalid response")
        data = {str(k).lower(): v for k, v in raw_data.items()}
    except Exception:
        # Request URLs may contain the token; do not print exception details.
        st.error("Unable to read Blynk. Check the token, Blynk server and internet connection.")
        return

    fetched_at = datetime.now(MY_TIME)
    soil = number(data, "v0", 0, 100)
    temperature = number(data, "v1", 0, 60)
    humidity = number(data, "v2", 0, 100)
    pump = number(data, "v3")
    ready = online and number(data, "v8") == 1
    predictions = [number(data, pin, 0, 100) if ready else None
                   for pin in ("v4", "v5", "v6")]
    recommendation = number(data, "v7") if ready and all(v is not None for v in predictions) else None

    status_cols = st.columns(3, gap="small")
    with status_cols[0]:
        status_card("ESP32 connection", "● Online" if online else "● Offline",
                    GREEN if online else AMBER,
                    "Connected to Blynk Cloud" if online else "Last stored sensor values only")
    with status_cols[1]:
        status_card("AI forecast status", "Valid" if ready and all(v is not None for v in predictions) else "Unavailable",
                    CYAN if ready and all(v is not None for v in predictions) else AMBER,
                    "Inference reported by ESP32" if ready and all(v is not None for v in predictions) else "Waiting for valid ESP32 forecasts")
    with status_cols[2]:
        status_card("Pump command", "ON" if pump == 1 else "OFF" if pump == 0 else "Unavailable",
                    GREEN if pump == 1 else MUTED,
                    "Latest Blynk command; not water-flow feedback.")

    st.caption(f"API retrieved: {fetched_at.strftime('%d %b %Y, %I:%M:%S %p')} MYT · Auto-refresh every {REFRESH_SECONDS}s")
    if not online:
        st.warning("ESP32 is offline. Sensor values and pump command may be stale; forecasts are hidden.")

    section("Environmental monitoring", "Latest sensor values stored in Blynk")
    for col, spec in zip(st.columns(3, gap="small"), [
        ("Soil moisture", soil, "%", 100, GREEN, "soil"),
        ("Air temperature", temperature, " °C", 60, AMBER, "temp"),
        ("Air humidity", humidity, "%", 100, BLUE, "humidity"),
    ]):
        with col:
            with st.container(border=True):
                gauge(*spec)
    if any(v is None for v in (soil, temperature, humidity)):
        st.info("One or more sensor datastreams are missing or invalid.")

    section("AI soil moisture forecast", "Predicted moisture at future horizons · computed on the ESP32")
    for col, label, value, color, horizon in zip(
        st.columns(3, gap="small"),
        ["1 hour ahead", "3 hours ahead", "6 hours ahead"],
        predictions, [CYAN, PURPLE, PINK], [1, 3, 6]
    ):
        with col:
            with st.container(border=True):
                gauge(label, value, "%", 100, color, f"forecast_{horizon}")
                st.caption("Random Forest" if horizon in (1, 3) else "Decision Tree")

    if recommendation == 1:
        status_card("AI irrigation recommendation", "IRRIGATION REQUIRED", AMBER,
                    "Recommendation reported by the ESP32.")
    elif recommendation == 0:
        status_card("AI irrigation recommendation", "NOT REQUIRED", GREEN,
                    "Recommendation reported by the ESP32.")
    else:
        status_card("AI irrigation recommendation", "Unavailable", MUTED,
                    "No valid irrigation recommendation is being reported.")

    # Do not generate dummy predictions or add guessed recommendations.
    # History consists only of actual API polls in this open browser session.
    if online and any(v is not None for v in (soil, temperature, humidity)):
        now = fetched_at.replace(microsecond=0)
        history = st.session_state.reading_history
        if not history or (now - history[-1]["Retrieved at (MYT)"]).total_seconds() >= REFRESH_SECONDS - 1:
            history.append({
                "Retrieved at (MYT)": now,
                "Soil Moisture (%)": soil,
                "Temperature (°C)": temperature,
                "Humidity (%)": humidity,
                "Pump command": "ON" if pump == 1 else "OFF" if pump == 0 else "Unavailable",
                "Forecast 1h (%)": predictions[0],
                "Forecast 3h (%)": predictions[1],
                "Forecast 6h (%)": predictions[2],
            })
        st.session_state.reading_history = history[-360:]

    section("Sensor trends", "Recent readings retrieved during this dashboard session")
    history = st.session_state.reading_history
    if history:
        df = pd.DataFrame(history)
        tabs = st.tabs(["Soil moisture", "Temperature", "Humidity"])
        chart_specs = [
            ("Soil Moisture (%)", "Soil moisture", "%", GREEN,
             "rgba(40,255,193,0.13)", "#0C2C2B", "soil_graph"),
            ("Temperature (°C)", "Temperature", " °C", AMBER,
             "rgba(255,195,91,0.14)", "#312616", "temperature_graph"),
            ("Humidity (%)", "Air humidity", "%", BLUE,
             "rgba(48,216,255,0.14)", "#102C43", "humidity_graph"),
        ]
        for tab, spec in zip(tabs, chart_specs):
            with tab:
                with st.container(border=True):
                    history_chart(df, *spec)
        st.download_button(
            "Download session readings (CSV)",
            df.to_csv(index=False).encode("utf-8"),
            file_name="irrigation_dashboard_session.csv",
            mime="text/csv",
            key="download_session_data",
        )
    else:
        st.info("Waiting for an online ESP32 and valid sensor readings.")

    st.caption("Read-only dashboard. Irrigation control stays on the ESP32. Blynk returns stored values that may be stale even when the device is online. Graph times are retrieval times, not original sensor measurement times.")


dashboard()
