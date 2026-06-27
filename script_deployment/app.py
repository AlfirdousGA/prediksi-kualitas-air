
import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime
from streamlit_autorefresh import st_autorefresh
from streamlit_option_menu import option_menu
from analisis import get_data, get_list_periode, analisis_semua_periode, filter_periode
from config import API_GET, API_POST, PERIODE_GET, PERIODE_POST

st.set_page_config(
    page_title="Prediksi dan Analisis Kualitas Air",
    page_icon="",
    layout="wide"
)

now = datetime.now()

jam = now.strftime("%H:%M")

if jam in ["08:00", "13:00", "16:00"]:

    st_autorefresh(
        interval=60000,
        key="refresh_jadwal"
    )

st.markdown("""
<style>

/* =========================
   GLOBAL
========================= */

.stApp {
    background: #F8FAFC;
    color: #0F172A;
}

.main {
    background: #F1F5F9;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1400px;
}

/* =========================
   SIDEBAR FIX
========================= */

section[data-testid="stSidebar"] {

    background: #DBEAFE !important;
}

[data-testid="stSidebarContent"] {

    background: #DBEAFE !important;
}

section[data-testid="stSidebar"] > div {

    background: #DBEAFE !important;
}

/* =========================
   TITLE
========================= */

.sidebar-title {

    color: #0F172A;

    font-size: 25px;

    font-weight: 700;

    margin-bottom: 28px;

    padding-left: 10px;

    letter-spacing: 0.5px;
}

/* =========================
   OPTION MENU
========================= */

section[data-testid="stSidebar"] ul {
    background: #DBEAFE !important; 
    padding: 10px !important;
    border: none;
}

section[data-testid="stSidebar"] li {

    background: transparent !important;

    margin-bottom: 8px !important;
}

/* =========================
   NAV LINK
========================= */

.nav-link {

    font-size: 16px !important;

    color: #E2E8F0 !important;

    border-radius: 14px !important;

    padding: 14px 18px !important;

    transition: all 0.25s ease !important;

    background: #172033 !important;

    border: 1px solid rgba(255,255,255,0.04);
}

.nav-link:hover {

    background: #1E293B !important;

    color: white !important;

    transform: translateX(4px);
}

.nav-link-selected {

    background: linear-gradient(
        135deg,
        #2563EB,
        #1D4ED8
    ) !important;

    color: white !important;

    font-weight: 600 !important;

    box-shadow:
        0 10px 25px rgba(37,99,235,0.35);

    border: none !important;
}

.nav-link i {

    color: #CBD5E1 !important;

    font-size: 18px !important;
}

/* =========================
   HEADER
========================= */

h1, h2, h3, h4 {
    color: #0F172A !important;
}

p, label {
    color: #334155;
}

/* =========================
   METRIC CARD
========================= */

.metric-card {

    background: #FFFFFF;

    border: 1px solid #CBD5E1;

    border-radius: 22px;

    padding: 28px;

    position: relative;

    overflow: hidden;

    transition: all 0.25s ease;
}

.metric-card:hover {

    transform: translateY(-4px);

    box-shadow:
        0 12px 28px rgba(0,0,0,0.12);
}

.metric-card::before {

    content: "";

    position: absolute;

    top: 0;
    left: 0;

    width: 100%;
    height: 5px;

    background: var(--card-color);
}

.metric-title {

    color: #94A3B8;

    font-size: 15px;

    margin-bottom: 16px;
}

.metric-value {

    color: #0F172A;

    font-size: 42px;

    font-weight: 700;
}

.metric-unit {

    color: #64748B;

    margin-top: 8px;
}

/* =========================
   STATUS CARD
========================= */

.status-card {

    padding: 22px;

    border-radius: 18px;

    font-size: 24px;

    font-weight: 700;

    color: white;

    text-align: center;

    margin-top: 20px;

    box-shadow:
        0 10px 25px rgba(0,0,0,0.15);
}

/* =========================
   ANALISIS CARD
========================= */

.analisis-card {

    background: #FFFFFF;

    color: #0F172A;

    border: 1px solid #CBD5E1;

    box-shadow: 0 4px 16px rgba(0,0,0,0.06);

    padding: 24px;

    border-radius: 22px;

    margin-top: 20px;
}

/* =========================
   DATAFRAME
========================= */

[data-testid="stDataFrame"] {

    border-radius: 16px;

    overflow: hidden;

    border: 1px solid rgba(255,255,255,0.05);
}

/* =========================
   PLOTLY
========================= */

.js-plotly-plot {

    border-radius: 18px;

    overflow: hidden;
}

/* =========================
   SCROLLBAR
========================= */

::-webkit-scrollbar {
    width: 8px;
}

::-webkit-scrollbar-thumb {

    background: #334155;

    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)

with st.sidebar:

    st.markdown("""
    <div class='sidebar-title'>
        Sistem Prediksi
    </div>
    """, unsafe_allow_html=True)

    menu = option_menu(
        menu_title=None,

        options=[
            "Dashboard Utama",
            "pH",
            "Suhu",
            "TDS",
            "Ketinggian_Air",
            "Analisis"
        ],

        icons=[
            "house",
            "droplet",
            "thermometer-half",
            "activity",
            "water",
            "bar-chart"
        ],

        default_index=0,

        styles={

            "container": {
                "padding": "0!important",
                "background-color": "#DBEAFE",
            },

            "icon": {
                "color": "#FFFFFF",
                "font-size": "20px",
            },

            "nav-link": {
                "font-size": "17px",
                "text-align": "left",
                "margin": "10px 0",
                "padding": "16px 20px",
                "border-radius": "16px",

                "background-color": "#1E3A8A",

                "color": "#FFFFFF",

                "--hover-color": "#2563EB",
            },

            "nav-link-selected": {
                "background-color": "#3B82F6",

                "color": "#FFFFFF",

                "font-weight": "700",
            },
        }
    )


try:
    res = requests.get(API_POST, timeout=10)

    if res.status_code != 200:
        st.error("Gagal mengambil data dari API")
        st.stop()

    data = res.json()

except Exception as e:
    st.error(f"Error: {e}")
    st.stop()

if not data or "data" not in data:
    st.warning("Data kosong atau format salah")
    st.write(data)
    st.stop()

records = data["data"]

if not isinstance(records, list) or len(records) == 0:
    st.warning("Tidak ada data prediksi")
    st.stop()

def get_waktu_label(dt_str):

    jam = dt_str.split(" ")[1]

    if jam == "08:00:00":
        return "Pagi"
    elif jam == "13:00:00":
        return "Siang"
    elif jam == "16:00:00":
        return "Sore"

    return jam

df = pd.DataFrame(records)

if "datetime" in df.columns:

    df["datetime"] = pd.to_datetime(
        df["datetime"],
        errors="coerce"
    )

    tanggal_terbaru = (
        df["datetime"]
        .dt.date
        .max()
    )

    df = df[
        df["datetime"].dt.date
        == tanggal_terbaru
    ].copy()

if "datetime" in df.columns:

    df["Waktu"] = df["datetime"].apply(
        lambda x:
        "Pagi" if x.hour == 8
        else "Siang" if x.hour == 13
        else "Sore" if x.hour == 16
        else str(x.hour)
    )

urutan = ["Pagi", "Siang", "Sore"]

df["Waktu"] = pd.Categorical(
    df["Waktu"],
    categories=urutan,
    ordered=True
)

df = df.sort_values("Waktu")

latest = df.iloc[-1]

status = latest["status"]

if status == "Aman":
    warna = "#16A34A"
elif status == "Waspada":
    warna = "#F59E0B"
else:
    warna = "#DC2626"

if menu == "Dashboard Utama":

    st.header("Prediksi dan Analisis Kualitas Air di BUMDEs Jaya Janti")
    st.subheader("Prediksi Parameter")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(f"""
        <div class='metric-card' style='--card-color:#3B82F6;'>
            <div class='metric-title'>pH</div>
            <div class='metric-value'>{latest['pH']}</div>
            <div class="metric-unit" style="color: white;">.</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class='metric-card' style='--card-color:#F97316;'>
            <div class='metric-title'>Suhu</div>
            <div class='metric-value'>{latest['Suhu']}</div>
            <div class='metric-unit'>°C</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class='metric-card' style='--card-color:#8B5CF6;'>
            <div class='metric-title'>TDS</div>
            <div class='metric-value'>{latest['TDS']}</div>
            <div class='metric-unit'>ppm</div>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown(f"""
        <div class='metric-card' style='--card-color:#10B981;'>
            <div class='metric-title'>Ketinggian Air</div>
            <div class='metric-value'>{latest['Ketinggian_Air']}</div>
            <div class='metric-unit'>cm</div>
        </div>
        """, unsafe_allow_html=True)

        st.write("")

    st.markdown(f"""
        <div class='status-card' style='background:{warna};'>
            STATUS : {status}
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    st.markdown(f"""
    <div class='analisis-card'>
        <h3>Keterangan</h3>
        <p>{latest['keterangan']}</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Grafik Prediksi Kualitas Air")

    fig = px.line(
        df,
        x="Waktu",
        y=["pH", "Suhu", "TDS", "Ketinggian_Air"],
        markers=True,
        template="plotly_dark"
    )

    fig.update_layout(
        height=500,
        legend_title="Parameter"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Data Prediksi")

    st.dataframe(
        df[[
            "Waktu",
            "pH",
            "Suhu",
            "TDS",
            "Ketinggian_Air",
            "status",
            "keterangan"
        ]],
        use_container_width=True,
        hide_index=True
    )


elif menu == "pH":

    st.subheader(" Prediksi pH")

    st.metric("Nilai pH Terakhir", latest['pH'])

    fig = px.line(
        df,
        x="Waktu",
        y="pH",
        markers=True,
        template="plotly_dark"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        df[["Waktu", "pH", "status"]],
        use_container_width=True,
        hide_index=True
    )

elif menu == "Suhu":

    st.subheader(" Prediksi Suhu")

    st.metric("Suhu Terakhir", latest['Suhu'])

    fig = px.line(
        df,
        x="Waktu",
        y="Suhu",
        markers=True,
        template="plotly_dark"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        df[["Waktu", "Suhu", "status"]],
        use_container_width=True,
        hide_index=True
    )

elif menu == "TDS":

    st.subheader(" Prediksi TDS")

    st.metric("TDS Terakhir", latest['TDS'])

    fig = px.line(
        df,
        x="Waktu",
        y="TDS",
        markers=True,
        template="plotly_dark"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        df[["Waktu", "TDS", "status"]],
        use_container_width=True,
        hide_index=True
    )

elif menu == "Ketinggian_Air":

    st.subheader(" Prediksi Ketinggian Air")

    st.metric("Ketinggian Air Terakhir", latest['Ketinggian_Air'])

    fig = px.line(
        df,
        x="Waktu",
        y="Ketinggian_Air",
        markers=True,
        template="plotly_dark"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        df[["Waktu", "Ketinggian_Air", "status"]],
        use_container_width=True,
        hide_index=True
    )

elif menu == "Analisis":

    st.subheader(
        "Hasil Analisis Kualitas Air Dalam Periode Budidaya"
    )

    df_history = get_data()

    if df_history.empty:
        st.warning("Data sensor tidak tersedia")
        st.stop()

    list_periode = get_list_periode(df_history)

    if not list_periode:
        st.warning("Data periode tidak tersedia")
        st.stop()

    hasil_analisis = analisis_semua_periode(
        df_history,
        list_periode
    )

    if not hasil_analisis:
        st.warning("Belum ada hasil analisis")
        st.stop()

    analisis = hasil_analisis[-1]

    kesimpulan = analisis.get(
        "kesimpulan",
        "-"
    )

    status_periode = analisis.get(
        "status",
        "-"
    )

    tgl_tebar = analisis.get(
        "tgl_tebar"
    )

    tgl_panen = analisis.get(
        "tgl_panen"
    )

    df_history = filter_periode(
        df_history,
        tgl_tebar,
        tgl_panen
    )

    if str(status_periode).lower() in [
        "selesai",
        "panen"
    ]:

        warna = "#16A34A"

    elif str(status_periode).lower() in [
        "aktif",
        "berjalan"
    ]:

        warna = "#F59E0B"

    else:

        warna = "#DC2626"

    st.subheader(
        "Grafik Kualitas Air Selama Periode Budidaya"
    )

    if not df_history.empty:

        df_history["created_at"] = pd.to_datetime(
            df_history["created_at"],
            errors="coerce"
        )

        fig_periode = px.line(

            df_history,

            x="created_at",

            y=[
                "pH",
                "Suhu",
                "TDS",
                "Ketinggian_Air"
            ],

            markers=True
        )

        window = 15

        fig_periode.update_layout(

            height=600,

            hovermode="x unified",

            xaxis=dict(

                range=[
                    df_history["created_at"].iloc[0],
                    df_history["created_at"].iloc[
                        min(window, len(df_history)-1)
                    ]
                ],

                rangeslider=dict(
                    visible=True,
                    thickness=0.08
                ),

                type="date"
            )
        )

        fig_periode.update_xaxes(

            rangeslider_visible=True,

            rangeslider_thickness=0.025,

            range=[
                df_history["created_at"].iloc[0],
                df_history["created_at"].iloc[
                    min(window, len(df_history)-1)
                ]
            ]
        )

        st.plotly_chart(
            fig_periode,
            use_container_width=True
        )

    else:

        st.warning(
            "Tidak ada data history pada periode tersebut"
        )
    st.write("")

    st.markdown(f"""
    <style>

    .custom-card {{

        background:
            linear-gradient(
                145deg,
                #FFFFFF,
                #F8FAFC
            );

        padding: 35px;

        border-radius: 24px;

        border-left: 8px solid {warna};

        box-shadow:
            0 10px 30px rgba(0,0,0,0.10);
    }}

    </style>
    """, unsafe_allow_html=True)

    with st.container():

        st.markdown("""
        <h2 style='
            color:#0F172A;
            font-weight:800;
            margin-bottom:20px;
        '>
        Ringkasan Analisis Budidaya
        </h2>
        """, unsafe_allow_html=True)

        st.markdown(
            f"""
            <div style="
                background:#F8FAFC;
                padding:25px;
                border-radius:18px;
                border:1px solid #E2E8F0;
                color:#334155;
                font-size:17px;
                line-height:1.9;
                text-align:justify;
                white-space:normal;
            ">
                {kesimpulan}
            </div>
            """,
            unsafe_allow_html=True
        )


        st.subheader(
            "Data Kualitas Air Periode Budidaya"
        )

        st.write("")

        col1, col2 = st.columns(2)

        with col1:

            st.markdown(f"""
            <div style='
                background:#EFF6FF;
                padding:20px;
                border-radius:18px;
            '>

            <div style='
                color:#64748B;
                font-size:14px;
            '>
                Tanggal Tebar
            </div>

            <div style='
                color:#0F172A;
                font-size:20px;
                font-weight:700;
                margin-top:8px;
            '>

                {tgl_tebar}

            </div>

            </div>
            """, unsafe_allow_html=True)

        with col2:

            st.markdown(f"""
            <div style='
                background:#EFF6FF;
                padding:20px;
                border-radius:18px;
            '>

            <div style='
                color:#64748B;
                font-size:14px;
            '>
                Tanggal Panen
            </div>

            <div style='
                color:#0F172A;
                font-size:20px;
                font-weight:700;
                margin-top:8px;
            '>

                {tgl_panen}

            </div>

            </div>
            """, unsafe_allow_html=True)

        st.write("")
        st.write("")

        if not df_history.empty:

            tampil_df = df_history.copy()

            tampil_df["created_at"] = pd.to_datetime(
                tampil_df["created_at"],
                errors="coerce"
            )

            tampil_df["Tanggal"] = tampil_df[
                "created_at"
            ].dt.strftime("%d-%m-%Y %H:%M")

            kolom_tampil = [
                "Tanggal",
                "pH",
                "Suhu",
                "TDS",
                "Ketinggian_Air"
            ]

            if "status" in tampil_df.columns:
                kolom_tampil.append("status")

            st.dataframe(

                tampil_df[kolom_tampil],

                use_container_width=True,

                hide_index=True
            )

        else:

            st.warning(
                "Data history kosong"
            )

        st.markdown(
            "</div>",
            unsafe_allow_html=True
        )

st.markdown("---")
st.caption("BUMDes Jaya Janti 2026")