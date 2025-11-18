from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from .models import PerfilUsuario, HistorialAcceso
from django.contrib import messages
import serial
import time
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q
from django.utils.timezone import make_aware
from datetime import datetime, timedelta
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import io
import atexit
ARDUINO_PORT = 'COM4'
ARDUINO_BAUD = 9600

try:
    ser = serial.Serial(ARDUINO_PORT, ARDUINO_BAUD, timeout=0.5)
    time.sleep(2)
    print(f"Arduino conectado en {ARDUINO_PORT}")
except Exception as e:
    print(f"Error conectando al Arduino: {e}")
    ser = None
    
def es_administrador(user):
    """Verificar si el usuario es administrador"""
    return user.is_authenticated and user.is_staff

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        usuario = authenticate(request, username=username, password=password)
        
        if usuario is not None and usuario.is_staff:
            login(request, usuario)
            return redirect("dashboard")
        else:
            messages.error(request, "Acceso denegado. Solo personal autorizado.")

    return render(request, "acceso/login.html")

def logout_view(request):
    logout(request)
    return redirect("login")

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def dashboard_view(request):
    """Dashboard principal del administrador"""
    total_usuarios = PerfilUsuario.objects.count()
    total_accesos = HistorialAcceso.objects.count()
    
    hoy = timezone.now().date()
    accesos_hoy = HistorialAcceso.objects.filter(
        fecha_hora__date=hoy
    ).count()
    
    ultimos_eventos = HistorialAcceso.objects.select_related('usuario').order_by('-fecha_hora')[:10]
    
    context = {
        'total_usuarios': total_usuarios,
        'total_accesos': total_accesos,
        'accesos_hoy': accesos_hoy,
        'ultimos_eventos': ultimos_eventos,
    }
    
    return render(request, "acceso/dashboard.html", context)

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def acceso_tiempo_real_view(request):
    """Vista de acceso en tiempo real"""
    return render(request, "acceso/acceso.html")

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def check_rfid_view(request):
    """Verifica lectura RFID desde Arduino"""
    global ser

    mensaje = ""
    clase = ""
    usuario_info = {}
    edad_minima = 18 

    try:
        if ser is None or not ser.is_open:
            ser = serial.Serial(ARDUINO_PORT, ARDUINO_BAUD, timeout=0.5)
            time.sleep(2)
            print("Reabriendo conexión con Arduino...")

        linea = ser.readline().decode('utf-8', errors='ignore').strip()
        if linea:
            print(f"Dato recibido: '{linea}'")

            if linea in ["READY", "Sistema RFID Iniciado", "ACCESO_PERMITIDO", "ACCESO_DENEGADO"]:
                print(f"Mensaje del sistema Arduino: {linea}")
                mensaje = "Esperando tarjeta..."
                clase = "info"
            elif len(linea) >= 6 and len(linea) <= 14 and all(c in '0123456789abcdef' for c in linea):
                uid = linea
                print(f"UID detectado: {uid}")

                try:
                    perfil = PerfilUsuario.objects.get(uid_tarjeta=uid)
                    usuario = perfil.usuario

                    # VERIFICAR EDAD
                    if perfil.fecha_nacimiento:
                        edad = perfil.calcular_edad()
                        if edad is not None and edad >= edad_minima:
                            # ACCESO PERMITIDO - Mayor de edad
                            HistorialAcceso.objects.create(
                                usuario=usuario,
                                uid_tarjeta=uid,
                                estado="permitido",
                                ubicacion="Entrada Principal"
                            )

                            mensaje = f"ACCESO PERMITIDO - {usuario.username} (Edad: {edad} años)"
                            clase = "ok"
                            usuario_info = {
                                "nombre": usuario.get_full_name() or usuario.username,
                                "rol": perfil.get_rol_display(),
                                "edad": edad,
                                "usuario": usuario.username,
                            }
                            enviar_comando_arduino('GRANTED')
                        else:
                            # ACCESO DENEGADO - Menor de edad
                            HistorialAcceso.objects.create(
                                usuario=usuario,
                                uid_tarjeta=uid,
                                estado="denegado",
                                ubicacion="Entrada Principal"
                            )
                            mensaje = f"ACCESO DENEGADO - {usuario.username} es menor de edad ({edad} años)"
                            clase = "error"
                            usuario_info = {
                                "nombre": usuario.get_full_name() or usuario.username,
                                "rol": perfil.get_rol_display(),
                                "edad": edad,
                                "usuario": usuario.username,
                            }
                            enviar_comando_arduino('DENIED')
                    else:
                        # ACCESO DENEGADO - Sin fecha de nacimiento registrada
                        HistorialAcceso.objects.create(
                            usuario=usuario,
                            uid_tarjeta=uid,
                            estado="denegado",
                            ubicacion="Entrada Principal"
                        )
                        mensaje = f"ACCESO DENEGADO - {usuario.username} no tiene fecha de nacimiento registrada"
                        clase = "error"
                        usuario_info = {
                            "nombre": usuario.get_full_name() or usuario.username,
                            "rol": perfil.get_rol_display(),
                            "usuario": usuario.username,
                        }
                        enviar_comando_arduino('DENIED')

                except PerfilUsuario.DoesNotExist:
                    HistorialAcceso.objects.create(
                        uid_tarjeta=uid,
                        estado="denegado",
                        ubicacion="Entrada Principal"
                    )
                    mensaje = "ACCESO DENEGADO - Tarjeta no registrada"
                    clase = "error"
                    enviar_comando_arduino('DENIED')

            else:
                mensaje = "Esperando tarjeta..."
                clase = "info"
        else:
            mensaje = "Esperando tarjeta..."
            clase = "info"

    except Exception as e:
        mensaje = f"Error: {e}"
        clase = "error"
        print(f"ERROR: {e}")

    return JsonResponse({
        "mensaje": mensaje,
        "clase": clase,
        "usuario": usuario_info
    })
    
def cerrar_conexion_serial():
    global ser
    if ser and ser.is_open:
        ser.close()
        print("Conexión serial cerrada")

atexit.register(cerrar_conexion_serial)

def enviar_comando_arduino(comando):
    """Enviar comando al Arduino"""
    global ser  
    
    try:
        print(f"Intentando enviar comando: {comando}")
        
        if ser is None or not ser.is_open:
            print("Reabriendo conexión con Arduino...")
            ser = serial.Serial(ARDUINO_PORT, ARDUINO_BAUD, timeout=1)
            time.sleep(2) 
        
        ser.write(f"{comando}\n".encode())
        ser.flush()  
        print(f"Comando '{comando}' enviado exitosamente")
        
    except Exception as e:
        print(f"Error enviando comando '{comando}': {e}")
        try:
            ser.close()
        except:
            pass
        ser = None

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def gestion_usuarios_view(request):
    """Gestión completa de usuarios"""
    if request.method == "POST":
        try:
            username = request.POST.get("username")
            password = request.POST.get("password")
            uid_tarjeta = request.POST.get("uid_tarjeta", "").strip()
            rol = request.POST.get("rol", "empleado")
            email = request.POST.get("email", "")
            nombre = request.POST.get("first_name", "")
            apellido = request.POST.get("last_name", "")
            fecha_nacimiento = request.POST.get("fecha_nacimiento", "").strip()
            
            if User.objects.filter(username=username).exists():
                messages.error(request, f"El usuario {username} ya existe")
            else:
                user = User.objects.create_user(
                    username=username,
                    password=password,
                    email=email,
                    first_name=nombre,
                    last_name=apellido
                )

                # Convertir fecha_nacimiento a objeto Date si se proporcionó
                fecha_nacimiento_obj = None
                if fecha_nacimiento:
                    try:
                        fecha_nacimiento_obj = datetime.strptime(fecha_nacimiento, '%Y-%m-%d').date()
                    except ValueError:
                        messages.warning(request, f"Formato de fecha inválido para {username}. Se guardará sin fecha de nacimiento.")

                perfil = PerfilUsuario.objects.create(
                    usuario=user,
                    uid_tarjeta=uid_tarjeta if uid_tarjeta else None,
                    fecha_nacimiento=fecha_nacimiento_obj,
                    rol=rol
                )

                # Calcular edad si se proporcionó fecha de nacimiento
                edad_info = ""
                if fecha_nacimiento_obj:
                    edad = perfil.calcular_edad()
                    edad_info = f" (Edad: {edad} años)" if edad else ""

                messages.success(request, f"Usuario {username} creado exitosamente!{edad_info}")
            
        except Exception as e:
            messages.error(request, f"Error al crear usuario: {e}")

    usuarios = PerfilUsuario.objects.select_related('usuario').all()
    return render(request, "acceso/usuarios.html", {"usuarios": usuarios})

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def editar_usuario_view(request, user_id):
    """Editar usuario existente"""
    if request.method == "POST":
        try:
            perfil = get_object_or_404(PerfilUsuario, id=user_id)
            usuario = perfil.usuario
            
            usuario.first_name = request.POST.get("first_name", "")
            usuario.last_name = request.POST.get("last_name", "")
            usuario.email = request.POST.get("email", "")
            usuario.save()
            
            uid_tarjeta = request.POST.get("uid_tarjeta", "").strip()
            perfil.uid_tarjeta = uid_tarjeta if uid_tarjeta else None
            perfil.rol = request.POST.get("rol", "empleado")
            
            # Actualizar fecha de nacimiento
            fecha_nacimiento = request.POST.get("fecha_nacimiento", "").strip()
            if fecha_nacimiento:
                try:
                    perfil.fecha_nacimiento = datetime.strptime(fecha_nacimiento, '%Y-%m-%d').date()
                except ValueError:
                    messages.warning(request, f"Formato de fecha inválido. No se actualizó la fecha de nacimiento.")
            else:
                perfil.fecha_nacimiento = None
                
            perfil.save()
            
            # Mostrar información de edad actualizada
            edad_info = ""
            if perfil.fecha_nacimiento:
                edad = perfil.calcular_edad()
                edad_info = f" (Edad actual: {edad} años)" if edad else ""
            
            messages.success(request, f"Usuario {usuario.username} actualizado exitosamente!{edad_info}")
            
        except Exception as e:
            messages.error(request, f"Error al actualizar usuario: {e}")
    
    return redirect("gestion_usuarios")

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def eliminar_usuario_view(request, user_id):
    """Eliminar usuario"""
    if request.method == "POST":
        try:
            perfil = get_object_or_404(PerfilUsuario, id=user_id)
            username = perfil.usuario.username
            
            perfil.usuario.delete()
            
            messages.success(request, f"Usuario {username} eliminado exitosamente!")
            
        except Exception as e:
            messages.error(request, f"Error al eliminar usuario: {e}")
    
    return redirect("gestion_usuarios")

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def historial_accesos_view(request):
    """Historial completo de accesos con filtros y paginación"""
    estado_filter = request.GET.get('estado')
    fecha_desde = request.GET.get('fecha_desde')
    fecha_hasta = request.GET.get('fecha_hasta')
    usuario_filter = request.GET.get('usuario', '').strip()
    por_pagina = int(request.GET.get('por_pagina', 10)) 
    
    historial = HistorialAcceso.objects.select_related('usuario').all().order_by("-fecha_hora")
    
    if estado_filter:
        historial = historial.filter(estado=estado_filter)
    
    if fecha_desde:
        try:
            fecha_desde_obj = make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
            historial = historial.filter(fecha_hora__date__gte=fecha_desde_obj.date())
        except ValueError:
            pass
    
    if fecha_hasta:
        try:
            fecha_hasta_obj = make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d'))
            historial = historial.filter(fecha_hora__date__lte=fecha_hasta_obj.date())
        except ValueError:
            pass
    
    if usuario_filter:
        historial = historial.filter(
            Q(usuario__username__icontains=usuario_filter) |
            Q(usuario__first_name__icontains=usuario_filter) |
            Q(usuario__last_name__icontains=usuario_filter) |
            Q(uid_tarjeta__icontains=usuario_filter)
        )
    
    total_registros = historial.count()
    total_permitidos = historial.filter(estado='permitido').count()
    total_denegados = historial.filter(estado='denegado').count()
    porcentaje_exito = round((total_permitidos / total_registros * 100), 1) if total_registros > 0 else 0
    
    paginator = Paginator(historial, por_pagina)
    page = request.GET.get('page', 1)
    
    try:
        historial_paginado = paginator.page(page)
    except PageNotAnInteger:
        historial_paginado = paginator.page(1)
    except EmptyPage:
        historial_paginado = paginator.page(paginator.num_pages)
    
    context = {
        "historial": historial_paginado,
        "page_obj": historial_paginado,
        "total_registros": total_registros,
        "total_permitidos": total_permitidos,
        "total_denegados": total_denegados,
        "porcentaje_exito": porcentaje_exito,
        "por_pagina": por_pagina,
        "estado_filter": estado_filter,
        "fecha_desde": fecha_desde,
        "fecha_hasta": fecha_hasta,
        "usuario_filter": usuario_filter,
    }
    
    return render(request, "acceso/historial.html", context)

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def historial_pdf_view(request):
    """Generar PDF con todos los registros del historial"""
    estado_filter = request.GET.get('estado')
    fecha_desde = request.GET.get('fecha_desde')
    fecha_hasta = request.GET.get('fecha_hasta')
    usuario_filter = request.GET.get('usuario', '').strip()
    
    historial = HistorialAcceso.objects.select_related('usuario').all().order_by("-fecha_hora")
    
    if estado_filter:
        historial = historial.filter(estado=estado_filter)
    
    if fecha_desde:
        try:
            fecha_desde_obj = make_aware(datetime.strptime(fecha_desde, '%Y-%m-%d'))
            historial = historial.filter(fecha_hora__date__gte=fecha_desde_obj.date())
        except ValueError:
            pass
    
    if fecha_hasta:
        try:
            fecha_hasta_obj = make_aware(datetime.strptime(fecha_hasta, '%Y-%m-%d'))
            historial = historial.filter(fecha_hora__date__lte=fecha_hasta_obj.date())
        except ValueError:
            pass
    
    if usuario_filter:
        historial = historial.filter(
            Q(usuario__username__icontains=usuario_filter) |
            Q(usuario__first_name__icontains=usuario_filter) |
            Q(usuario__last_name__icontains=usuario_filter) |
            Q(uid_tarjeta__icontains=usuario_filter)
        )
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1*inch, bottomMargin=1*inch)
    
    elements = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        spaceAfter=30,
        alignment=1, 
    )
    
    title = Paragraph("HISTORIAL DE ACCESOS - SISTEMA DE CONTROL", title_style)
    elements.append(title)
    
    info_style = ParagraphStyle(
        'CustomInfo',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=12,
    )
    
    fecha_generacion = datetime.now().strftime("%d/%m/%Y %H:%M")
    total_registros = historial.count()
    
    info_text = f"""
    <b>Fecha de generación:</b> {fecha_generacion}<br/>
    <b>Total de registros:</b> {total_registros}<br/>
    <b>Filtros aplicados:</b> {obtener_texto_filtros(request)}<br/>
    """
    
    info = Paragraph(info_text, info_style)
    elements.append(info)
    elements.append(Spacer(1, 0.2*inch))
    
    data = [['FECHA', 'HORA', 'USUARIO', 'UID TARJETA', 'ESTADO', 'UBICACIÓN']]
    
    for registro in historial:
        usuario_nombre = ""
        if registro.usuario:
            usuario_nombre = registro.usuario.get_full_name() or registro.usuario.username
        else:
            usuario_nombre = "Tarjeta no registrada"
        
        fecha = registro.fecha_hora.strftime("%d/%m/%Y")
        hora = registro.fecha_hora.strftime("%H:%M:%S")
        estado = "PERMITIDO" if registro.estado == 'permitido' else "DENEGADO"
        
        data.append([fecha, hora, usuario_nombre, registro.uid_tarjeta, estado, registro.ubicacion])
    
    if len(data) > 1: 
        table = Table(data, repeatRows=1)
        
        table_style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ALIGN', (0, 1), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
            
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
        ])
        
        for i, registro in enumerate(historial, start=1):  
            color_estado = colors.green if registro.estado == 'permitido' else colors.red
            table_style.add('TEXTCOLOR', (4, i), (4, i), color_estado)
        
        table.setStyle(table_style)
        elements.append(table)
    else:
        no_data = Paragraph("<b>No hay registros para mostrar con los filtros aplicados</b>", styles['Normal'])
        elements.append(no_data)
    
    doc.build(elements)
    
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="historial_accesos.pdf"'
    
    return response

def obtener_texto_filtros(request):
    """Obtener texto descriptivo de los filtros aplicados"""
    filtros = []
    
    if request.GET.get('estado'):
        estado = 'Permitidos' if request.GET.get('estado') == 'permitido' else 'Denegados'
        filtros.append(f"Estado: {estado}")
    
    if request.GET.get('fecha_desde'):
        filtros.append(f"Desde: {request.GET.get('fecha_desde')}")
    
    if request.GET.get('fecha_hasta'):
        filtros.append(f"Hasta: {request.GET.get('fecha_hasta')}")
    
    if request.GET.get('usuario'):
        filtros.append(f"Usuario: {request.GET.get('usuario')}")
    
    return ', '.join(filtros) if filtros else 'Sin filtros'

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def configuracion_view(request):
    """Configuración del sistema"""
    return render(request, "acceso/configuracion.html")

@login_required(login_url='login')
@user_passes_test(es_administrador, login_url='login')
def debug_view(request):
    """Vista de debugging"""
    return render(request, "acceso/debug.html")