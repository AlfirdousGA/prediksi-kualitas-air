import numpy as np
import pandas as pd
import joblib
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

model_reg = joblib.load(
    os.path.join(BASE_DIR, "model/model_regression_terbaik.pkl")
)

model_cls = joblib.load(
    os.path.join(BASE_DIR, "model/model_classifier_terbaik.pkl")
)

print("MODEL REG:", model_reg)
print("LOADED FROM:",
      os.path.join(BASE_DIR,
      "model/model_regression_terbaik.pkl"))

features = ['pH','Suhu','TDS','Ketinggian_Air']

last_prediction_timestamp = None

def clamp(value, min_val, max_val):
    return max(min_val, min(max_val, value))


def klasifikasi_pH(pH):

    if pH < 6.5:
        return 1, "Kondisi Air Cenderung Asam"

    elif pH > 8.5:
        return 1, "Kondisi Air Cenderung Basa"

    return 0, None


def klasifikasi_suhu(Suhu):

    if Suhu < 25:
        return 1, "Suhu Air Cenderung Dingin"

    elif Suhu > 30:
        return 1, "Suhu Air Cenderung Panas"

    return 0, None


def klasifikasi_tds(TDS):

    if TDS > 1000:
        return 1, "Kondisi Air Terlihat Cukup Keruh"

    return 0, None


def klasifikasi_air(Ketinggian_Air):

    if Ketinggian_Air < 60:
        return 1, "Ketinggian Air Cenderung Surut"

    elif Ketinggian_Air > 90:
        return 1, "Ketinggian Air Cenderung Naik"

    return 0, None


def predict_sensor(df_last10):

    global last_prediction_timestamp

    if len(df_last10) < 10:
        raise ValueError("Butuh minimal 10 data histori")
    
    current_timestamp = df_last10.iloc[-1]["timestamp"]

    if (
        last_prediction_timestamp is not None
        and current_timestamp == last_prediction_timestamp
    ):
        print("Tidak ada data baru")
        return None

    X_input = df_last10[features].values.flatten().reshape(1, -1)

    print("\n=== DEBUG INPUT ===")
    print(df_last10[features])

    print("\nX_input shape:", X_input.shape)
    print("X_input:", X_input)

    pred = model_reg.predict(X_input)

    print("\nHASIL PREDIKSI RAW:")
    print(pred)

    pH_next, Suhu_next, TDS_next, Ketinggian_Air_next = pred[0]

    low = df_last10["Ketinggian_Air"].min()
    high = df_last10["Ketinggian_Air"].max()

    print("MIN AIR :", low)
    print("MAX AIR :", high)
    print("RAW AIR :", Ketinggian_Air_next)

    Ketinggian_Air_next = np.clip(
        Ketinggian_Air_next,
        low - 10,
        high + 10
    )

    print("AFTER CLIP :", Ketinggian_Air_next)

    print("\n===== DEBUG PREDIKSI =====")
    print("10 DATA TERAKHIR:")
    print(df_last10[features])

    print("\nHASIL MODEL:")
    print("pH             :", pH_next)
    print("Suhu           :", Suhu_next)
    print("TDS            :", TDS_next)
    print("Ketinggian_Air :", Ketinggian_Air_next)
    print("=========================\n")

    pH_next = clamp(pH_next, 0, 14)
    Suhu_next = clamp(Suhu_next, 0, 100)
    TDS_next = clamp(TDS_next, 0, 2000)
    Ketinggian_Air_next = clamp(Ketinggian_Air_next, 0, 150)


    ket_pH = klasifikasi_pH(pH_next)

    ket_Suhu = klasifikasi_suhu(Suhu_next)

    ket_TDS = klasifikasi_tds(TDS_next)

    ket_Air = klasifikasi_air(Ketinggian_Air_next)


    X_cls = np.array([[
        pH_next,
        Suhu_next,
        TDS_next,
        Ketinggian_Air_next,
    ]])


    status_code = model_cls.predict(X_cls)[0]

    status_map = {
        0: "Aman",
        1: "Perlu Perhatian",
        2: "Waspada",
        3: "Bahaya"
    }

    status = status_map[status_code]

    notes = []

    for ket in [ket_pH, ket_Suhu, ket_TDS, ket_Air]:

        if ket[1] is not None:
            notes.append(ket[1])

    if notes:

        if status_code == 1:
            prefix = "Dengan Catatan"

        elif status_code == 2:
            prefix = "Perlu perhatian"

        elif status_code == 3:
            prefix = "Perlu Perhatian"

        keterangan = f"{prefix}: " + ", ".join(notes)

    else:
        keterangan = "Kondisi Air Optimal"

    last_prediction_timestamp = current_timestamp

    return {

        "datetime": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),

        "histori_terakhir":
            df_last10.tail(1).to_dict(
                orient="records"
            )[0],

        "prediksi_next": {

            "pH": float(round(pH_next, 1)),
            "Suhu": float(round(Suhu_next, 1)),
            "TDS": float(round(TDS_next, 1)),
            "Ketinggian_Air": float(round(Ketinggian_Air_next, 1)),

            "status": status,
            "keterangan": keterangan
        }
    }

def get_data_prediksi_csv():

    df = pd.read_csv(
        "data_uji_lapangan.csv",
        sep=";"
    )

    df = df.rename(columns={
        "waktu": "timestamp",
        "Waktu": "timestamp",
        "Air": "Ketinggian_Air"
    })

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    return df.sort_values("timestamp")
