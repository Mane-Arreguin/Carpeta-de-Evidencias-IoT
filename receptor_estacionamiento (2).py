import json
import ssl
from pathlib import Path

import paho.mqtt.client as mqtt
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

BROKER = "x8719bf7.ala.us-east-1.emqxsl.com"
PUERTO = 8883
TOPICO = "IoT"

USUARIO = "User02"
CONTRASENA = "123456789"

CERTIFICADO = Path(__file__).with_name("emqxsl-ca.crt")

ARCHIVO_EXCEL = Path(__file__).with_name(
    "historial_estacionamiento.xlsx"
)

NOMBRES_PLAZAS = [
    "Rojo", "Azul", "Verde",
    "Morado", "Negro", "Cafe"
]

def preparar_excel():
    if ARCHIVO_EXCEL.exists():
        wb = load_workbook(ARCHIVO_EXCEL)
    else:
        wb = Workbook()

    if "EstadoActual" not in wb.sheetnames:
        ws = wb.create_sheet("EstadoActual")
        ws.append([
            "Plaza", "Estado", "Ultima actualizacion"
        ])
        aplicar_formato(ws)

        for nombre in NOMBRES_PLAZAS:
            ws.append([nombre, "Sin datos", ""])

    if "Historial" not in wb.sheetnames:
        ws = wb.create_sheet("Historial")
        ws.append(["Fecha y hora", "Plaza", "Estado"])
        aplicar_formato(ws)

    if "Sheet" in wb.sheetnames and len(wb.sheetnames) > 1:
        del wb["Sheet"]

    wb.save(ARCHIVO_EXCEL)
    wb.close()


def aplicar_formato(ws):
    relleno = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    for celda in ws[1]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = relleno
        celda.alignment = Alignment(horizontal="center")

    for columna, ancho in enumerate([22, 18, 25], start=1):
        ws.column_dimensions[
            get_column_letter(columna)
        ].width = ancho

    ws.freeze_panes = "A2"

def guardar_en_excel(contenido):
    fecha_hora = contenido.get("timestamp", "Sin fecha")
    plazas = contenido.get("plazas", {})

    if not isinstance(plazas, dict):
        raise ValueError("El campo 'plazas' no es un diccionario.")

    wb = load_workbook(ARCHIVO_EXCEL)
    ws_actual = wb["EstadoActual"]
    ws_historial = wb["Historial"]

    filas = {}

    for fila in range(2, ws_actual.max_row + 1):
        nombre = ws_actual.cell(fila, 1).value
        if nombre is not None:
            filas[str(nombre)] = fila

    for nombre, estado in plazas.items():
        if isinstance(estado, dict):
            estado = estado.get("estado", str(estado))

        nombre = str(nombre)
        estado = str(estado)

        if nombre in filas:
            fila = filas[nombre]
            estado_anterior = ws_actual.cell(fila, 2).value
        else:
            fila = ws_actual.max_row + 1
            estado_anterior = None
            ws_actual.cell(fila, 1, nombre)
            filas[nombre] = fila

        ws_actual.cell(fila, 2, estado)
        ws_actual.cell(fila, 3, fecha_hora)

        if estado_anterior != estado:
            ws_historial.append([
                fecha_hora, nombre, estado
            ])

    wb.save(ARCHIVO_EXCEL)
    wb.close()

def al_conectar(cliente, datos, flags, razon, propiedades):
    if razon.is_failure:
        print(f"Error de conexion MQTT: {razon}")
        return

    print("Receptor conectado a EMQX Cloud.")
    cliente.subscribe(TOPICO, qos=1)
    print(f"Suscrito al topico: {TOPICO}")


def al_recibir(cliente, datos, mensaje):
    try:
        contenido = json.loads(
            mensaje.payload.decode("utf-8")
        )

        print("\n" + "=" * 40)
        print("ESTACIONAMIENTO")
        print(
            "Fecha y hora:",
            contenido.get("timestamp", "Sin fecha")
        )
        print("-" * 40)

        plazas = contenido.get("plazas", {})

        for nombre, estado in plazas.items():
            print(f"Plaza {nombre}: {estado}")

        guardar_en_excel(contenido)

        print(f"Excel actualizado: {ARCHIVO_EXCEL.name}")
        print("=" * 40)

    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        print("Mensaje con formato incorrecto:", error)

    except PermissionError:
        print(
            "No se pudo guardar el Excel. "
            "Cierra el archivo si está abierto en Excel."
        )

    except Exception as error:
        print(f"Error al procesar o guardar: {error}")

preparar_excel()

cliente = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id="receptor_estacionamiento_excel"
)

cliente.username_pw_set(USUARIO, CONTRASENA)

cliente.tls_set(
    ca_certs=str(CERTIFICADO),
    cert_reqs=ssl.CERT_REQUIRED
)

cliente.on_connect = al_conectar
cliente.on_message = al_recibir

try:
    print("Conectando receptor...")
    print(f"Archivo Excel: {ARCHIVO_EXCEL}")

    cliente.connect(BROKER, PUERTO, keepalive=60)
    cliente.loop_forever()

except KeyboardInterrupt:
    print("\nReceptor detenido por el usuario.")

except Exception as error:
    print("Error al conectar el receptor:", error)

finally:
    cliente.disconnect()
    print("Receptor detenido.")