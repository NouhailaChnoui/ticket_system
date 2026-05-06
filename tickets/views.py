from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.db.models import Q, Count
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.hashers import check_password
from .models import User, Ticket, Categorie, Commentaire, Notification, HistoriqueTicket
from .serializers import (
    UserSerializer, UserCreateSerializer, TicketSerializer,
    TicketListSerializer, CategorieSerializer, CommentaireSerializer,
    NotificationSerializer
)


def creer_notification(destinataire, ticket, type_notif, message):
    """Crée une notification et envoie un email."""
    Notification.objects.create(
        destinataire=destinataire, ticket=ticket, type_notif=type_notif, message=message
    )
    try:
        send_mail(
            subject=f"[TicketIT] {message}",
            message=f"Bonjour {destinataire.first_name},\n\n{message}\n\nTicket: #{ticket.id} - {ticket.titre}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[destinataire.email],
            fail_silently=True,
        )
    except Exception:
        pass


def creer_historique(ticket, auteur, action, ancien_statut=None, nouveau_statut=None):
    """Enregistre une action dans l'historique du ticket."""
    HistoriqueTicket.objects.create(
        ticket=ticket,
        auteur=auteur,
        action=action,
        ancien_statut=ancien_statut,
        nouveau_statut=nouveau_statut,
    )


# ─── AUTH ────────────────────────────────────────────────────────────────────


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")
        user = authenticate(username=username, password=password)
        if user:
            refresh = RefreshToken.for_user(user)
            return Response(
                {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                    "user": UserSerializer(user).data,
                }
            )
        return Response(
            {"error": "Identifiants incorrects."}, status=status.HTTP_401_UNAUTHORIZED
        )


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = UserCreateSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            refresh = RefreshToken.for_user(user)
            return Response(
                {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                    "user": UserSerializer(user).data,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ─── UTILISATEURS ────────────────────────────────────────────────────────────


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == "admin":
            return User.objects.all()
        return User.objects.filter(id=user.id)

    @action(detail=False, methods=["get"])
    def me(self, request):
        return Response(UserSerializer(request.user).data)

    @action(detail=False, methods=["get"])
    def techniciens(self, request):
        techniciens = User.objects.filter(role="technicien")
        return Response(UserSerializer(techniciens, many=True).data)

    @action(detail=False, methods=["patch"])
    def update_profile(self, request):
        user = request.user
        serializer = UserSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    @action(detail=False, methods=['post'])
    def change_password(self, request):
        user = request.user
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        
        if not check_password(old_password, user.password):
            return Response(
                {'error': 'Ancien mot de passe incorrect.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.set_password(new_password)
        user.save()
        return Response({'message': 'Mot de passe changé avec succès.'})

# ─── TICKETS ─────────────────────────────────────────────────────────────────


class TicketViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "list":
            return TicketListSerializer
        return TicketSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Ticket.objects.select_related('createur', 'technicien', 'categorie')

        if user.role == 'employe':
            qs = qs.filter(createur=user)

        elif user.role == 'technicien':
            qs = qs.filter(technicien=user)

        elif user.role == 'admin':
            qs = qs.all()

        # Filtres
        statut = self.request.query_params.get('statut')
        priorite = self.request.query_params.get('priorite')
        categorie = self.request.query_params.get('categorie')
        search = self.request.query_params.get('search')

        if statut:
            qs = qs.filter(statut=statut)
        if priorite:
            qs = qs.filter(priorite=priorite)
        if categorie:
            qs = qs.filter(categorie_id=categorie)
        if search:
            qs = qs.filter(
                Q(titre__icontains=search) | Q(description__icontains=search)
            )

        return qs.order_by('-created_at')  

    def perform_create(self, serializer):
        ticket = serializer.save(createur=self.request.user)
        creer_historique(ticket, self.request.user, "Ticket créé")
        # Notifier les admins et techniciens
        admins = User.objects.filter(role__in=["admin", "technicien"])
        for admin in admins:
            creer_notification(
                admin,
                ticket,
                "ticket_cree",
                f"Nouveau ticket créé: #{ticket.id} - {ticket.titre}",
            )

    def perform_update(self, serializer):
        ancien = self.get_object()
        ancien_statut = ancien.statut
        ticket = serializer.save()

        if ancien_statut != ticket.statut:
            creer_historique(
                ticket,
                self.request.user,
                f"Statut changé",
                ancien_statut=ancien_statut,
                nouveau_statut=ticket.statut,
            )
            creer_notification(
                ticket.createur,
                ticket,
                "statut_change",
                f"Statut du ticket #{ticket.id} changé: {ancien_statut} → {ticket.statut}",
            )
            if ticket.statut in ["resolu", "ferme"]:
                ticket.resolved_at = timezone.now()
                ticket.save(update_fields=["resolved_at"])

    @action(detail=True, methods=["post"])
    def assigner(self, request, pk=None):
        ticket = self.get_object()
        technicien_id = request.data.get("technicien_id")
        if not technicien_id:
            return Response({"error": "technicien_id requis."}, status=400)
        try:
            technicien = User.objects.get(id=technicien_id, role="technicien")
        except User.DoesNotExist:
            return Response({"error": "Technicien introuvable."}, status=404)

        ticket.technicien = technicien
        ticket.statut = "en_cours"
        ticket.save()
        creer_historique(ticket, request.user, f"Assigné à {technicien.username}")
        creer_notification(
            technicien,
            ticket,
            "ticket_assigne",
            f"Ticket #{ticket.id} vous a été assigné: {ticket.titre}",
        )
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=["post"])
    def fermer(self, request, pk=None):
        ticket = self.get_object()
        ancien_statut = ticket.statut
        ticket.fermer()
        creer_historique(ticket, request.user, "Ticket fermé", ancien_statut, "ferme")
        creer_notification(
            ticket.createur,
            ticket,
            "statut_change",
            f"Votre ticket #{ticket.id} a été fermé.",
        )
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=["post"])
    def commenter(self, request, pk=None):
        ticket = self.get_object()
        contenu = request.data.get("contenu")
        if not contenu:
            return Response({"error": "Le contenu est requis."}, status=400)
        commentaire = Commentaire.objects.create(
            ticket=ticket, auteur=request.user, contenu=contenu
        )
        # Notifier le créateur si ce n'est pas lui qui commente
        if ticket.createur != request.user:
            creer_notification(
                ticket.createur,
                ticket,
                "commentaire",
                f"Nouveau commentaire sur votre ticket #{ticket.id}",
            )
        return Response(CommentaireSerializer(commentaire).data, status=201)


# ─── CATÉGORIES ──────────────────────────────────────────────────────────────


class CategorieViewSet(viewsets.ModelViewSet):
    queryset = Categorie.objects.annotate(nb_tickets=Count("tickets"))
    serializer_class = CategorieSerializer
    permission_classes = [permissions.IsAuthenticated]


# ─── NOTIFICATIONS ───────────────────────────────────────────────────────────


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(destinataire=self.request.user)

    @action(detail=False, methods=["post"])
    def marquer_lues(self, request):
        Notification.objects.filter(destinataire=request.user, lu=False).update(lu=True)
        return Response({"message": "Toutes les notifications marquées comme lues."})

    @action(detail=True, methods=["post"])
    def marquer_lue(self, request, pk=None):
        notif = self.get_object()
        notif.lu = True
        notif.save()
        return Response({"message": "Notification marquée comme lue."})


# ─── STATISTIQUES (Admin) ─────────────────────────────────────────────────────


class StatistiquesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        tickets = Ticket.objects.all()
        stats = {
            "total_tickets": tickets.count(),
            "tickets_ouverts": tickets.filter(statut="ouvert").count(),
            "tickets_en_cours": tickets.filter(statut="en_cours").count(),
            "tickets_resolus": tickets.filter(statut="resolu").count(),
            "tickets_fermes": tickets.filter(statut="ferme").count(),
            "tickets_critiques": tickets.filter(priorite="critique").count(),
            "tickets_majeurs": tickets.filter(priorite="majeur").count(),
            "tickets_mineurs": tickets.filter(priorite="mineur").count(),
            "total_utilisateurs": User.objects.filter(role="employe").count(),
            "total_techniciens": User.objects.filter(role="technicien").count(),
            "tickets_par_categorie": list(
                Categorie.objects.annotate(nb=Count("tickets")).values("nom", "nb")
            ),
        }
        return Response(stats)
