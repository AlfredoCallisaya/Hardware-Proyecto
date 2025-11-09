from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('acceso-tiempo-real/', views.acceso_tiempo_real_view, name='acceso_tiempo_real'),
    path('check-rfid/', views.check_rfid_view, name='check_rfid'),
    path('usuarios/', views.gestion_usuarios_view, name='gestion_usuarios'),
    path('editar-usuario/<int:user_id>/', views.editar_usuario_view, name='editar_usuario'),
    path('eliminar-usuario/<int:user_id>/', views.eliminar_usuario_view, name='eliminar_usuario'),
    path('historial/', views.historial_accesos_view, name='historial_accesos'),
    path('historial/pdf/', views.historial_pdf_view, name='historial_pdf'),
    path('configuracion/', views.configuracion_view, name='configuracion'),
    
]