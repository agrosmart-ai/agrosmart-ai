"""Read-only ESP32 smart irrigation dashboard using the Blynk HTTPS API."""

from datetime import datetime, timedelta, timezone
import math

import pandas as pd
import requests
import streamlit as st

st.set_page_config(
    page_title="AI Smart Irrigation",
    page_icon="🌱",
    layout="wide",
)

st.title("🌱 AI Smart Irrigation System")
st.caption("ESP32 · Blynk Cloud · Sensor monitoring and AI forecast")
st.caption("Read-only dashboard — irrigation control stays on the ESP32.")

# Store credentials in Streamlit Cloud > App settings > Secrets.
# Never place the actual device token in GitHub.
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

# V0: moisture, V1: temperature, V2: humidity, V3: pump command
# Optional future datastreams:
# V4: 1h forecast, V5: 3h forecast, V6: 6h forecast
# V7: irrigation recommendation (0/1), V8: forecast validity (0/1)
# Keep V8 at 0 until the ESP32 actually computes a valid forecast.

def blynk_read(endpoint):
    response = requests.get(
        f"{SERVER}/external/api/{endpoint}",
        params={"token": TOKEN},
        timeout=8,
    )
    response.raise_for_status()
    return response.json()


def number(data, pin, minimum=None, maximum=None):
    """Return a valid numeric reading; leave missing or invalid values blank."""
    raw = data.get(pin)
    if raw is None:
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    if minimum is not None and value < minimum:
        return None
    if maximum is not None and value > maximum:
        return None
    return value


def display_value(value, unit, digits=1):
    return "—" if value is None else f"{value:.{digits}f}{unit}"


def binary_status(value, on, off):
    if value == 1:
        return on
    if value == 0:
        return off
    return "Unavailable"


if "reading_history" not in st.session_state:
    st.session_state.reading_history = []


@st.fragment(run_every=REFRESH_SECONDS)
def dashboard():
    try:
        online = blynk_read("isHardwareConnected") is True
        raw_data = blynk_read("getAll")
        if not isinstance(raw_data, dict) or "error" in raw_data:
            raise ValueError("Invalid data response")
        data = {str(key).lower(): value for key, value in raw_data.items()}
    except Exception:
        # Do not print request errors: their URLs can contain the token.
        st.error("Unable to read Blynk. Check the token, Blynk server and internet connection.")
        return

    fetched_at = datetime.now(MY_TIME)

    if online:
        st.success("ESP32 connected to Blynk")
    else:
        st.warning("ESP32 offline — the readings below are last stored values, not live readings.")

    st.caption(
        f"API retrieved: {fetched_at.strftime('%d %b %Y, %I:%M:%S %p')} (MYT) "
        f"| Refresh every {REFRESH_SECONDS} seconds"
    )
    st.caption("Blynk returns stored values; even an online ESP32 may have stale sensor values. Retrieval time is not the original measurement timestamp.")

    soil = number(data, "v0", 0, 100)
    temperature = number(data, "v1")
    humidity = number(data, "v2", 0, 100)
    pump = number(data, "v3")

    st.subheader("Latest Blynk sensor values" if online else "Last stored sensor data")

    c1, c2 = st.columns(2)
    c1.metric("Soil Moisture", display_value(soil, "%"))
    c2.metric("Temperature", display_value(temperature, " °C"))

    c3, c4 = st.columns(2)
    c3.metric("Air Humidity", display_value(humidity, "%"))
    c4.metric("Pump Command", binary_status(pump, "ON", "OFF"))

    if soil is None or temperature is None or humidity is None:
        st.info("One or more sensor datastreams are missing or invalid.")

    st.divider()
    st.subheader("AI soil moisture forecast")

    # Do not create estimated/dummy predictions or treat unset defaults as AI output.
    ready = online and number(data, "v8") == 1
    predictions = [
        number(data, "v4", 0, 100) if ready else None,
        number(data, "v5", 0, 100) if ready else None,
        number(data, "v6", 0, 100) if ready else None,
    ]

    cols = st.columns(3)
    for col, label, value in zip(cols, ["1 Hour", "3 Hours", "6 Hours"], predictions):
        col.metric(label, display_value(value, "%"))

    if ready and any(value is not None for value in predictions):
        recommendation = number(data, "v7")
        st.metric(
            "AI irrigation recommendation",
            binary_status(recommendation, "IRRIGATION REQUIRED", "NOT REQUIRED"),
        )
        st.caption("Forecast values are reported by the ESP32, not generated by the dashboard.")
    else:
        st.info("AI forecast unavailable. Waiting for a valid prediction from the ESP32.")

    st.divider()
    st.subheader("Soil moisture monitoring")

    # The history records queries while this Streamlit browser session is open.
    # It is not historical sensor data downloaded from Blynk.
    if online and soil is not None:
        now = fetched_at.replace(microsecond=0)
        history = st.session_state.reading_history
        if not history or (now - history[-1]["Retrieved at (MYT)"]).total_seconds() >= REFRESH_SECONDS - 1:
            history.append({
                "Retrieved at (MYT)": now,
                "Soil Moisture (%)": soil,
                "Temperature (°C)": temperature,
                "Humidity (%)": humidity,
                "Pump command": binary_status(pump, "ON", "OFF"),
            })
        # Limit memory and downloads to the most recent 360 polls (~90 minutes).
        st.session_state.reading_history = history[-360:]

    history = st.session_state.reading_history
    if history:
        df = pd.DataFrame(history)
        graph = df.set_index("Retrieved at (MYT)")[["Soil Moisture (%)"]]
        st.line_chart(graph)
        st.caption("Graph shows Blynk values retrieved during this browser session; repeated values are possible.")
        st.download_button(
            "Download session data (CSV)",
            df.to_csv(index=False).encode("utf-8"),
            file_name="irrigation_dashboard_session.csv",
            mime="text/csv",
            key="download_session_data",
        )
    else:
        st.info("Waiting for an online ESP32 and valid moisture reading.")


dashboard()
