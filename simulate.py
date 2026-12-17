#!/usr/bin/env python3
"""
simulate.py — Simula sensores IoT de un invernadero (temperatura, humedad
y humedad del suelo), detecta anomalías en tiempo real con z-score móvil
y publica las lecturas en un archivo JSON Lines (readings.jsonl) y un
reporte/gráfico final. No requiere hardware ni nube: es una simulación.

Uso:
    python3 simulate.py
    python3 simulate.py --steps 600 --seed 7
"""
import argparse
import json
import math
import random
from collections import deque

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SENSORS = {
    # nombre: (media, amplitud diaria, ruido, unidad)
    "temperature": (24.0, 4.0, 0.4, "°C"),
    "humidity": (65.0, 8.0, 1.0, "%"),
    "soil_moisture": (40.0, 2.0, 0.8, "%"),
}
WINDOW = 30      # diferencias usadas para la media/desviación móvil
Z_LIMIT = 3.5    # umbral de z-score para marcar anomalía


def reading(name, t, rng, injected):
    mean, amp, noise, _ = SENSORS[name]
    value = mean + amp * math.sin(2 * math.pi * t / 288) + rng.gauss(0, noise)
    if t in injected.get(name, {}):
        value += injected[name][t]
    return value


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    # Fallos inyectados a propósito (para poder verificar la detección)
    injected = {
        "temperature": {150: 12.0, 151: 11.0, 300: -9.0},
        "humidity": {220: 25.0},
        "soil_moisture": {100: -15.0, 101: -14.0},
    }
    injected_points = {(s, t) for s, d in injected.items() for t in d}

    windows = {s: deque(maxlen=WINDOW) for s in SENSORS}  # diferencias entre lecturas aceptadas
    last_ok = {s: None for s in SENSORS}
    series = {s: [] for s in SENSORS}
    detected = []

    with open("readings.jsonl", "w") as out:
        for t in range(args.steps):
            for name, (_, _, _, unit) in SENSORS.items():
                v = reading(name, t, rng, injected)
                w = windows[name]
                anomaly = False
                # Se analiza la diferencia con la última lectura aceptada: así se elimina
                # la tendencia diaria (senoidal) y solo los saltos bruscos resaltan.
                if last_ok[name] is not None:
                    d = v - last_ok[name]
                    if len(w) >= 10:
                        mu = sum(w) / len(w)
                        sd = (sum((x - mu) ** 2 for x in w) / len(w)) ** 0.5 or 1e-9
                        anomaly = abs(d - mu) / sd > Z_LIMIT
                    if not anomaly:
                        w.append(d)
                if not anomaly:
                    last_ok[name] = v
                series[name].append(v)
                if anomaly:
                    detected.append((name, t))
                out.write(json.dumps({"t": t, "sensor": name, "value": round(v, 2),
                                      "unit": unit, "anomaly": anomaly}) + "\n")

    det = set(detected)
    tp = len(det & injected_points)
    fp = len(det - injected_points)
    fn = len(injected_points - det)
    print(f"Lecturas generadas: {args.steps * len(SENSORS)} → readings.jsonl")
    print(f"Fallos inyectados: {len(injected_points)} | detectados correctamente: {tp} | "
          f"falsos positivos: {fp} | no detectados: {fn}")
    for s, t in sorted(det):
        print(f"  [ANOMALÍA] {s} en t={t}")

    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    for ax, (name, vals) in zip(axes, series.items()):
        ax.plot(vals, lw=1, color="#2563eb")
        pts = [t for s, t in det if s == name]
        ax.scatter(pts, [vals[t] for t in pts], color="#dc2626", zorder=3, label="anomalía")
        ax.set_ylabel(f"{name} ({SENSORS[name][3]})")
        if pts:
            ax.legend(loc="upper right")
    axes[-1].set_xlabel("paso de tiempo")
    fig.suptitle("Sensores IoT simulados y anomalías detectadas")
    fig.tight_layout()
    fig.savefig("anomalies.png", dpi=120)
    print("Gráfico guardado en anomalies.png")


if __name__ == "__main__":
    main()
