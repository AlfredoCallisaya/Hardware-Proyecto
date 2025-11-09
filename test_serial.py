import serial, time

ser = serial.Serial('COM4', 9600, timeout=1)
time.sleep(2)
print("Conectado a:", ser.name)

while True:
    linea = ser.readline().decode('utf-8', errors='ignore').strip()
    if linea:
        print("Recibido:", linea)
