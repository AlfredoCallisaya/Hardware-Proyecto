from django.db import models
from django.contrib.auth.models import User

class PerfilUsuario(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    uid_tarjeta = models.CharField(max_length=50, unique=True, null=True, blank=True)
    rol = models.CharField(
        max_length=50, 
        choices=[
            ("admin", "Administrador"), 
            ("empleado", "Empleado"),
            ("visitante", "Visitante"),
            ("seguridad", "Personal de Seguridad")
        ],
        default="empleado"
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.usuario.username} - {self.rol}"

class HistorialAcceso(models.Model):
    usuario = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="Usuario"
    )
    uid_tarjeta = models.CharField(max_length=50, verbose_name="UID Tarjeta")
    fecha_hora = models.DateTimeField(auto_now_add=True, verbose_name="Fecha/Hora")
    estado = models.CharField(
        max_length=20, 
        choices=[("permitido", "Permitido"), ("denegado", "Denegado")],
        verbose_name="Estado"
    )
    ubicacion = models.CharField(
        max_length=100, 
        default="Entrada Principal",
        verbose_name="Ubicación"
    )
    
    class Meta:
        ordering = ['-fecha_hora']
        verbose_name = "Registro de Acceso"
        verbose_name_plural = "Historial de Accesos"
    
    def __str__(self):
        nombre = self.usuario.username if self.usuario else "TARJETA NO REGISTRADA"
        return f"{nombre} - {self.estado} - {self.fecha_hora}"