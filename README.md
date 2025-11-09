# Sistema de Control de Acceso con RFID

Sistema completo de control de acceso utilizando tecnología RFID, desarrollado con Django y Arduino. Permite gestionar usuarios, registrar accesos en tiempo real y generar reportes.

## Características

- **Control de acceso en tiempo real** con lectores RFID
- **Gestión de usuarios** y perfiles
- **Historial completo** de accesos con filtros
- **Generación de reportes** en PDF
- **Interfaz web responsive** para administración
- **Comunicación serial** con Arduino
- **Sistema de roles** (administradores/empleados)

## Requisitos del Sistema

### Hardware
- Arduino Uno/Nano
- Módulo RFID RC522
- LEDs (Rojo, Verde, Azul)
- Buzzer
- Cables y resistencias

### Software
- Python 3.8+
- Django 5.2+
- PySerial
- Arduino IDE

## Instalación Rápida

### 1. Clonar el repositorio
```bash
git clone https://github.com/tu-usuario/sistema-control-acceso.git
cd sistema-control-acceso
### 2. Crear entorno virtual
python -m venv venv
# Windows:
venv\Scripts\activate
### 3. Instalar dependencias
pip install -r requirements.txt
### 4. Configurar base de datos
python manage.py makemigrations
python manage.py migrate
### 5. Crear superusuario
python manage.py createsuperuser
### 6. Ejecutar servidor
python manage.py runserver
## Código Arduino

El sketch para Arduino se encuentra en `arduino/rfid_access_control.ino`

### Instalación:
1. Abrir el archivo `.ino` en Arduino IDE
2. Instalar la librería **MFRC522** via `Sketch → Include Library → Manage Libraries`
3. Seleccionar placa **Arduino Uno** y puerto correcto
4. Cargar el sketch