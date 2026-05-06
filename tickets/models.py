from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    ROLE_CHOICES = [
        ("admin", "Administrateur"),
        ("technicien", "Technicien IT"),
        ("employe", "Employé"),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="employe")
    telephone = models.CharField(max_length=20, blank=True, null=True)
    departement = models.CharField(max_length=100, blank=True, null=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "users"

    def __str__(self):
        return f"{self.username} ({self.role})"


class Categorie(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "categories"

    def __str__(self):
        return self.nom


class Ticket(models.Model):
    PRIORITE_CHOICES = [
        ("critique", "Critique"),
        ("majeur", "Majeur"),
        ("mineur", "Mineur"),
    ]
    STATUT_CHOICES = [
        ("ouvert", "Ouvert"),
        ("en_cours", "En Cours"),
        ("resolu", "Résolu"),
        ("ferme", "Fermé"),
    ]

    titre = models.CharField(max_length=200)
    description = models.TextField()
    priorite = models.CharField(
        max_length=20, choices=PRIORITE_CHOICES, default="mineur"
    )
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default="ouvert")
    categorie = models.ForeignKey(
        Categorie, on_delete=models.SET_NULL, null=True, related_name="tickets"
    )
    createur = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="tickets_crees"
    )
    technicien = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets_assignes",
    )
    fichier_joint = models.FileField(
        upload_to="tickets/fichiers/", blank=True, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "tickets"
        ordering = ["-created_at"]

    def __str__(self):
        return f"#{self.id} - {self.titre} [{self.statut}]"

    def fermer(self):
        self.statut = "ferme"
        self.resolved_at = timezone.now()
        self.save()


class Commentaire(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="commentaires"
    )
    auteur = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="commentaires"
    )
    contenu = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "commentaires"
        ordering = ["created_at"]

    def __str__(self):
        return f"Commentaire de {self.auteur.username} sur ticket #{self.ticket.id}"


class Notification(models.Model):
    TYPE_CHOICES = [
        ("ticket_cree", "Ticket Créé"),
        ("ticket_assigne", "Ticket Assigné"),
        ("statut_change", "Statut Changé"),
        ("commentaire", "Nouveau Commentaire"),
    ]
    destinataire = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="notifications"
    )
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="notifications"
    )
    type_notif = models.CharField(max_length=30, choices=TYPE_CHOICES)
    message = models.TextField()
    lu = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Notification [{self.type_notif}] pour {self.destinataire.username}"


class HistoriqueTicket(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="historique"
    )
    auteur = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=200)
    ancien_statut = models.CharField(max_length=20, blank=True, null=True)
    nouveau_statut = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "historique_tickets"
        ordering = ["created_at"]

    def __str__(self):
        return f"Historique ticket #{self.ticket.id}: {self.action}"
