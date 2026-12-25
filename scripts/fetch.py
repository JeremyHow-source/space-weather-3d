"""Fetch NOAA SWPC feeds, parse the 3-day forecast, and append an hourly history row.

Stdlib only. Run from the repo root: python3 scripts/fetch.py
"""
import csv
import json
import re
import statistics
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = "https://services.swpc.noaa.gov/"
DATA = Path("data")
FIELDS = ["time_utc", "kp", "dst", "bt", "bz_gsm", "speed", "density", "g_scale"]


def get(path, as_json=True):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "space-weather-3d"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read().decode()
    return json.loads(body) if as_json else body


def parse_3day(text):
    """Turn the Kp table in 3-day-forecast.txt into {issued, days, slots, kp[slot][day]}."""
    issued = re.search(r":Issued:\s*(.+)", text).group(1).strip()
    lines = text.splitlines()
    i = next(n for n, l in enumerate(lines) if l.startswith("NOAA Kp index breakdown"))
    days = re.findall(r"[A-Z][a-z]{2} \d{1,2}", lines[i + 2])
    slots, kp = [], []
    for line in lines[i + 3:]:
        m = re.match(r"(\d\d-\d\dUT)\s+(.*)", line.strip())
        if not m:
            if slots:
                break
            continue
        slots.append(m.group(1))
        # Values may carry a storm tag like "5.67 (G2)"; keep the numbers only.
        kp.append([float(v) for v in re.findall(r"\d+\.\d+", m.group(2))][: len(days)])
    rationale = re.search(r"Rationale:(.*?)(?:\n\n|\nB\.)", text, re.S)
    return {
        "issued": issued,
        "days": days,
        "slots": slots,
        "kp": kp,
        "rationale": " ".join(rationale.group(1).split()) if rationale else "",
    }


def last_hour_mean(rows, key, now):
    cutoff = now - timedelta(hours=1)
    vals = [
        r[key] for r in rows
        if r.get("active") and r.get(key) is not None
        and datetime.fromisoformat(r["time_tag"]).replace(tzinfo=timezone.utc) >= cutoff
    ]
    return round(statistics.fmean(vals), 2) if vals else ""


def main():
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    (DATA / "latest").mkdir(parents=True, exist_ok=True)

    forecast = parse_3day(get("text/3-day-forecast.txt", as_json=False))
    (DATA / "latest" / "kp_3day.json").write_text(json.dumps(forecast, indent=1))

    kp = [r for r in get("products/noaa-planetary-k-index.json") if r.get("Kp") is not None]
    dst = get("products/kyoto-dst.json")
    mag = get("json/rtsw/rtsw_mag_1m.json")
    wind = get("json/rtsw/rtsw_wind_1m.json")
    scales = get("products/noaa-scales.json")

    row = {
        "time_utc": now.strftime("%Y-%m-%dT%H:%MZ"),
        "kp": kp[-1]["Kp"] if kp else "",
        "dst": dst[-1]["dst"] if dst else "",
        "bt": last_hour_mean(mag, "bt", now),
        "bz_gsm": last_hour_mean(mag, "bz_gsm", now),
        "speed": last_hour_mean(wind, "proton_speed", now),
        "density": last_hour_mean(wind, "proton_density", now),
        "g_scale": scales["0"]["G"]["Scale"],
    }

    hist = DATA / "history" / f"{now:%Y-%m}.csv"
    new = not hist.exists()
    with hist.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)

    index = sorted(p.name for p in (DATA / "history").glob("*.csv"))
    (DATA / "history" / "index.json").write_text(json.dumps(index))
    print(json.dumps(row))


if __name__ == "__main__":
    main()
