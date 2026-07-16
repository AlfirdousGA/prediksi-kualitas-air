from fastapi import FastAPI
from pydantic import BaseModel, Field
import requests
import time
import os
import threading
import pandas as pd
import subprocess
import webbrowser
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
from typing import List, Optional

from analisis import get_data_sensor, get_periode, analisis_semua_periode, kirim_hasil, proses_analisis, get_data_testing, get_data, get_list_periode
from predict import predict_sensor, get_data_prediksi_csv
from config import API_GET, API_POST, PERIODE_GET, PERIODE_POST

import threading

BUFFER = []
buffer_lock = threading.Lock()
MAX_WINDOW = 10

def valid_sensor(data):

    try:
        return (
            0 <= float(data["pH"]) <= 14 and
            0 <= float(data["Suhu"]) <= 40 and
            0 <= float(data["TDS"]) <= 2000 and
            0 <= float(data["Ketinggian_Air"]) <= 200
        )

    except:
        return False


def update_buffer(data):
    if not valid_sensor(data):
        print(f"[WARNING] Data sensor tidak valid: {data}")
        return False

    with buffer_lock:
        BUFFER.append(data)

        if len(BUFFER) > MAX_WINDOW:
            BUFFER.pop(0)

        return len(BUFFER) == MAX_WINDOW


def safe_get_data(json_data):
    if isinstance(json_data, dict):
        return json_data.get("data", json_data)

    elif isinstance(json_data, list):
        return json_data[0] if json_data else {}

    return {}


JADWAL = ["08:00:00", "13:00:00", "16:00:00"]

def get_next_jadwal(ts):

    jam = ts.hour

    if jam == 8:
        return ts.replace(
            hour=13,
            minute=0,
            second=0
        )

    elif jam == 13:
        return ts.replace(
            hour=16,
            minute=0,
            second=0
        )

    elif jam == 16:
        return (
            ts + pd.Timedelta(days=1)
        ).replace(
            hour=8,
            minute=0,
            second=0
        )

    return ts

def get_next_run():
    now = datetime.now()
    today = now.date()

    jadwal_datetime = []
    for j in JADWAL:
        jam = datetime.strptime(j, "%H:%M:%S").time()
        dt = datetime.combine(today, jam)
        jadwal_datetime.append(dt)

    future = [dt for dt in jadwal_datetime if dt > now]

    if future:
        return min(future)
    else:
        besok = today + timedelta(days=1)
        jam = datetime.strptime(JADWAL[0], "%H:%M:%S").time()
        return datetime.combine(besok, jam)


def loop_prediksi():
    while True:
        next_run = get_next_run()
        delay = max(0, (next_run - datetime.now()).total_seconds())

        print(f"[INFO] Menunggu sampai {next_run}")
        time.sleep(delay)

        try:
            res = requests.get(API_GET, timeout=10)
            json_data = res.json()
            data = safe_get_data(json_data)

            if not data:
                print("[WARNING] Data kosong")
                continue

            if isinstance(data, list):
                for item in data:
                    sensor_data = {
                        "timestamp": item.get("created_at"),
                        "pH": item.get("pH", 0),
                        "Suhu": item.get("Suhu", 0),
                        "TDS": item.get("TDS", 0),
                        "Ketinggian_Air": item.get("Ketinggian_Air", 0)
                    }
                    update_buffer(sensor_data)
            else:
                sensor_data = {
                    "timestamp": data.get("created_at"),
                    "pH": data.get("pH", 0),
                    "Suhu": data.get("Suhu", 0),
                    "TDS": data.get("TDS", 0),
                    "Ketinggian_Air": data.get("Ketinggian_Air", 0)
                }
                update_buffer(sensor_data)

            with buffer_lock:
                if len(BUFFER) < MAX_WINDOW:
                    print(f"[INFO] Buffer {len(BUFFER)}/10")
                    continue

                df_last10 = pd.DataFrame(BUFFER.copy())

            pred = predict_sensor(df_last10)

            if pred is None:
                print("[INFO] Tidak ada data baru, prediksi dilewati.")
                continue

            pred["datetime"] = next_run.strftime("%Y-%m-%d %H:%M:%S")

            payload = {
                **pred["prediksi_next"],
                "datetime": pred["datetime"]
            }

            response = requests.post(API_POST, json=payload, timeout=10)

            print("[STATUS CODE]", response.status_code)
            print("[RESPONSE]", response.text)

        except Exception as e:
            print("[ERROR]", e)


def loop_monitor_periode():
    last_state = {}

    while True:
        try:
            list_periode = get_periode(PERIODE_GET)
            df_sensor = get_data_sensor(API_GET)

            for p in list_periode:
                pid = p.get("id")
                tgl_panen = p.get("tgl_panen")

                prev = last_state.get(pid)

                if prev is None and tgl_panen is not None:

                    print(f"[TRIGGER] Periode {pid} selesai panen")

                    hasil = proses_analisis(p, df_sensor)

                    res = requests.post(PERIODE_POST, json=hasil)

                    print("[KIRIM HASIL]", res.status_code)

                last_state[pid] = tgl_panen

        except Exception as e:
            print("[MONITOR ERROR]", e)

        time.sleep(10)


def run_streamlit():

    time.sleep(3)

    subprocess.run([
        "streamlit",
        "run",
        "app.py",
        "--server.port",
        "8501"
    ])


@asynccontextmanager
async def lifespan(app: FastAPI):

    print("[INFO] API starting...")

    if not hasattr(app.state, "started"):

        app.state.started = True

        threading.Thread(
            target=loop_prediksi,
            daemon=True
        ).start()

        threading.Thread(
            target=loop_monitor_periode,
            daemon=True
        ).start()

        threading.Thread(
            target=run_streamlit,
            daemon=True
        ).start()

        time.sleep(5)
        webbrowser.open("http://localhost:8501")

    yield

app = FastAPI(lifespan=lifespan)


@app.get("/")
def home():
    try:
        res = requests.get(API_GET, timeout=10)
        json_data = res.json()

        data = safe_get_data(json_data)

        if not data:
            return {"error": "Data kosong"}

        if isinstance(data, list):
            for item in data:
                update_buffer({
                    "timestamp": item.get("created_at"),
                    "pH": item.get("pH", 0),
                    "Suhu": item.get("Suhu", 0),
                    "TDS": item.get("TDS", 0),
                    "Ketinggian_Air": item.get("Ketinggian_Air", 0)
                })
        else:
            update_buffer({
                "timestamp": data.get("created_at"),
                "pH": data.get("pH", 0),
                "Suhu": data.get("Suhu", 0),
                "TDS": data.get("TDS", 0),
                "Ketinggian_Air": data.get("Ketinggian_Air", 0)
            })

        if len(BUFFER) < MAX_WINDOW:
            return {"buffer": f"{len(BUFFER)}/10"}

        df_last10 = pd.DataFrame(BUFFER)

        pred = predict_sensor(df_last10)

        if pred is None:
            return {
                "status": "NO_NEW_DATA",
                "message": "Tidak ada data sensor baru."
            }

        list_periode = get_periode(PERIODE_GET)

        df_sensor = get_data_sensor(API_GET)

        analisis = analisis_semua_periode(df_sensor, list_periode)

        return {
            "status": "OK",

            "hasil_prediksi": pred,

            "hasil_analisis": analisis
        }

    except Exception as e:
        return {"error": str(e)}


class SensorInput(BaseModel):
    pH: float
    Suhu: float
    TDS: float
    Ketinggian_Air: float

@app.post("/predict")
def predict_manual(data: SensorInput):
    try:
        sensor_data = data.dict()
        sensor_data["timestamp"] = datetime.now()

        if not update_buffer(sensor_data):
            return {"buffer": f"{len(BUFFER)}/10"}

        df_last10 = pd.DataFrame(BUFFER.copy())

        pred = predict_sensor(df_last10)

        if pred is None:
            return {
                "status": False,
                "message": "Tidak ada data baru."
            }

        return pred

    except Exception as e:
        return {"error": str(e)}


class SensorData(BaseModel):
    pH: float
    Suhu: float
    TDS: float
    Ketinggian_Air: float
    created_at: str

class PeriodeData(BaseModel):
    id: int
    tgl_tebar: str
    tgl_panen: Optional[str] = None
    status: str

class AnalisisInput(BaseModel):
    sensor: List[SensorData]
    periode: List[PeriodeData]

class SensorInput(BaseModel):
    pH: float
    Suhu: float
    TDS: float
    Ketinggian_Air: float


class SensorBatch(BaseModel):
    data: List[SensorInput]


@app.post("/predict-batch")
def predict_batch(payload: SensorBatch):

    # masukin semua ke buffer
    for item in payload.data:
        sensor_data = item.dict()
        sensor_data["timestamp"] = datetime.now()

        update_buffer(sensor_data)

    if len(BUFFER) < 10:
        return {"buffer": f"{len(BUFFER)}/10"}

    df_last10 = pd.DataFrame(BUFFER.copy())
    pred = predict_sensor(df_last10)

    if pred is None:
        return {
            "status": False,
            "message": "Tidak ada data baru."
        }

    return pred

@app.post("/analisis-manual")
def analisis_manual(data: AnalisisInput):
    try:
        df = pd.DataFrame([s.dict() for s in data.sensor])
        df['timestamp'] = pd.to_datetime(df['created_at'])

        list_periode = [p.dict() for p in data.periode]

        hasil = analisis_semua_periode(df, list_periode)

        return {
            "total_periode": len(hasil),
            "data": hasil
        }

    except Exception as e:
        return {"error": str(e)}


@app.get("/analisis-semua")
def get_analisis():

    df = get_data_sensor(API_GET)
    list_periode = get_periode(PERIODE_GET)

    print("DEBUG PERIODE:", list_periode)

    if df.empty:
        return {"error": "Data sensor kosong"}

    if not list_periode:
        return {"error": "Data periode kosong"}

    hasil = analisis_semua_periode(df, list_periode)

    print("HASIL SEBELUM KIRIM:", hasil)

    kirim_hasil(PERIODE_POST, hasil)

    return {
        "total_periode": len(hasil),
        "data": hasil
    }


@app.get("/uji-prediksi-csv")
def uji_prediksi_csv():

    df = get_data_prediksi_csv()

    hasil = []

    for i in range(10, len(df)):

        df_last10 = df.iloc[i-10:i]

        pred = predict_sensor(df_last10)

        if pred is None:
            continue

        last_timestamp = df_last10.iloc[-1]["timestamp"]

        waktu_prediksi = get_next_jadwal(
            last_timestamp
        )

        payload = {
            **pred["prediksi_next"],
            "datetime": waktu_prediksi.strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        }

        hasil.append({
            "histori_terakhir": str(last_timestamp),
            "prediksi_untuk": payload["datetime"],
            "hasil_prediksi": payload
        })

    return {
        "total_prediksi": len(hasil),
        "data": hasil
    }

@app.get("/simulasi-csv")
def simulasi_csv():

    df = get_data_prediksi_csv()

    print("\n==============================")
    print("TOTAL DATA CSV :", len(df))
    print("==============================")

    df_last10 = df.tail(10)

    print("\n===== 10 DATA TERAKHIR =====")
    print(
        df_last10[
            [
                "timestamp",
                "pH",
                "Suhu",
                "TDS",
                "Ketinggian_Air"
            ]
        ]
    )

    pred = predict_sensor(df_last10)

    if pred is None:
        return {
            "status": False,
            "message": "Tidak ada data baru."
        }

    print("\n===== HASIL PREDIKSI MODEL =====")
    print(pred)

    last_timestamp = df_last10.iloc[-1]["timestamp"]

    from datetime import datetime

    JADWAL = ["08:00:00", "13:00:00", "16:00:00"]

    now = datetime.now()

    for j in JADWAL:
        jam_valid = datetime.strptime(j, "%H:%M:%S").time()
        candidate = datetime.combine(now.date(), jam_valid)

        if candidate > now:
            waktu_prediksi = candidate
            break
    else:
    
        waktu_prediksi = datetime.combine(
            now.date() + timedelta(days=1),
            datetime.strptime("08:00:00", "%H:%M:%S").time()
        )

    payload = {
        **pred["prediksi_next"],
        "datetime": waktu_prediksi.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }

    print("\n===== PAYLOAD YANG DIKIRIM =====")
    print(payload)

    print("\nKIRIM KE :", API_POST)

    res = requests.post(
        API_POST,
        json=payload,
        timeout=10
    )

    print("\n===== RESPONSE API =====")
    print("STATUS :", res.status_code)

    try:
        print(res.json())
    except:
        print(res.text)

    return {
        "status_code": res.status_code,
        "payload": payload,
        "response": res.json()
    }

@app.get("/uji-csv")
def uji_csv():

    print("===== UJI CSV =====")

    df = get_data()

    print("DF EMPTY:", df.empty)
    print("JUMLAH DATA:", len(df))

    list_periode = get_list_periode(df)

    print("LIST PERIODE:")
    print(list_periode)

    hasil = analisis_semua_periode(df, list_periode)

    print("HASIL ANALISIS:")
    print(hasil)

    return {
        "data": hasil
    }