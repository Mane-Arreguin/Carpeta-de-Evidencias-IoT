import csv
import json
import os
import ssl

from datetime import datetime
from getpass import getpass

import paho.mqtt.client as mqtt


# ========================================
# CONFIGURACION EMQX CLOUD
# ========================================

BROKER = "b161ca66.ala.us-east-1.emqxsl.com"

PUERTO = 8883

USUARIO = "receptor_upg"

TOPICO = "upg/calidad_aire/datos"


# ========================================
# ARCHIVO CSV
# ========================================

ARCHIVO = "datos_calidad_aire.csv"

COLUMNAS = [
    "fecha",
    "hora",
    "ubicacion",
    "temperatura",
    "humedad",
    "mq135_adc",
    "estado"
]


# ========================================
# GUARDAR MEDICIONES
# ========================================

def guardar_datos(client, userdata, mensaje):

    try:

        datos = json.loads(
            mensaje.payload.decode("utf-8")
        )

        ahora = datetime.now()

        fila = {
            "fecha": ahora.strftime("%Y-%m-%d"),
            "hora": ahora.strftime("%H:%M:%S"),
            "ubicacion": datos.get("ubicacion"),
            "temperatura": datos.get("temperatura"),
            "humedad": datos.get("humedad"),
            "mq135_adc": datos.get("mq135_adc"),
            "estado": datos.get("estado")
        }

        nuevo = (
            not os.path.exists(ARCHIVO)
            or os.path.getsize(ARCHIVO) == 0
        )

        with open(
            ARCHIVO,
            "a",
            newline="",
            encoding="utf-8-sig"
        ) as archivo:

            escritor = csv.DictWriter(
                archivo,
                fieldnames=COLUMNAS
            )

            if nuevo:
                escritor.writeheader()

            escritor.writerow(fila)

        print("--------------------------")
        print("MEDICION RECIBIDA")

        print("Ubicacion:", fila["ubicacion"])
        print("Temperatura:", fila["temperatura"], "C")
        print("Humedad:", fila["humedad"], "%")
        print("MQ-135:", fila["mq135_adc"])
        print("Estado:", fila["estado"])

        print("Datos guardados en CSV")

    except (ValueError, TypeError) as error:

        print("Error al procesar datos:", error)


# ========================================
# CONEXION MQTT
# ========================================

def al_conectar(
    client,
    userdata,
    flags,
    reason_code,
    properties
):

    if reason_code == 0:

        print("CONECTADO A EMQX CLOUD")

        client.subscribe(TOPICO)

        print("Esperando datos del ESP32...")

    else:

        print("Error de conexion:", reason_code)


# ========================================
# INICIAR PROGRAMA
# ========================================

print("MONITOR DE CALIDAD DEL AIRE UPG")

clave = getpass("Contrasena MQTT: ")

cliente = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="receptor_python_upg"
)

cliente.username_pw_set(USUARIO, clave)

# CONEXION SEGURA TLS
contexto = ssl.create_default_context()

cliente.tls_set_context(contexto)

cliente.on_connect = al_conectar
cliente.on_message = guardar_datos

try:

    print("Conectando a EMQX Cloud...")

    cliente.connect(BROKER, PUERTO, 60)

    cliente.loop_forever()

except KeyboardInterrupt:

    print("\nPrograma detenido.")

except OSError as error:

    print("Error de conexion:", error)

finally:

    cliente.disconnect()