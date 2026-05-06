from rest_framework import serializers
from .models import User, Ticket, Categorie, Commentaire, Notification, HistoriqueTicket

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "telephone",
            "departement",
            "avatar",
            "created_at",
        ]
        read_only_fields = ["created_at"]


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "password",
            "password_confirm",
            "first_name",
            "last_name",
            "role",
            "telephone",
            "departement",
        ]

    def validate(self, data):
        if data["password"] != data.pop("password_confirm"):
            raise serializers.ValidationError("Les mots de passe ne correspondent pas.")
        return data

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class CategorieSerializer(serializers.ModelSerializer):
    tickets_count = serializers.SerializerMethodField()

    class Meta:
        model = Categorie
        fields = ["id", "nom", "description", "tickets_count", "created_at"]

    def get_tickets_count(self, obj):
        return obj.tickets.count()


class CommentaireSerializer(serializers.ModelSerializer):
    auteur = UserSerializer(read_only=True)

    class Meta:
        model = Commentaire
        fields = ["id", "ticket", "auteur", "contenu", "created_at"]
        read_only_fields = ["auteur", "created_at"]


class HistoriqueSerializer(serializers.ModelSerializer):
    auteur = UserSerializer(read_only=True)

    class Meta:
        model = HistoriqueTicket
        fields = [
            "id",
            "auteur",
            "action",
            "ancien_statut",
            "nouveau_statut",
            "created_at",
        ]


class TicketSerializer(serializers.ModelSerializer):
    createur = UserSerializer(read_only=True)
    technicien = UserSerializer(read_only=True)
    technicien_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role="technicien"),
        source="technicien",
        write_only=True,
        required=False,
        allow_null=True,
    )
    categorie = CategorieSerializer(read_only=True)
    categorie_id = serializers.PrimaryKeyRelatedField(
        queryset=Categorie.objects.all(),
        source="categorie",
        write_only=True,
        required=False,
        allow_null=True,
    )
    commentaires = CommentaireSerializer(many=True, read_only=True)
    historique = HistoriqueSerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = [
            "id",
            "titre",
            "description",
            "priorite",
            "statut",
            "categorie",
            "categorie_id",
            "createur",
            "technicien",
            "technicien_id",
            "fichier_joint",
            "created_at",
            "updated_at",
            "resolved_at",
            "commentaires",
            "historique",
        ]
        read_only_fields = ["createur", "created_at", "updated_at", "resolved_at"]


class TicketListSerializer(serializers.ModelSerializer):
    createur_nom = serializers.SerializerMethodField()
    technicien_nom = serializers.SerializerMethodField()
    categorie_nom = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = [
            "id",
            "titre",
            "priorite",
            "statut",
            "createur_nom",
            "technicien_nom",
            "categorie_nom",
            "created_at",
            "updated_at",
        ]

    def get_createur_nom(self, obj):
        return (
            f"{obj.createur.first_name} {obj.createur.last_name}".strip()
            or obj.createur.username
        )

    def get_technicien_nom(self, obj):
        if obj.technicien:
            return (
                f"{obj.technicien.first_name} {obj.technicien.last_name}".strip()
                or obj.technicien.username
            )
        return None

    def get_categorie_nom(self, obj):
        return obj.categorie.nom if obj.categorie else None


class NotificationSerializer(serializers.ModelSerializer):
    ticket_titre = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            "id",
            "ticket",
            "ticket_titre",
            "type_notif",
            "message",
            "lu",
            "created_at",
        ]

    def get_ticket_titre(self, obj):
        return obj.ticket.titre
