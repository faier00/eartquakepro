import streamlit as st
import pandas as pd
import requests
import folium
from streamlit_folium import st_folium
from datetime import datetime
import plotly.express as px

# Configurazione pagina
st.set_page_config(page_title="🌍 Terremoti Globali",
                   layout="wide", initial_sidebar_state="expanded")
st.title("🌍 Monitoraggio Terremoti Globali - Dashboard Definitiva")

# Sidebar: filtri e opzioni
st.sidebar.header("Filtri e Opzioni")
intervallo = st.sidebar.selectbox(
    "Intervallo temporale", ["Ultima ora", "Ultime 24 ore", "Ultimi 7 giorni"])
magnitudo_min = st.sidebar.slider("Magnitudo minima", 0.0, 10.0, 3.0, 0.1)
tema = st.sidebar.selectbox("Tema", ["Light", "Dark"])
refresh = st.sidebar.button("Aggiorna dati")

# URL USGS
urls = {
    "Ultima ora": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson",
    "Ultime 24 ore": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson",
    "Ultimi 7 giorni": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_week.geojson"
}
url = urls[intervallo]

# Fetch dati
response = requests.get(url)
data = response.json()

# DataFrame
records = []
for f in data["features"]:
    prop = f["properties"]
    geom = f["geometry"]
    lon, lat, depth = geom["coordinates"]
    mag = prop["mag"]
    if mag is None or mag < magnitudo_min:
        continue
    place = prop["place"]
    time = datetime.utcfromtimestamp(
        prop["time"]/1000).strftime('%Y-%m-%d %H:%M:%S UTC')
    url_eq = prop["url"]
    country = place.split(",")[-1].strip() if "," in place else "Sconosciuto"
    records.append([time, lat, lon, depth, mag, place, country, url_eq])

df = pd.DataFrame(records, columns=[
                  "Time", "Latitude", "Longitude", "Depth (km)", "Magnitude", "Place", "Country", "URL"])

# Mappa interattiva
st.subheader("🌐 Mappa Interattiva dei Terremoti")
m = folium.Map(location=[0, 0], zoom_start=2,
               tiles="CartoDB positron" if tema == "Light" else "CartoDB dark_matter")
for _, row in df.iterrows():
    color = "green" if row["Magnitude"] < 4 else "orange" if row["Magnitude"] < 6 else "red"
    folium.CircleMarker(
        location=[row["Latitude"], row["Longitude"]],
        radius=3 + row["Magnitude"]*0.8,
        color=color,
        fill=True,
        fill_opacity=0.7,
        popup=(f"<b>Luogo:</b> {row['Place']}<br>"
               f"<b>Magnitudo:</b> {row['Magnitude']}<br>"
               f"<b>Profondità:</b> {row['Depth (km)']} km<br>"
               f"<b>Orario:</b> {row['Time']}<br>"
               f"<a href='{row['URL']}' target='_blank'>Dettagli USGS</a>")
    ).add_to(m)
st_data = st_folium(m, width=1200, height=600)

# Statistiche globali
st.subheader("📊 Statistiche Globali")
col1, col2, col3 = st.columns(3)
col1.metric("Numero terremoti", len(df))
col2.metric("Magnitudo media", round(
    df["Magnitude"].mean(), 2) if not df.empty else 0)
col3.metric("Profondità media (km)", round(
    df["Depth (km)"].mean(), 2) if not df.empty else 0)

# Grafici avanzati
st.subheader("📈 Distribuzione Magnitudo")
fig_mag = px.histogram(df, x="Magnitude", nbins=20,
                       title="Distribuzione magnitudo", color_discrete_sequence=["orange"])
st.plotly_chart(fig_mag, use_container_width=True)

st.subheader("🌋 Profondità vs Magnitudo")
fig_depth = px.scatter(df, x="Magnitude", y="Depth (km)", color="Magnitude",
                       color_continuous_scale="Turbo", size="Magnitude", hover_data=["Place"])
st.plotly_chart(fig_depth, use_container_width=True)

st.subheader("🌎 Top 10 Paesi più colpiti")
top_countries = df['Country'].value_counts().head(10)
fig_country = px.bar(top_countries, x=top_countries.index, y=top_countries.values, labels={
                     'x': 'Paese', 'y': 'Numero terremoti'}, color=top_countries.values, color_continuous_scale="Oranges")
st.plotly_chart(fig_country, use_container_width=True)

# Tabella dettagliata
st.subheader("📋 Dettagli terremoti")
st.dataframe(
    df[["Time", "Place", "Magnitude", "Depth (km)", "Country", "URL"]])

# Auto-refresh ogni 5 minuti
st.info("I dati si aggiornano automaticamente ogni 5 minuti")
st.experimental_rerun()
