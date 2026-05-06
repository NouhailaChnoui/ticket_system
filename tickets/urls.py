from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import views
router = DefaultRouter()
router.register(r"users", views.UserViewSet, basename="user")
router.register(r"tickets", views.TicketViewSet, basename="ticket")
router.register(r"categories", views.CategorieViewSet, basename="categorie")
router.register(r"notifications", views.NotificationViewSet, basename="notification")

urlpatterns = [
    path("", include(router.urls)),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/register/", views.RegisterView.as_view(), name="register"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("statistiques/", views.StatistiquesView.as_view(), name="statistiques"),
]
