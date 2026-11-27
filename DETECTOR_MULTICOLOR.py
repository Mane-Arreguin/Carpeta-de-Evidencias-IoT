import cv2
import numpy as np

camara = cv2.VideoCapture(0)
if not camara.isOpened():
    print("Camara no detectada")
    raise SystemExit

cv2.namedWindow("Camara_1")

prev_rojo = None
prev_azul = None
prev_verde = None
prev_amarillo = None 
prev_naranja = None
prev_morado = None

while True:
    ret, frame = camara.read()
    if not ret:
        break

# ROJO
    roi_rojo = frame[100:200, 100:200]
    hsv_rojo = cv2.cvtColor(roi_rojo, cv2.COLOR_BGR2HSV)
    lower_red1 = np.array([0, 100, 70])
    upper_red1 = np.array([10, 255, 255])
    mask_red1 = cv2.inRange(hsv_rojo, lower_red1, upper_red1)
    lower_red2 = np.array([170, 100, 70])
    upper_red2 = np.array([180, 255, 255])
    mask_red2 = cv2.inRange(hsv_rojo, lower_red2, upper_red2)
    mask_rojo = cv2.bitwise_or(mask_red1, mask_red2)
    red_pixels = cv2.countNonZero(mask_rojo)

    if red_pixels > 5000:
        status_rojo = "Ocupado"
        color_rojo = (0, 0, 255)
    else:
        status_rojo = "Libre"
        color_rojo = (0, 255, 0)

    if status_rojo != prev_rojo:
        print(f"Rojo: {status_rojo}")
        prev_rojo = status_rojo

    cv2.rectangle(frame, (100, 100), (200, 200), color_rojo, 2)
    cv2.putText(frame, status_rojo, (100, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color_rojo, 2, cv2.LINE_AA)

# AZUL
    roi_azul = frame[100:200, 230:330]
    hsv_azul = cv2.cvtColor(roi_azul, cv2.COLOR_BGR2HSV)
    lower_blue = np.array([100, 100, 70])
    upper_blue = np.array([130, 255, 255])
    mask_azul = cv2.inRange(hsv_azul, lower_blue, upper_blue)
    blue_pixels = cv2.countNonZero(mask_azul)

    if blue_pixels > 5000:
        status_azul = "Ocupado"
        color_azul = (0, 0, 255)
    else:
        status_azul = "Libre"
        color_azul = (0, 255, 0)

    if status_azul != prev_azul:
        print(f"Azul: {status_azul}")
        prev_azul = status_azul

    cv2.rectangle(frame, (230, 100), (330, 200), color_azul, 2)
    cv2.putText(frame, status_azul, (230, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color_azul, 2, cv2.LINE_AA)

# VERDE
    roi_verde = frame[100:200, 360:460]
    hsv_verde = cv2.cvtColor(roi_verde, cv2.COLOR_BGR2HSV)
    lower_green = np.array([40, 100, 70])
    upper_green = np.array([80, 255, 255])
    mask_verde = cv2.inRange(hsv_verde, lower_green, upper_green)
    green_pixels = cv2.countNonZero(mask_verde)

    if green_pixels > 5000:
        status_verde = "Ocupado"
        color_verde = (0, 0, 255)
    else:
        status_verde = "Libre"
        color_verde = (0, 255, 0)

    if status_verde != prev_verde:
        print(f"Verde: {status_verde}")
        prev_verde = status_verde

    cv2.rectangle(frame, (360, 100), (460, 200), color_verde, 2)
    cv2.putText(frame, status_verde, (360, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color_verde, 2, cv2.LINE_AA)

# AMARILLO
    roi_amarillo = frame[240:340, 100:200]
    hsv_amarillo = cv2.cvtColor(roi_amarillo, cv2.COLOR_BGR2HSV)
    lower_yellow = np.array([20, 100, 70])
    upper_yellow = np.array([35, 255, 255])
    mask_amarillo = cv2.inRange(hsv_amarillo, lower_yellow, upper_yellow)
    yellow_pixels = cv2.countNonZero(mask_amarillo)

    if yellow_pixels > 5000:
        status_amarillo = "Ocupado"
        color_amarillo = (0, 0, 255)
    else:
        status_amarillo = "Libre"
        color_amarillo = (0, 255, 0)

    if status_amarillo != prev_amarillo:
        print(f"Amarillo: {status_amarillo}")
        prev_amarillo = status_amarillo

    cv2.rectangle(frame, (100, 240), (200, 340), color_amarillo, 2)
    cv2.putText(frame, status_amarillo, (100, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color_amarillo, 2, cv2.LINE_AA)

# NARANJA
    roi_naranja = frame[240:340, 230:330]
    hsv_naranja = cv2.cvtColor(roi_naranja, cv2.COLOR_BGR2HSV)
    lower_orange = np.array([11, 100, 70])
    upper_orange = np.array([19, 255, 255])
    mask_naranja = cv2.inRange(hsv_naranja, lower_orange, upper_orange)
    orange_pixels = cv2.countNonZero(mask_naranja)

    if orange_pixels > 5000:
        status_naranja = "Ocupado"
        color_naranja = (0, 0, 255)
    else:
        status_naranja = "Libre"
        color_naranja = (0, 255, 0)

    if status_naranja != prev_naranja:
        print(f"Naranja: {status_naranja}")
        prev_naranja = status_naranja

    cv2.rectangle(frame, (230, 240), (330, 340), color_naranja, 2)
    cv2.putText(frame, status_naranja, (230, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color_naranja, 2, cv2.LINE_AA)

# MORADO
    roi_morado = frame[240:340, 360:460]
    hsv_morado = cv2.cvtColor(roi_morado, cv2.COLOR_BGR2HSV)
    lower_purple = np.array([135, 100, 70])
    upper_purple = np.array([165, 255, 255])
    mask_morado = cv2.inRange(hsv_morado, lower_purple, upper_purple)
    purple_pixels = cv2.countNonZero(mask_morado)

    if purple_pixels > 5000:
        status_morado = "Ocupado"
        color_morado = (0, 0, 255)
    else:
        status_morado = "Libre"
        color_morado = (0, 255, 0)

    if status_morado != prev_morado:
        print(f"Morado: {status_morado}")
        prev_morado = status_morado

    cv2.rectangle(frame, (360, 240), (460, 340), color_morado, 2)
    cv2.putText(frame, status_morado, (360, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color_morado, 2, cv2.LINE_AA)
    cv2.imshow("Camara_1", frame)

    tecla = cv2.waitKey(1) & 0xFF
    if tecla == 27:
        break

camara.release()
cv2.destroyAllWindows()
cv2.waitKey(1)
