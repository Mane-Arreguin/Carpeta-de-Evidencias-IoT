#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>
#include <time.h>


const char* ssid = "Docentes-A";
const char* password = "Docentes*28up";

// Direccion obtenida de broker Practica
const char* mqttServidor =
  "b161ca66.ala.us-east-1.emqxsl.com";

const int mqttPuerto = 8883;

// Usuario que acabas de crear
const char* mqttUsuario = "esp32_calidad_aire";

// Escribe aqui tu contraseña MQTT
const char* mqttClave = "calidadAire";

// Tema exclusivo para calidad del aire
const char* mqttTema = "upg/calidad_aire/datos";

// UPG_01 = Entrada
// UPG_02 = Zona intermedia

const char* ubicacion = "UPG_01";

// ==========================================
// CERTIFICADO CA DE EMQX
// ==========================================

const char* certificadoCA = R"EOF(
-----BEGIN CERTIFICATE-----
MIIDjjCCAnagAwIBAgIQAzrx5qcRqaC7KGSxHQn65TANBgkqhkiG9w0BAQsFADBh
MQswCQYDVQQGEwJVUzEVMBMGA1UEChMMRGlnaUNlcnQgSW5jMRkwFwYDVQQLExB3
d3cuZGlnaWNlcnQuY29tMSAwHgYDVQQDExdEaWdpQ2VydCBHbG9iYWwgUm9vdCBH
MjAeFw0xMzA4MDExMjAwMDBaFw0zODAxMTUxMjAwMDBaMGExCzAJBgNVBAYTAlVT
MRUwEwYDVQQKEwxEaWdpQ2VydCBJbmMxGTAXBgNVBAsTEHd3dy5kaWdpY2VydC5j
b20xIDAeBgNVBAMTF0RpZ2lDZXJ0IEdsb2JhbCBSb290IEcyMIIBIjANBgkqhkiG
9w0BAQEFAAOCAQ8AMIIBCgKCAQEAuzfNNNx7a8myaJCtSnX/RrohCgiN9RlUyfuI
2/Ou8jqJkTx65qsGGmvPrC3oXgkkRLpimn7Wo6h+4FR1IAWsULecYxpsMNzaHxmx
1x7e/dfgy5SDN67sH0NO3Xss0r0upS/kqbitOtSZpLYl6ZtrAGCSYP9PIUkY92eQ
q2EGnI/yuum06ZIya7XzV+hdG82MHauVBJVJ8zUtluNJbd134/tJS7SsVQepj5Wz
tCO7TG1F8PapspUwtP1MVYwnSlcUfIKdzXOS0xZKBgyMUNGPHgm+F6HmIcr9g+UQ
vIOlCsRnKPZzFBQ9RnbDhxSJITRNrw9FDKZJobq7nMWxM4MphQIDAQABo0IwQDAP
BgNVHRMBAf8EBTADAQH/MA4GA1UdDwEB/wQEAwIBhjAdBgNVHQ4EFgQUTiJUIBiV
5uNu5g/6+rkS7QYXjzkwDQYJKoZIhvcNAQELBQADggEBAGBnKJRvDkhj6zHd6mcY
1Yl9PMWLSn/pvtsrF9+wX3N3KjITOYFnQoQj8kVnNeyIv/iPsGEMNKSuIEyExtv4
NeF22d+mQrvHRAiGfzZ0JFrabA0UWTW98kndth/Jsw1HKj2ZL7tcu7XUIOGZX1NG
Fdtom/DzMNU+MeKNhJ7jitralj41E6Vf8PlwUHBHQRFXGU7Aj64GxJUTFy8bJZ91
8rGOmaFvE7FBcf6IKshPECBV1/MUReXgRPTqh5Uykw7+U0b6LJ3/iyK5S9kJRaTe
pLiaWN0bfVKfjllDiIGknibVb63dDcY3fe0Dkhvld1927jyNxF1WW6LZZm6zNTfl
MrY=
-----END CERTIFICATE-----
)EOF";

WiFiClientSecure wifiSeguro;
PubSubClient mqtt(wifiSeguro);

// SENSORES

#define DHTPIN 13
#define DHTTYPE DHT22
#define MQ_PIN 34

DHT dht(DHTPIN, DHTTYPE);

// BUZZER Y LEDS

#define BUZZER_PIN 25

#define LED_VERDE 26
#define LED_AMARILLO 32
#define LED_ROJO 33

LiquidCrystal_I2C lcd(0x27, 16, 2);

const float referenciaMQ = 1362.0;

// TIEMPOS

unsigned long ultimaLectura = 0;
unsigned long ultimoEnvio = 0;
unsigned long ultimoPitido = 0;

unsigned long ultimoIntentoWiFi = 0;
unsigned long ultimoIntentoMQTT = 0;

unsigned long inicioSistema = 0;

const unsigned long intervaloLectura = 3000;
const unsigned long intervaloEnvio = 10000;
const unsigned long calentamiento = 300000;

// ==========================================
// PROMEDIO MQ-135
// ==========================================

const int NUM_MUESTRAS = 5;

int muestras[NUM_MUESTRAS] = {0};

int posicion = 0;
int cantidad = 0;

long suma = 0;

float temperatura = NAN;
float humedad = NAN;

int gas = 0;
int estado = 0;

bool calentando = true;
bool wifiConectadoAntes = false;
bool horaSincronizada = false;

void setup() {

  Serial.begin(115200);

  dht.begin();

  pinMode(MQ_PIN, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  pinMode(LED_VERDE, OUTPUT);
  pinMode(LED_AMARILLO, OUTPUT);
  pinMode(LED_ROJO, OUTPUT);

  analogReadResolution(12);

  noTone(BUZZER_PIN);

  digitalWrite(LED_VERDE, LOW);
  digitalWrite(LED_AMARILLO, LOW);
  digitalWrite(LED_ROJO, LOW);

  Wire.begin(21, 22);

  lcd.init();
  lcd.backlight();

  lcd.setCursor(0, 0);
  lcd.print("MONITOR DE AIRE");

  lcd.setCursor(0, 1);
  lcd.print("Iniciando...");

  inicioSistema = millis();

  Serial.println("Monitor de calidad del aire");
  Serial.println("Conectando a EMQX Cloud...");

  // WIFI
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  // CERTIFICADO TLS
  wifiSeguro.setCACert(certificadoCA);

  // MQTT
  mqtt.setServer(mqttServidor, mqttPuerto);
  mqtt.setBufferSize(512);
  mqtt.setSocketTimeout(3);
}

void loop() {

  unsigned long ahora = millis();

  conectarWiFi();
  conectarMQTT();

  if (mqtt.connected()) {
    mqtt.loop();
  }

  if (ahora - ultimaLectura >= intervaloLectura) {

    ultimaLectura = ahora;

    leerSensores();
    determinarEstado();
    actualizarLEDs();

    mostrarMonitorSerie();
    mostrarLCD();
  }

  if (ahora - ultimoEnvio >= intervaloEnvio) {

    ultimoEnvio = ahora;

    enviarDatosMQTT();
  }

  controlarBuzzer();
}

void conectarWiFi() {

  if (WiFi.status() == WL_CONNECTED) {

    if (!wifiConectadoAntes) {

      wifiConectadoAntes = true;

      Serial.println("WIFI CONECTADO");

      Serial.print("IP del ESP32: ");
      Serial.println(WiFi.localIP());

      // SINCRONIZAR HORA PARA TLS
      configTime(
        0,
        0,
        "pool.ntp.org",
        "time.google.com"
      );

      horaSincronizada = false;
    }

    return;
  }

  if (wifiConectadoAntes) {

    wifiConectadoAntes = false;
    horaSincronizada = false;

    Serial.println("WiFi desconectado");
  }

  unsigned long ahora = millis();

  if (ahora - ultimoIntentoWiFi >= 15000) {

    ultimoIntentoWiFi = ahora;

    Serial.println("Reintentando WiFi...");

    WiFi.disconnect();
    WiFi.begin(ssid, password);
  }
}

// CONECTAR EMQX CLOUD

void conectarMQTT() {

  if (WiFi.status() != WL_CONNECTED) {
    return;
  }

  if (mqtt.connected()) {
    return;
  }

  // TLS NECESITA LA HORA CORRECTA
  if (!horaSincronizada) {

    time_t ahora = time(nullptr);

    if (ahora < 1700000000) {
      return;
    }

    horaSincronizada = true;

    Serial.println("Hora sincronizada");
  }

  unsigned long ahora = millis();

  if (ahora - ultimoIntentoMQTT >= 10000) {

    ultimoIntentoMQTT = ahora;

    Serial.println("Conectando a EMQX Cloud...");

    String clienteID =
      "ESP32_UPG_" + WiFi.macAddress();

    clienteID.replace(":", "");

    if (mqtt.connect(
          clienteID.c_str(),
          mqttUsuario,
          mqttClave
        )) {

      Serial.println("MQTT CONECTADO A EMQX");
    }
    else {

      Serial.print("Error MQTT: ");
      Serial.println(mqtt.state());
    }
  }
}

void leerSensores() {

  temperatura = dht.readTemperature();
  humedad = dht.readHumidity();

  gas = analogRead(MQ_PIN);

  suma -= muestras[posicion];

  muestras[posicion] = gas;

  suma += gas;

  posicion = (posicion + 1) % NUM_MUESTRAS;

  if (cantidad < NUM_MUESTRAS) {
    cantidad++;
  }
}

void determinarEstado() {

  calentando =
    (millis() - inicioSistema < calentamiento);

  if (calentando || cantidad < NUM_MUESTRAS) {

    estado = 0;
    return;
  }

  float promedio = (float)suma / cantidad;

  float cambio =
    ((promedio - referenciaMQ) / referenciaMQ) * 100.0;

  if (cambio < 15.0) {
    estado = 0;
  }
  else if (cambio < 30.0) {
    estado = 1;
  }
  else {
    estado = 2;
  }
}

// LEDS

void actualizarLEDs() {

  if (calentando) {

    digitalWrite(LED_VERDE, LOW);
    digitalWrite(LED_AMARILLO, LOW);
    digitalWrite(LED_ROJO, LOW);

    return;
  }

  digitalWrite(LED_VERDE, estado == 0 ? HIGH : LOW);
  digitalWrite(LED_AMARILLO, estado == 1 ? HIGH : LOW);
  digitalWrite(LED_ROJO, estado == 2 ? HIGH : LOW);
}

// ESTADO

String obtenerEstado() {

  if (calentando) {
    return "CALENTANDO";
  }

  if (estado == 0) {
    return "NORMAL";
  }

  if (estado == 1) {
    return "PRECAUCION";
  }

  return "ALERTA";
}

// MONITOR SERIE

void mostrarMonitorSerie() {

  Serial.println("--------------------------");

  if (isnan(temperatura) || isnan(humedad)) {

    Serial.println("Error en DHT22");
  }
  else {

    Serial.print("Temperatura: ");
    Serial.print(temperatura);
    Serial.println(" C");

    Serial.print("Humedad: ");
    Serial.print(humedad);
    Serial.println(" %");
  }

  Serial.print("MQ-135 (ADC): ");
  Serial.println(gas);

  Serial.print("Estado: ");
  Serial.println(obtenerEstado());
}

// ESCRIBIR LCD

void imprimirLinea(int fila, String texto) {

  lcd.setCursor(0, fila);

  if (texto.length() > 16) {
    texto = texto.substring(0, 16);
  }

  lcd.print(texto);

  for (int i = texto.length(); i < 16; i++) {
    lcd.print(" ");
  }
}

// MOSTRAR LCD

void mostrarLCD() {

  bool vistaSensores =
    ((millis() / 6000) % 2 == 0);

  if (vistaSensores) {

    if (isnan(temperatura) || isnan(humedad)) {

      imprimirLinea(0, "Error en DHT22");
      imprimirLinea(1, "Sin datos");
    }
    else {

      imprimirLinea(
        0,
        "Temp: " + String(temperatura, 1) + " C"
      );

      imprimirLinea(
        1,
        "Humedad: " + String(humedad, 1) + "%"
      );
    }
  }
  else {

    imprimirLinea(
      0,
      "MQ-135: " + String(gas)
    );

    imprimirLinea(
      1,
      obtenerEstado()
    );
  }
}

// ENVIAR A EMQX CLOUD

void enviarDatosMQTT() {

  if (!mqtt.connected()) {
    return;
  }

  String mensaje = "{";

  mensaje += "\"ubicacion\":\"";
  mensaje += ubicacion;
  mensaje += "\",";

  mensaje += "\"temperatura\":";

  if (isnan(temperatura)) {
    mensaje += "null";
  }
  else {
    mensaje += String(temperatura, 2);
  }

  mensaje += ",\"humedad\":";

  if (isnan(humedad)) {
    mensaje += "null";
  }
  else {
    mensaje += String(humedad, 2);
  }

  mensaje += ",\"mq135_adc\":";
  mensaje += String(gas);

  mensaje += ",\"estado\":\"";
  mensaje += obtenerEstado();
  mensaje += "\"";

  mensaje += "}";

  if (mqtt.publish(mqttTema, mensaje.c_str())) {

    Serial.println("Datos enviados a EMQX Cloud");
  }
  else {

    Serial.println("Error al enviar datos");
  }
}

// BUZZER

void controlarBuzzer() {

  unsigned long ahora = millis();

  if (calentando || estado == 0) {

    noTone(BUZZER_PIN);
    return;
  }

  if (estado == 1) {

    if (ahora - ultimoPitido >= 3000) {

      tone(BUZZER_PIN, 1000, 150);

      ultimoPitido = ahora;
    }
  }
  else {

    if (ahora - ultimoPitido >= 500) {

      tone(BUZZER_PIN, 2000, 200);

      ultimoPitido = ahora;
    }
  }
}