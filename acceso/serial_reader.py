import serial
import time

def leer_uid():
    try:
        arduino = serial.Serial('COM4', 9600, timeout=1)
        time.sleep(2)
        while True:
            line = arduino.readline().decode().strip()
            if line.startswith("UID:"):
                uid = line.split(":")[1]
                print("Tarjeta detectada:", uid)
                return uid
    except Exception as e:
        print("Error:", e)
