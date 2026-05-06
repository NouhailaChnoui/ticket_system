// ============================================================
// TYPES TypeScript - Système de Gestion des Tickets IT
// ============================================================

// ─── TYPES DE BASE ───────────────────────────────────────────
export type Role = 'admin' | 'technicien' | 'employe';
export type Priorite = 'critique' | 'majeur' | 'mineur';
export type Statut = 'ouvert' | 'en_cours' | 'resolu' | 'ferme';
export type TypeNotification = 'ticket_cree' | 'ticket_assigne' | 'statut_change' | 'commentaire';

export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: Role;
  telephone?: string;
  departement?: string;
  avatar?: string;
  created_at: string;
}

export interface Categorie {
  id: number;
  nom: string;
  description?: string;
  tickets_count: number;
  created_at: string;
}

export interface Commentaire {
  id: number;
  ticket: number;
  auteur: User;
  contenu: string;
  created_at: string;
}

export interface HistoriqueEntry {
  id: number;
  auteur: User;
  action: string;
  ancien_statut?: Statut;
  nouveau_statut?: Statut;
  created_at: string;
}

export interface Ticket {
  id: number;
  titre: string;
  description: string;
  priorite: Priorite;
  statut: Statut;
  categorie?: Categorie;
  createur: User;
  technicien?: User;
  fichier_joint?: string;
  created_at: string;
  updated_at: string;
  resolved_at?: string;
  commentaires: Commentaire[];
  historique: HistoriqueEntry[];
}

export interface TicketListItem {
  id: number;
  titre: string;
  priorite: Priorite;
  statut: Statut;
  createur_nom: string;
  technicien_nom?: string;
  categorie_nom?: string;
  created_at: string;
  updated_at: string;
}

export interface Notification {
  id: number;
  ticket: number;
  ticket_titre: string;
  type_notif: TypeNotification;
  message: string;
  lu: boolean;
  created_at: string;
}

export interface Statistiques {
  total_tickets: number;
  tickets_ouverts: number;
  tickets_en_cours: number;
  tickets_resolus: number;
  tickets_fermes: number;
  tickets_critiques: number;
  tickets_majeurs: number;
  tickets_mineurs: number;
  total_utilisateurs: number;
  total_techniciens: number;
  tickets_par_categorie: { nom: string; nb: number }[];
}

// ─── DTOs (Data Transfer Objects) ────────────────────────────
export interface LoginDto {
  username: string;
  password: string;
}

export interface RegisterDto {
  username: string;
  email: string;
  password: string;
  password_confirm: string;
  first_name: string;
  last_name: string;
  role: Role;
  telephone?: string;
  departement?: string;
}

export interface CreateTicketDto {
  titre: string;
  description: string;
  priorite: Priorite;
  categorie_id?: number;
  fichier_joint?: File;
}

export interface UpdateTicketDto {
  titre?: string;
  description?: string;
  priorite?: Priorite;
  statut?: Statut;
  categorie_id?: number;
  technicien_id?: number;
}

export interface TicketFilters {
  statut?: Statut;
  priorite?: Priorite;
  categorie?: number;
  search?: string;
  page?: number;
}

// ─── API RESPONSE ─────────────────────────────────────────────
export interface ApiResponse<T> {
  data: T;
  status: number;
}

export interface PaginatedResponse<T> {
  count: number;
  next?: string;
  previous?: string;
  results: T[];
}

export interface AuthResponse {
  access: string;
  refresh: string;
  user: User;
}
