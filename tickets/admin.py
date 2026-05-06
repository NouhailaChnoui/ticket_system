from django.contrib import admin
from .models import User, Ticket, Categorie, Commentaire, Notification, HistoriqueTicket

admin.site.register(User)
admin.site.register(Ticket)
admin.site.register(Categorie)
admin.site.register(Commentaire)
admin.site.register(Notification)
admin.site.register(HistoriqueTicket)