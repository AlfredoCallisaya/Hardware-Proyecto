from django.contrib import admin
from .models import PerfilUsuario, HistorialAcceso

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'uid_tarjeta', 'rol', 'fecha_creacion']
    search_fields = ['usuario__username', 'uid_tarjeta']

@admin.register(HistorialAcceso)
class HistorialAccesoAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'uid_tarjeta', 'estado', 'fecha_hora']
    list_filter = ['estado', 'fecha_hora']
    search_fields = ['usuario__username', 'uid_tarjeta']