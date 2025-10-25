import pandas as pd
import os
import requests
import json
import streamlit as st

DATA_DIR = "data"
GEOJSON_LOCAL = os.path.join(DATA_DIR, "departements.geojson")
GEOJSON_URL = "https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements.geojson"

def load_data(path="data/raw.csv"):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Expected {path} not found. Place your raw.csv into /data.")
    try:
        df = pd.read_csv(path, sep=';', low_memory=False)
    except Exception:
        df = pd.read_csv(path, low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    return df

@st.cache_data(show_spinner=False)
def fetch_geojson_if_missing(local_path=GEOJSON_LOCAL, url=GEOJSON_URL):
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    if os.path.exists(local_path):
        with open(local_path, "r", encoding="utf-8") as f:
            return f.read()
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    with open(local_path, "w", encoding="utf-8") as f:
        f.write(r.text)
    return r.text

def load_geojson_dict(geojson_text):
    return json.loads(geojson_text)
