#include <SPI.h>
#include <MFRC522.h>

#define SS_PIN 10
#define RST_PIN 9

MFRC522 mfrc522(SS_PIN, RST_PIN);

#define LED_ROJO 2
#define LED_VERDE 3
#define LED_AZUL 4
#define BUZZER 5

void setup() {
  Serial.begin(9600);
  SPI.begin();
  mfrc522.PCD_Init();

  pinMode(LED_ROJO, OUTPUT);
  pinMode(LED_VERDE, OUTPUT);
  pinMode(LED_AZUL, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  digitalWrite(LED_AZUL, HIGH);
  digitalWrite(LED_VERDE, LOW);
  digitalWrite(LED_ROJO, LOW);

  Serial.println("READY");
  Serial.println("Sistema RFID Iniciado");
}

void loop() {
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();

    if (command == "GRANTED") {
      accessGranted();
    } else if (command == "DENIED") {
      accessDenied();
    }
  }

  if (mfrc522.PICC_IsNewCardPresent() && mfrc522.PICC_ReadCardSerial()) {
    String uid = "";
    for (byte i = 0; i < mfrc522.uid.size; i++) {
      if (mfrc522.uid.uidByte[i] < 0x10) {
        uid += "0";
      }
      uid += String(mfrc522.uid.uidByte[i], HEX);
    }
    uid.toLowerCase();

    Serial.println(uid); 

    digitalWrite(LED_AZUL, LOW);
    delay(100);
    digitalWrite(LED_AZUL, HIGH);
    beep(1, 50); 

    mfrc522.PICC_HaltA();
    delay(500); 
  }

  delay(50);
}

void accessGranted() {
  Serial.println("ACCESO_PERMITIDO");
  digitalWrite(LED_AZUL, LOW);
  digitalWrite(LED_VERDE, HIGH);
  digitalWrite(LED_ROJO, LOW);
  beep(2, 200); 
  delay(3000);
  digitalWrite(LED_VERDE, LOW);
  digitalWrite(LED_AZUL, HIGH);
}

void accessDenied() {
  Serial.println("ACCESO_DENEGADO");
  digitalWrite(LED_AZUL, LOW);
  digitalWrite(LED_ROJO, HIGH);
  digitalWrite(LED_VERDE, LOW);
  beep(1, 500); 
  delay(3000);
  digitalWrite(LED_ROJO, LOW);
  digitalWrite(LED_AZUL, HIGH);
}

void beep(int times, int duration) {
  for (int i = 0; i < times; i++) {
    digitalWrite(BUZZER, HIGH);
    delay(duration);
    digitalWrite(BUZZER, LOW);
    if (i < times - 1) delay(100);
  }
}