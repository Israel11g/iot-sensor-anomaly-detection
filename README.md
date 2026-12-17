# 🌱 IoT Sensor Anomaly Detection

Simulación de sensores IoT de un invernadero (temperatura, humedad ambiental y humedad del suelo) con **detección de anomalías en tiempo real** mediante z-score móvil sobre las variaciones entre lecturas. No requiere hardware ni servicios en la nube: es una simulación en Python puro + matplotlib.

## ⚙️ Cómo funciona

1. Cada sensor genera una señal con ciclo diario (senoidal) más ruido aleatorio.
2. Se **inyectan 6 fallos a propósito** (picos y caídas bruscas) para poder medir si el detector los encuentra.
3. Por cada lectura se calcula la diferencia con la última lectura aceptada y su z-score contra una ventana móvil de 30 diferencias. Si `|z| > 3.5`, se marca como anomalía y **no** contamina la ventana.
4. Las lecturas se guardan en `readings.jsonl` (formato listo para enviar a una cola/broker tipo MQTT) y se genera un gráfico.

## 🚀 Uso

```bash
pip install matplotlib
python3 simulate.py
python3 simulate.py --steps 600 --seed 7
```

## 📊 Resultado de referencia (semilla 42, 400 pasos × 3 sensores = 1200 lecturas)

- Fallos inyectados: 6 → **detectados: 6**, no detectados: 0
- Falsos positivos: **2** (0,17 % de las lecturas)

> Nota: la primera versión usaba el z-score sobre el valor crudo y producía 6 falsos positivos porque la curva diaria tiene tramos empinados; trabajar con diferencias elimina la tendencia. Los datos son **simulados**.

## 📁 Estructura

```
iot-sensor-anomaly-detection/
├── simulate.py
├── readings.jsonl   (generado)
├── anomalies.png    (generado)
└── README.md
```

## 🗺️ Próximos pasos

- Publicar las lecturas por MQTT (paho-mqtt) a un broker real
- Probar el detector con datos reales de un ESP32/Arduino
- Dashboard en vivo con Streamlit
