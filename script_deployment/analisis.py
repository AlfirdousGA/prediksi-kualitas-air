import requests
import pandas as pd
from datetime import datetime

from config import API_GET, PERIODE_GET, PERIODE_POST

# MODE_DATA = "CSV"
MODE_DATA = "API"

ALLOW_FALLBACK = True


CSV_PATH = "data_sintetic.csv"

def get_data_csv(file_path):
    try:
        df = pd.read_csv(file_path)

        rename_map = {
            "Waktu": "timestamp",
            "waktu": "timestamp",
            "Air": "Ketinggian_Air"
        }

        df = df.rename(columns=rename_map)

        required_cols = [
            'timestamp',
            'pH',
            'Suhu',
            'TDS',
            'Ketinggian_Air'
        ]

        for col in required_cols:
            if col not in df.columns:
                print(f"Kolom {col} tidak ditemukan!")
                return pd.DataFrame()

        df['timestamp'] = pd.to_datetime(
            df['timestamp'],
            errors='coerce'
        )

        df = df.dropna(subset=['timestamp'])

        df = df.dropna(
            subset=[
                'pH',
                'Suhu',
                'TDS',
                'Ketinggian_Air'
            ]
        )

        df = df.sort_values("timestamp")

        return df

    except Exception as e:
        print("Error baca CSV:", e)
        return pd.DataFrame()
    
def get_periode_csv(df):
    return [{
        "id": 1,
        "tgl_tebar": df["timestamp"].min().isoformat(),
        "tgl_panen": df["timestamp"].max().isoformat(),
        "status": "selesai"
    }]

def get_data():

    if MODE_DATA == "CSV":
        return get_data_csv(CSV_PATH)

    try:

        df = get_data_sensor(API_GET)

        if not df.empty:
            return df

        print("Data API kosong")

        if ALLOW_FALLBACK:
            print("Menggunakan data CSV")
            return get_data_csv(CSV_PATH)

        return pd.DataFrame()

    except Exception as e:

        print(f"Gagal akses API: {e}")

        if ALLOW_FALLBACK:
            print("Menggunakan data CSV")
            return get_data_csv(CSV_PATH)

        return pd.DataFrame()

def get_list_periode(df):

    if MODE_DATA == "CSV":
        return get_periode_csv(df)
    try:

        periode = get_periode(PERIODE_GET)

        if len(periode) > 0:
            return periode

        print("Periode API kosong")

        if ALLOW_FALLBACK:
            print("Menggunakan periode CSV")
            return get_periode_csv(df)

        return []

    except Exception as e:

        print(f"Gagal akses periode API: {e}")

        if ALLOW_FALLBACK:
            print("Menggunakan periode CSV")
            return get_periode_csv(df)

        return []


def get_data_testing():

    df = get_data_csv(CSV_PATH)

    list_periode = get_periode_csv(df)

    return df, list_periode

def parse_tanggal(tgl):
    if tgl is None:
        return None

    dt = pd.to_datetime(tgl, errors="coerce")

    if pd.isna(dt):
        return None

    return dt


def get_data_sensor(API_GET):
    try:
        res = requests.get(API_GET)
        json_data = res.json()

        data = json_data.get('sensor') or json_data.get('data') or []

        df = pd.DataFrame(data)

        if df.empty:
            return df

        required_cols = ['created_at', 'pH', 'Suhu', 'TDS', 'Ketinggian_Air']
        for col in required_cols:
            if col not in df.columns:
                print(f"Kolom {col} tidak ditemukan!")
                return pd.DataFrame()

        df['timestamp'] = pd.to_datetime(df['created_at'], errors='coerce')

        df = df.dropna(subset=['timestamp'])
        df = df.dropna(subset=['pH', 'Suhu', 'TDS', 'Ketinggian_Air'])

        df = df.sort_values('timestamp')

        return df

    except Exception as e:
        print("Error ambil data sensor:", e)
        return pd.DataFrame()


def get_periode(PERIODE_GET):
    try:
        res = requests.get(PERIODE_GET)
        json_data = res.json()

        data = json_data.get('data', None)

        if isinstance(data, dict):
            return [data]

        if isinstance(data, list):
            return data

        return []

    except Exception as e:
        print("Error ambil periode:", e)
        return []


def filter_periode(df, tgl_tebar, tgl_panen):

    tgl_tebar = parse_tanggal(tgl_tebar)

    if tgl_tebar is None:
        return pd.DataFrame()

    if tgl_panen is None:
        tgl_akhir = datetime.now()
    else:
        tgl_akhir = parse_tanggal(tgl_panen)
        if tgl_akhir is None:
            tgl_akhir = datetime.now()

    return df[
        (df['timestamp'] >= tgl_tebar) &
        (df['timestamp'] <= tgl_akhir)
    ]


def buat_kesimpulan(df, tgl_tebar, tgl_panen, status):

    if df.empty:
        return "Data kosong pada periode ini."

    data_awal = df['timestamp'].min()
    tgl_tebar_dt = parse_tanggal(tgl_tebar)

    if tgl_tebar_dt is None:
        tgl_tebar_dt = data_awal

    ph_avg = df['pH'].mean()
    suhu_avg = df['Suhu'].mean()
    tds_avg = df['TDS'].mean()
    air_avg = df['Ketinggian_Air'].mean()

    ph_min, ph_max = df['pH'].min(), df['pH'].max()
    suhu_min, suhu_max = df['Suhu'].min(), df['Suhu'].max()
    tds_min, tds_max = df['TDS'].min(), df['TDS'].max()
    air_min, air_max = df['Ketinggian_Air'].min(), df['Ketinggian_Air'].max()

    print("\n=== STATISTIK KUALITAS AIR ===")
    print(f"pH              : min={ph_min:.2f}, max={ph_max:.2f}, mean={ph_avg:.2f}")
    print(f"Suhu            : min={suhu_min:.2f}, max={suhu_max:.2f}, mean={suhu_avg:.2f}")
    print(f"TDS             : min={tds_min:.2f}, max={tds_max:.2f}, mean={tds_avg:.2f}")
    print(f"Ketinggian Air  : min={air_min:.2f}, max={air_max:.2f}, mean={air_avg:.2f}")

    kondisi_ph = "normal" if 6.5 <= ph_avg <= 8.5 else ("asam" if ph_avg < 6.5 else "basa")
    kondisi_suhu = "ideal" if 22 <= suhu_avg <= 28 else ("dingin" if suhu_avg < 22 else "panas")
    kondisi_tds = "jernih" if tds_avg <= 500 else ("mulai keruh" if tds_avg <= 1000 else "keruh")
    kondisi_air = "normal" if 60 <= air_avg <= 90 else ("rendah" if air_avg < 60 else "tinggi")

    kondisi_now = []

    if kondisi_ph != "normal":
        kondisi_now.append(f"pH {kondisi_ph}")
    if kondisi_suhu != "ideal":
        kondisi_now.append(f"suhu {kondisi_suhu}")
    if kondisi_tds != "jernih":
        kondisi_now.append(f"TDS {kondisi_tds}")
    if kondisi_air != "normal":
        kondisi_now.append(f"ketinggian air {kondisi_air}")

    kondisi_riwayat = []

    if ph_min < 6.5:
        kondisi_riwayat.append("pH pernah asam")
    if ph_max > 8.5:
        kondisi_riwayat.append("pH pernah basa")
    if suhu_min < 22:
        kondisi_riwayat.append("suhu pernah dingin")
    if suhu_max > 28:
        kondisi_riwayat.append("suhu pernah panas")
    if tds_max > 1000:
        kondisi_riwayat.append("TDS pernah tinggi")
    if air_min < 60:
        kondisi_riwayat.append("air pernah surut")
    if air_max > 90:
        kondisi_riwayat.append("air pernah tinggi")

    jumlah_memenuhi = sum([
        kondisi_ph == "normal",
        kondisi_suhu == "ideal",
        kondisi_tds == "jernih",
        kondisi_air == "normal"
    ])

    total_param = 4

    if jumlah_memenuhi == 4:
        kondisi_global = "Dalam satu periode budidaya, kualitas air secara umum berada dalam kondisi sangat baik dengan seluruh parameter terpantau stabil"

    elif jumlah_memenuhi == 3:
        kondisi_global = "Dalam satu periode budidaya, kualitas air secara umum berada dalam kondisi baik dengan sebagian besar parameter terpantau stabil, meskipun terdapat satu parameter yang memerlukan perhatian"

    elif jumlah_memenuhi == 2:
        kondisi_global = "Dalam satu periode budidaya, kualitas air berada dalam kondisi cukup baik, namun beberapa parameter masih perlu diperhatikan"

    else:
        kondisi_global = "Dalam satu periode budidaya, kualitas air menunjukkan kondisi yang kurang stabil sehingga memerlukan perhatian lebih lanjut"

    kondisi_global += f" ({jumlah_memenuhi}/{total_param} parameter sesuai standar)."

    tambahan_param = (
        f" pH {ph_avg:.1f} ({kondisi_ph}), "
        f"suhu {suhu_avg:.1f}°C ({kondisi_suhu}), "
        f"TDS {tds_avg:.1f} ppm ({kondisi_tds}), "
        f"air {air_avg:.1f} cm ({kondisi_air})."
    )

    tambahan_now = (
        " Saat ini terpantau " + ", ".join(kondisi_now) + "."
        if kondisi_now else " Seluruh parameter saat ini masih dalam batas aman."
    )

    tambahan_riwayat = (
        " Selama periode budidaya, beberapa kondisi yang sempat terpantau antara lain "
        + ", ".join(kondisi_riwayat) + "."
        if kondisi_riwayat else ""
    )

    tgl_mulai = parse_tanggal(tgl_tebar)

    if tgl_panen:
        tgl_selesai = parse_tanggal(tgl_panen)
    else:
        tgl_selesai = df['timestamp'].max()

    tambahan_waktu = (
        f" Pemantauan kualitas air pada periode ini dilakukan "
        f"mulai {tgl_mulai.date()} hingga {tgl_selesai.date()}."
    )

    if status in ["aktif", "berjalan"]:

        return (
            "Periode budidaya saat ini masih berlangsung sehingga "
            "analisis belum dapat disimpulkan."
        )

    else:

        return (
            kondisi_global
            + " (periode selesai)."
            + tambahan_param
            + tambahan_now
            + tambahan_riwayat
            + tambahan_waktu
        )


def proses_analisis(periode, df):

    if not isinstance(periode, dict):
        return {"error": "Format periode salah"}

    if not periode.get('tgl_tebar'):
        return {
            "id": periode.get('id'),
            "status": "invalid",
            "kesimpulan": "Tanggal tebar belum tersedia."
        }

    df_periode = filter_periode(df, periode['tgl_tebar'], periode.get('tgl_panen'))

    if df_periode.empty:
        return {
            "id": periode.get('id'),
            "status": "belum_ada_data",
            "kesimpulan": "Data sensor belum tersedia pada periode ini."
        }

    kesimpulan = buat_kesimpulan(df_periode, periode['tgl_tebar'], periode.get('tgl_panen'), periode.get("status", "unknown"))

    return {
        "id": periode.get('id'),
        "tgl_tebar": periode.get('tgl_tebar'),
        "tgl_panen": periode.get('tgl_panen'),
        "status": periode.get("status"),
        "kesimpulan": kesimpulan
    }


def analisis_semua_periode(df, list_periode):
    hasil = []

    for p in list_periode:
        if not isinstance(p, dict):
            continue

        hasil.append(
            proses_analisis(p, df)
        )

    return hasil


def kirim_hasil(PERIODE_POST, hasil):

    print("=== MASUK KIRIM_HASIL ===")

    for h in hasil:
        try:
            print("DATA YANG AKAN DIKIRIM:")
            print(h)

            res = requests.post(
                PERIODE_POST,
                json=h,
                timeout=10
            )

            print("POST TO:", PERIODE_POST)
            print("STATUS:", res.status_code)
            print("RESPONSE:", res.text)

        except Exception as e:
            print("ERROR:", e)