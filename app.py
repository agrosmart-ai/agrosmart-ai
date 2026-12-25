
import streamlit as st
import pandas as pd
import joblib
import matplotlib.pyplot as plt
from sklearn.tree import plot_tree
import math

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AgroSmart AI",
    page_icon="🌱",
    layout="wide"
)

@st.cache_resource
def load_model():
    return joblib.load("irrigation_model.pkl")

model = load_model()


# ==========================================
# FUTURISTIC DARK MODE DESIGN
# ==========================================

st.html("""
<style>

.stApp {
    background: linear-gradient(
        135deg, #020617, #0F172A, #10251F
    );
}

h1 {
    color: #4ADE80 !important;
    text-shadow: 0 0 20px #22C55E55;
}

h2, h3 {
    color: #E2E8F0 !important;
}

[data-testid="stMetric"] {
    background: #1E293B;
    padding: 20px;
    border-radius: 18px;
    border: 1px solid #334155;
}

[data-testid="stMetricValue"] {
    color: #4ADE80;
}

.stButton > button {
    background: linear-gradient(
        90deg, #22C55E, #4ADE80
    );
    color: #052E16;
    font-weight: bold;
    border-radius: 14px;
    border: none;
    width: 100%;
    min-height: 50px;
    box-shadow: 0 0 18px #22C55E44;
}

.stButton > button:hover {
    background: #86EFAC;
    color: #052E16;
    box-shadow: 0 0 25px #22C55E88;
}

.gauge-card {
    background: linear-gradient(
        145deg, #1E293B, #0F172A
    );
    border: 1px solid #334155;
    border-radius: 22px;
    padding: 16px 8px;
    text-align: center;
    margin-bottom: 15px;
}

.gauge-title {
    color: #CBD5E1;
    font-size: 16px;
    font-weight: 600;
}

.gauge-subtitle {
    color: #94A3B8;
    font-size: 10px;
    letter-spacing: 1px;
    margin-top: 5px;
}

.gauge-progress {
    animation: gaugeFill 0.8s ease-out;
}

@keyframes gaugeFill {
    from {
        stroke-dashoffset: 440;
    }
}

.result-card {
    background: #1E293B;
    padding: 25px;
    border-radius: 20px;
    text-align: center;
    margin-top: 15px;
}

</style>
""")


# ==========================================
# CIRCULAR GAUGE FUNCTION
# ==========================================

def circular_gauge(
    label,
    value,
    minimum,
    maximum,
    unit,
    color,
    subtitle
):

    percentage = (
        (value - minimum) /
        (maximum - minimum)
    )

    percentage = max(
        0, min(1, percentage)
    )

    radius = 70

    circumference = (
        2 * math.pi * radius
    )

    offset = circumference * (
        1 - percentage
    )

    html = f"""
    <div class="gauge-card">

        <svg
            viewBox="0 0 180 180"
            width="100%"
            style="max-width:220px;"
            xmlns="http://www.w3.org/2000/svg"
        >

            <circle
                cx="90"
                cy="90"
                r="{radius}"
                fill="none"
                stroke="#334155"
                stroke-width="12"
            />

            <circle
                class="gauge-progress"
                cx="90"
                cy="90"
                r="{radius}"
                fill="none"
                stroke="{color}"
                stroke-width="12"
                stroke-linecap="round"
                stroke-dasharray="{circumference}"
                stroke-dashoffset="{offset}"
                transform="rotate(-90 90 90)"
                style="filter:drop-shadow(
                    0 0 6px {color}
                );"
            />

            <text
                x="90"
                y="96"
                text-anchor="middle"
                fill="{color}"
                font-size="32"
                font-weight="bold"
            >{value}{unit}</text>

            <text
                x="90"
                y="117"
                text-anchor="middle"
                fill="#94A3B8"
                font-size="10"
            >{subtitle}</text>

        </svg>

        <div class="gauge-title">
            {label}
        </div>

        <div class="gauge-subtitle">
            ENVIRONMENTAL INPUT
        </div>

    </div>
    """

    st.html(html)


# ==========================================
# DASHBOARD HEADER
# ==========================================

st.title("🌱 AgroSmart AI")

st.subheader(
    "Intelligent Irrigation & Decision Support System"
)

st.caption(
    "ESP32 | IoT | Decision Tree Machine Learning"
)

st.divider()

a, b, c = st.columns(3)

a.metric(
    "AI Model",
    "Decision Tree"
)

b.metric(
    "Input Features",
    "3"
)

c.metric(
    "Model Status",
    "Ready"
)

tab1, tab2 = st.tabs([
    "🧠 AI Prediction",
    "🌳 Model Analysis"
])


# ==========================================
# AI PREDICTION TAB
# ==========================================

with tab1:

    st.header("Environmental Input")

    st.info(
        "Simulation Mode — Manual sensor inputs"
    )

    col1, col2, col3 = st.columns(3)

    # SOIL MOISTURE

    with col1:

        gauge1 = st.container()

        soil = st.slider(
            "💧 Soil Moisture (%)",
            0,
            100,
            40
        )

        with gauge1:

            circular_gauge(
                "Soil Moisture",
                soil,
                0,
                100,
                "%",
                "#4ADE80",
                "SOIL MOISTURE"
            )

    # TEMPERATURE

    with col2:

        gauge2 = st.container()

        temp = st.slider(
            "🌡️ Temperature (°C)",
            15,
            45,
            35
        )

        with gauge2:

            circular_gauge(
                "Temperature",
                temp,
                15,
                45,
                "°C",
                "#FBBF24",
                "TEMPERATURE"
            )

    # HUMIDITY

    with col3:

        gauge3 = st.container()

        humidity = st.slider(
            "☁️ Humidity (%)",
            0,
            100,
            60
        )

        with gauge3:

            circular_gauge(
                "Humidity",
                humidity,
                0,
                100,
                "%",
                "#38BDF8",
                "HUMIDITY"
            )

    # CREATE MODEL INPUT

    sample = pd.DataFrame(
        [[soil, temp, humidity]],
        columns=[
            "Soil_Moisture",
            "Temperature",
            "Humidity"
        ]
    )

    # AI PREDICTION

    if st.button("🧠 Run AI Prediction"):

        prediction = model.predict(
            sample
        )[0]

        st.divider()

        st.header(
            "AI Prediction Result"
        )

        if prediction == 1:

            status = "PUMP ON"
            message = "IRRIGATION REQUIRED"
            color = "#4ADE80"
            symbol = "💧"

        else:

            status = "PUMP OFF"
            message = "IRRIGATION NOT REQUIRED"
            color = "#F87171"
            symbol = "🌱"

        st.html(f"""
        <div class="result-card"
            style="
                border:1px solid {color};
                box-shadow:0 0 20px {color}33;
            "
        >

            <div style="font-size:35px;">
                {symbol}
            </div>

            <div style="
                color:{color};
                font-size:38px;
                font-weight:bold;
                text-shadow:0 0 15px {color}55;
            ">
                {status}
            </div>

            <div style="
                color:#CBD5E1;
                font-size:16px;
                letter-spacing:2px;
            ">
                {message}
            </div>

            <p style="color:#94A3B8;">
                Recommended Pump Status
            </p>

        </div>
        """)

        # EXPLAINABLE AI

        st.subheader(
            "Explainable AI — Decision Path"
        )

        tree = model.tree_

        path = model.decision_path(
            sample
        )

        leaf = model.apply(
            sample
        )[0]

        for node in path.indices:

            if node == leaf:
                continue

            feature = tree.feature[node]

            threshold = tree.threshold[node]

            value = sample.iloc[0, feature]

            name = sample.columns[feature]

            operator = (
                "<="
                if value <= threshold
                else ">"
            )

            st.write(
                f"Node {node}: {name} = {value} "
                f"{operator} {threshold:.2f}"
            )

        st.write(
            f"Final prediction class: {prediction}"
        )

        st.caption(
            "Prediction generated by the trained "
            "Decision Tree model."
        )

    st.warning(
        "Simulation only. This application does not "
        "control the physical water pump."
    )


# ==========================================
# MODEL ANALYSIS TAB
# ==========================================

with tab2:

    st.header(
        "Decision Tree Visualization"
    )

    fig, ax = plt.subplots(
        figsize=(16, 8)
    )

    fig.patch.set_facecolor(
        "#0F172A"
    )

    ax.set_facecolor(
        "#0F172A"
    )

    artists = plot_tree(
        model,
        feature_names=[
            "Soil Moisture",
            "Temperature",
            "Humidity"
        ],
        class_names=[
            "Pump OFF",
            "Pump ON"
        ],
        filled=True,
        rounded=True,
        fontsize=10,
        ax=ax
    )

    for artist in artists:

        artist.set_color(
            "#0F172A"
        )

        patch = artist.get_bbox_patch()

        if patch is not None:

            patch.set_edgecolor(
                "#4ADE80"
            )

            patch.set_linewidth(
                1.5
            )

        arrow = getattr(
            artist,
            "arrow_patch",
            None
        )

        if arrow is not None:

            arrow.set_color(
                "#94A3B8"
            )

    fig.tight_layout()

    st.pyplot(fig)

    plt.close(fig)

    # FEATURE IMPORTANCE

    st.subheader(
        "AI Feature Importance"
    )

    importance = pd.DataFrame({
        "Feature": [
            "Soil Moisture",
            "Temperature",
            "Humidity"
        ],
        "Importance":
            model.feature_importances_
    })

    fig2, ax2 = plt.subplots(
        figsize=(9, 4)
    )

    fig2.patch.set_facecolor(
        "#0F172A"
    )

    ax2.set_facecolor(
        "#0F172A"
    )

    ax2.barh(
        importance["Feature"],
        importance["Importance"],
        color=[
            "#4ADE80",
            "#FBBF24",
            "#38BDF8"
        ]
    )

    ax2.set_xlim(
        0, 1.12
    )

    ax2.set_xlabel(
        "Feature Importance",
        color="#CBD5E1"
    )

    ax2.tick_params(
        colors="#CBD5E1"
    )

    ax2.invert_yaxis()

    for spine in ax2.spines.values():

        spine.set_visible(
            False
        )

    for i, value in enumerate(
        importance["Importance"]
    ):

        ax2.text(
            value + 0.015,
            i,
            f"{value:.3f}",
            color="#F1F5F9",
            va="center"
        )

    fig2.tight_layout()

    st.pyplot(fig2)

    plt.close(fig2)

    # MODEL INFORMATION

    st.subheader(
        "Model Information"
    )

    st.write(
        "Algorithm: Decision Tree Classifier"
    )

    st.write(
        "Dataset: 252 synthetic samples"
    )

    st.write(
        "Training and testing split: 80:20"
    )

    st.write(
        f"Tree depth: {model.get_depth()}"
    )

    st.write(
        f"Number of leaves: {model.get_n_leaves()}"
    )

    st.info(
        "The model was trained on synthetic data. "
        "Real-world agricultural validation is required."
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "AgroSmart AI | Final Year Project | "
    "Artificial Intelligence & Internet of Things"
)

