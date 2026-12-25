# Geomagnetic Storm Watch · 3D

A static dashboard of NOAA SWPC geomagnetic storm data, with 3D charts.

- **`index.html`**: fetches live JSON from `services.swpc.noaa.gov` in the browser (CORS is open) and draws the charts with Plotly.
- **`scripts/fetch.py`**: parses the official 3-day forecast text into JSON and adds one hourly row to `data/history/YYYY-MM.csv`. Uses only the standard library.
- **`.github/workflows/fetch.yml`**: runs the script every hour and commits the data, building up history beyond SWPC's 7-day window.

## Charts
1. Kp: past 7 days plus the 3-day forecast as 3D bars (day × UTC slot × Kp), with the NOAA forecaster's rationale.
2. Aurora oval from the OVATION model, on a rotatable globe.
3. Solar wind magnetic field: a 3D path of time × By × Bz, coloured by wind speed.
4. WSA-Enlil forecast vs measured solar wind speed.
5. Archive: 3D scatter of speed × density × Bz, coloured by Kp.

## Run locally
```
python3 scripts/fetch.py
python3 -m http.server 8000   # open http://localhost:8000
```
