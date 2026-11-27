import cv2
import numpy as np
import json
import time
import ssl
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import filedialog
import paho.mqtt.client as mqtt
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

BROKER = "x8719bf7.ala.us-east-1.emqxsl.com"
PUERTO = 8883
TOPICO = "IoT"

USUARIO = "User04"
CONTRASENA = "123456789"

CERTIFICADO = Path(__file__).with_name("emqxsl-ca.crt")

root = tk.Tk()
root.withdraw()
ruta_seleccionada = filedialog.asksaveasfilename(
    title="Elige dónde guardar el historial de Excel",
    initialfile="historial_estacionamiento.xlsx",
    defaultextension=".xlsx",
    filetypes=[("Archivo de Excel", "*.xlsx")]
)
root.destroy()

if ruta_seleccionada:
    RUTA_EXCEL = Path(ruta_seleccionada)
else:
    RUTA_EXCEL = Path(__file__).with_name("historial_estacionamiento.xlsx")

CAMARA = 1
ANCHO_PLAZA = 100
ALTO_PLAZA = 100
UMBRAL_PIXELES = 500

posiciones = [
    (100, 100),
    (250, 100),
    (400, 100),
    (100, 300),
    (250, 300),
    (400, 300)
]

colores = [
    ("Rojo",   [([0, 90, 50], [12, 255, 255]), ([165, 90, 50], [180, 255, 255])]),
    ("Azul",   [([95, 80, 50], [135, 255, 255])]),
    ("Verde",  [([35, 70, 50], [85, 255, 255])]),
    ("Morado", [([130, 60, 50], [164, 255, 255])]),
    ("Negro",  [([0, 0, 0], [180, 255, 65])]),
    ("Cafe",   [([8, 70, 25], [24, 255, 160])])
]

colores_dibujo = [
    (0, 0, 255),       # Rojo
    (255, 0, 0),       # Azul
    (0, 255, 0),       # Verde
    (255, 0, 255),     # Morado
    (60, 60, 60),      # Negro
    (42, 75, 120)      # Cafe
]

def guardar_en_excel(fecha_hora, plazas):
    encabezados = ["Fecha y Hora", "Rojo", "Azul", "Verde", "Morado", "Negro", "Cafe"]
    
    try:
        if not RUTA_EXCEL.exists():
            wb = Workbook()
            ws = wb.active
            ws.title = "Historial"
            ws.append(encabezados)
            
            # Formato de encabezados
            for col_num in range(1, len(encabezados) + 1):
                celda = ws.cell(row=1, column=col_num)
                celda.font = Font(bold=True, color="FFFFFF")
                celda.fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
                celda.alignment = Alignment(horizontal="center")
            
            ws.column_dimensions["A"].width = 22
            for col_letra in ["B", "C", "D", "E", "F", "G"]:
                ws.column_dimensions[col_letra].width = 14
        else:
            wb = load_workbook(RUTA_EXCEL)
            ws = wb.active

        nueva_fila = [
            fecha_hora,
            plazas.get("Rojo", "Libre"),
            plazas.get("Azul", "Libre"),
            plazas.get("Verde", "Libre"),
            plazas.get("Morado", "Libre"),
            plazas.get("Negro", "Libre"),
            plazas.get("Cafe", "Libre")
        ]
        ws.append(nueva_fila)
        wb.save(RUTA_EXCEL)
        
    except PermissionError:
        print(f"[AVISO EXCEL] No se pudo actualizar '{RUTA_EXCEL.name}' porque está abierto en Excel. Ciérralo para guardar nuevos datos.")
    except Exception as e:
        print(f"[ERROR EXCEL] {e}")

def al_conectar(cliente, datos, flags, razon, propiedades=None):
    if razon == 0:
        print("Conectado a EMQX Cloud.")
    else:
        print(f"Error de conexion MQTT: {razon}")

def abrir_camara(indice):
    cap = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(indice)
    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap

cliente = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="emisor_estacionamiento_python"
)

cliente.username_pw_set(USUARIO, CONTRASENA)
cliente.tls_set(
    ca_certs=str(CERTIFICADO),
    cert_reqs=ssl.CERT_REQUIRED
)
cliente.on_connect = al_conectar

try:
    cliente.connect(BROKER, PUERTO, keepalive=60)
    cliente.loop_start()
except Exception as error:
    print("No se pudo conectar a MQTT:", error)
    raise SystemExit

camara = abrir_camara(CAMARA)

if not camara.isOpened():
    print("No se pudo abrir DroidCam en el indice", CAMARA)
    cliente.loop_stop()
    cliente.disconnect()
    raise SystemExit

print(f"Emisor iniciado en camara {CAMARA}.")
print(f"Archivo de Excel guardándose en: {RUTA_EXCEL}")
print("Controles: Presiona 'C' para cambiar de camara (0, 1, 2) | 'ESC' para salir.")

estados_anteriores = None
ultimo_envio = 0
INTERVALO_ENVIO = 5

try:
    while True:
        correcto, imagen = camara.read()

        if not correcto or imagen is None:
            print("No se pudo capturar la imagen.")
            break

        imagen = cv2.resize(imagen, (640, 480))
        hsv_completo = cv2.cvtColor(imagen, cv2.COLOR_BGR2HSV)
        plazas = {}

        for i, (nombre, lista_rangos) in enumerate(colores):
            x, y = posiciones[i]
            x2 = x + ANCHO_PLAZA
            y2 = y + ALTO_PLAZA

            roi_hsv = hsv_completo[y:y2, x:x2]

            mascara_total = np.zeros(roi_hsv.shape[:2], dtype=np.uint8)
            for inferior, superior in lista_rangos:
                minimo = np.array(inferior, dtype=np.uint8)
                maximo = np.array(superior, dtype=np.uint8)
                mascara_total |= cv2.inRange(roi_hsv, minimo, maximo)

            pixeles = cv2.countNonZero(mascara_total)

            if pixeles > UMBRAL_PIXELES:
                estado = "Ocupado"
            else:
                estado = "Libre"

            plazas[nombre] = estado

            color_borde = colores_dibujo[i]
            cv2.rectangle(
                imagen, (x, y), (x2, y2), color_borde, 2
            )

            cv2.putText(
                imagen, f"{nombre}: {estado}",
                (x, max(y - 8, 15)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                color_borde, 2
            )

        cv2.putText(
            imagen, f"Camara Indice: {CAMARA} (Presiona 'C' para cambiar)",
            (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1
        )

        ahora = time.time()

        if (plazas != estados_anteriores or
                ahora - ultimo_envio >= INTERVALO_ENVIO):

            fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            mensaje = {
                "timestamp": fecha_actual,
                "plazas": plazas
            }

            # 1. Publicar en MQTTX
            resultado = cliente.publish(
                TOPICO,
                json.dumps(mensaje, ensure_ascii=False, indent=2),
                qos=1
            )

            guardar_en_excel(fecha_actual, plazas)

            if resultado.rc == mqtt.MQTT_ERR_SUCCESS:
                print("Estado enviado y registrado en Excel:", json.dumps(
                    mensaje, ensure_ascii=False, indent=2
                ))
                estados_anteriores = plazas.copy()
                ultimo_envio = ahora

        cv2.imshow("Estacionamiento - DroidCam", imagen)

        tecla = cv2.waitKey(1) & 0xFF
        if tecla == 27:  # ESC para salir
            break
        elif tecla == ord('c') or tecla == ord('C'):
            camara.release()
            CAMARA = (CAMARA + 1) % 3
            print(f"Cambiando a camara indice {CAMARA}...")
            camara = abrir_camara(CAMARA)

finally:
    camara.release()
    cv2.destroyAllWindows()
    cliente.loop_stop()
    cliente.disconnect()
    print("Emisor detenido.")