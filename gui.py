import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import requests
import threading
import json
from datetime import datetime

# ─── Theme ───────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BACKEND = "http://127.0.0.1:5000"

# ─── Color palette ───────────────────────────
BG_DARK   = "#0f1117"
BG_CARD   = "#1a1d27"
BG_SIDEBAR= "#13161f"
ACCENT    = "#4f8ef7"
ACCENT2   = "#7c5cbf"
SUCCESS   = "#2ecc71"
DANGER    = "#e74c3c"
WARNING   = "#f39c12"
TEXT_MAIN = "#e8eaf0"
TEXT_DIM  = "#7a8099"
BORDER    = "#2a2d3e"


# Helper — safe API call
# Fonction utilitaire permettant d'envoyer des requêtes HTTP
# au backend Flask et de gérer les erreurs de connexion.
def api(method, path, **kwargs):
    try:
        resp = requests.request(method, BACKEND + path, timeout=15, **kwargs)
        resp.raise_for_status()
        # Génère une exception si le code HTTP est une erreur
        return resp.json(), None
    
    except requests.exceptions.ConnectionError:
        return None, "❌ Impossible de joindre le serveur Flask.\nAssurez-vous que app.py est en cours d'exécution."
    except requests.exceptions.HTTPError as e:
        try:
            detail = e.response.json().get("error", str(e))
        except Exception:
            detail = str(e)
        return None, detail
    except Exception as e:
        return None, str(e)



#  BookDialog — Add / Edit
class BookDialog(ctk.CTkToplevel):
    STATUTS = ["disponible", "emprunté", "réservé"]
    CATEGORIES = [
        "Roman", "Science", "Histoire", "Informatique",
        "Philosophie", "Poésie", "Biographie", "Art", "Autre"
    ]

    def __init__(self, parent, book=None, on_save=None):
        super().__init__(parent)
        self.on_save = on_save
        self.book = book
        self.title("Modifier le livre" if book else "Ajouter un livre")
        self.geometry("600x600")
        self.resizable(False, False)
        self.configure(fg_color=BG_CARD)
        self.grab_set()
        self._build()
        if book:
            self._populate(book)

    def _field(self, label, row):
        ctk.CTkLabel(self, text=label, font=("Segoe UI", 12), text_color=TEXT_DIM).grid(
            row=row, column=0, padx=30, pady=(10, 2), sticky="w")
        entry = ctk.CTkEntry(self, height=38, fg_color="#0f1117", border_color=BORDER,
                             text_color=TEXT_MAIN, font=("Segoe UI", 13))
        entry.grid(row=row + 1, column=0, padx=30, sticky="ew")
        return entry

    def _build(self):
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self, text="📖  " + ("Modifier" if self.book else "Nouveau Livre"),
                     font=("Segoe UI", 18, "bold"), text_color=TEXT_MAIN
                     ).grid(row=0, column=0, padx=30, pady=(24, 8), sticky="w")

        self.e_titre  = self._field("Titre *", 1)
        self.e_auteur = self._field("Auteur *", 3)

        # Categorie 
        ctk.CTkLabel(self, text="Catégorie *", font=("Segoe UI", 12),
                     text_color=TEXT_DIM).grid(row=5, column=0, padx=30, pady=(10, 2), sticky="w")
        self.cb_cat = ctk.CTkComboBox(self, values=self.CATEGORIES, height=38,
                                      fg_color="#0f1117", border_color=BORDER,
                                      text_color=TEXT_MAIN, font=("Segoe UI", 13))
        self.cb_cat.grid(row=6, column=0, padx=30, sticky="ew")

        self.e_annee  = self._field("Année de publication", 7)
        self.e_qte    = self._field("Quantité disponible", 9)

        # Statut 
        ctk.CTkLabel(self, text="Statut", font=("Segoe UI", 12),
                     text_color=TEXT_DIM).grid(row=11, column=0, padx=30, pady=(10, 2), sticky="w")
        self.cb_statut = ctk.CTkComboBox(self, values=self.STATUTS, height=38,
                                         fg_color="#0f1117", border_color=BORDER,
                                         text_color=TEXT_MAIN, font=("Segoe UI", 13))
        self.cb_statut.grid(row=12, column=0, padx=30, sticky="ew")

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=13, column=0, padx=30, pady=24, sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(btn_frame, text="Annuler", fg_color="#2a2d3e", hover_color="#3a3d4e",
                      text_color=TEXT_MAIN, command=self.destroy
                      ).grid(row=0, column=0, padx=(0, 8), sticky="ew")
        ctk.CTkButton(btn_frame, text="💾  Enregistrer", fg_color=ACCENT, hover_color="#3a7de8",
                      command=self._save
                      ).grid(row=0, column=1, padx=(8, 0), sticky="ew")

    def _populate(self, b):
        self.e_titre.insert(0, b.get("titre", ""))
        self.e_auteur.insert(0, b.get("auteur", ""))
        self.cb_cat.set(b.get("categorie", self.CATEGORIES[0]))
        self.e_annee.insert(0, str(b.get("annee_publication") or ""))
        self.e_qte.insert(0, str(b.get("quantite_disponible", 1)))
        self.cb_statut.set(b.get("statut", "disponible"))

    def _save(self):
        payload = {
            "titre":   self.e_titre.get().strip(),
            "auteur":  self.e_auteur.get().strip(),
            "categorie": self.cb_cat.get().strip(),
            "annee_publication": int(self.e_annee.get()) if self.e_annee.get().strip().isdigit() else None,
            "quantite_disponible": int(self.e_qte.get()) if self.e_qte.get().strip().isdigit() else 1,
            "statut": self.cb_statut.get(),
        }
        if not payload["titre"] or not payload["auteur"] or not payload["categorie"]:
            messagebox.showerror("Erreur", "Titre, auteur et catégorie sont obligatoires.", parent=self)
            return

        if self.book:
            data, err = api("PUT", f"/books/{self.book['id_livre']}", json=payload)
        else:
            data, err = api("POST", "/books", json=payload)

        if err:
            messagebox.showerror("Erreur", err, parent=self)
        else:
            if self.on_save:
                self.on_save()
            self.destroy()



#  BooksPage
class BooksPage(ctk.CTkFrame):
    COLS = ["ID", "Titre", "Auteur", "Catégorie", "Année", "Qté", "Statut"]
    WIDTHS = [50, 220, 160, 120, 60, 50, 100]

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.books = []
        self.selected_id = None
        self._build()
        self.load_books()

    def _build(self):
        # ── Top bar ──
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=24, pady=(20, 12))

        ctk.CTkLabel(top, text="📚  Gestion des Livres",
                     font=("Segoe UI", 22, "bold"), text_color=TEXT_MAIN
                     ).pack(side="left")

        # Search
        search_frame = ctk.CTkFrame(top, fg_color=BG_CARD, corner_radius=10)
        search_frame.pack(side="right", padx=(0, 0))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.load_books())
        ctk.CTkEntry(search_frame, textvariable=self.search_var, width=300, height=36,
                     placeholder_text="Rechercher...", fg_color="transparent",
                     border_width=0, text_color=TEXT_MAIN, font=("Segoe UI", 13)
                     ).pack(padx=10, pady=4)

        # ── Action buttons ──
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=24, pady=(0, 12))

        def btn(text, color, hover, cmd):
            return ctk.CTkButton(btn_row, text=text, fg_color=color, hover_color=hover,
                                 height=36, font=("Segoe UI", 13), command=cmd)

        btn("➕  Ajouter",   ACCENT,   "#3a7de8", self.add_book).pack(side="left", padx=(0, 8))
        btn("✏️  Modifier",  ACCENT2,  "#6a4caf", self.edit_book).pack(side="left", padx=(0, 8))
        btn("🗑  Supprimer", DANGER,   "#c0392b", self.delete_book).pack(side="left", padx=(0, 8))
        btn("🔄  Actualiser","#2a2d3e","#3a3d4e", self.load_books).pack(side="right")

        # ── Table ──
        table_frame = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=12)
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        # Header row
        header = ctk.CTkFrame(table_frame, fg_color="#1e2235", corner_radius=8)
        header.pack(fill="x", padx=10, pady=(10, 4))
        for i, (col, w) in enumerate(zip(self.COLS, self.WIDTHS)):
            ctk.CTkLabel(header, text=col, width=w, font=("Segoe UI", 12, "bold"),
                         text_color=ACCENT, anchor="w"
                         ).grid(row=0, column=i, padx=6, pady=8, sticky="w")

        # Scrollable list area
        self.scroll = ctk.CTkScrollableFrame(table_frame, fg_color="transparent", corner_radius=0)
        self.scroll.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Status bar
        self.status_lbl = ctk.CTkLabel(self, text="", font=("Segoe UI", 11), text_color=TEXT_DIM)
        self.status_lbl.pack(pady=(0, 8))

    def _statut_color(self, statut):
        if statut == "disponible": return SUCCESS
        if statut == "emprunté":   return DANGER
        return WARNING

    def load_books(self):
        q = self.search_var.get().strip()
        path = f"/books?q={q}" if q else "/books"
        data, err = api("GET", path)
        if err:
            self.status_lbl.configure(text=err, text_color=DANGER)
            return
        self.books = data
        self._render_rows()
        self.status_lbl.configure(text=f"{len(data)} livre(s) trouvé(s)", text_color=TEXT_DIM)

    def _render_rows(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        self.row_frames = {}

        for idx, b in enumerate(self.books):
            bg = BG_CARD if idx % 2 == 0 else "#1e2235"
            row = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=6, cursor="hand2")
            row.pack(fill="x", pady=1)
            row.bind("<Button-1>", lambda e, bid=b["id_livre"]: self._select(bid))
            self.row_frames[b["id_livre"]] = row

            vals = [
                str(b["id_livre"]), b["titre"], b["auteur"],
                b["categorie"], str(b.get("annee_publication") or "—"),
                str(b["quantite_disponible"]), b["statut"]
            ]
            for i, (v, w) in enumerate(zip(vals, self.WIDTHS)):
                color = self._statut_color(v) if i == 6 else TEXT_MAIN
                lbl = ctk.CTkLabel(row, text=v, width=w, font=("Segoe UI", 12),
                                   text_color=color, anchor="w")
                lbl.grid(row=0, column=i, padx=6, pady=6, sticky="w")
                lbl.bind("<Button-1>", lambda e, bid=b["id_livre"]: self._select(bid))

    def _select(self, book_id):
        self.selected_id = book_id
        for bid, frame in self.row_frames.items():
            frame.configure(fg_color=ACCENT if bid == book_id else
                            (BG_CARD if list(self.row_frames.keys()).index(bid) % 2 == 0 else "#1e2235"))

    def _get_selected_book(self):
        if self.selected_id is None:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un livre dans la liste.")
            return None
        return next((b for b in self.books if b["id_livre"] == self.selected_id), None)

    def add_book(self):
        BookDialog(self, on_save=self.load_books)

    def edit_book(self):
        book = self._get_selected_book()
        if book:
            BookDialog(self, book=book, on_save=self.load_books)

    def delete_book(self):
        book = self._get_selected_book()
        if not book:
            return
        if messagebox.askyesno("Confirmer", f"Supprimer «{book['titre']}» ?"):
            _, err = api("DELETE", f"/books/{book['id_livre']}")
            if err:
                messagebox.showerror("Erreur", err)
            else:
                self.selected_id = None
                self.load_books()


#  ChatPage
class ChatPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.history = []
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="🤖  BiblioBot — Assistant IA",
                     font=("Segoe UI", 22, "bold"), text_color=TEXT_MAIN
                     ).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(self, text="Posez n'importe quelle question sur le catalogue de la bibliothèque.",
                     font=("Segoe UI", 13), text_color=TEXT_DIM
                     ).pack(padx=24, pady=(0, 12), anchor="w")

        

        # Chat display area
        self.chat_frame = ctk.CTkScrollableFrame(self, fg_color=BG_CARD, corner_radius=12)
        self.chat_frame.pack(fill="both", expand=True, padx=24, pady=(0, 12))

        self._add_bot_message(
            "👋 Bonjour ! Je suis **BiblioBot**, votre assistant bibliothèque.\n\n"
            "Je peux vous aider à :\n"
            "• Vérifier si un livre est disponible\n"
            "• Trouver des livres d'un auteur\n"
            "• Obtenir des recommandations\n"
            "• Chercher un livre par ID\n\n"
            "Que puis-je faire pour vous ?"
        )

        # Quick question suggestions
        sugg_frame = ctk.CTkFrame(self, fg_color="transparent")
        sugg_frame.pack(fill="x", padx=24, pady=(0, 8))

        suggestions = [
            "Livres de Victor Hugo ?",
            "Recommande un roman",
            "Livres disponibles en informatique",
        ]
        for s in suggestions:
            ctk.CTkButton(sugg_frame, text=s, height=30, font=("Segoe UI", 11),
                          fg_color="#1e2235", hover_color="#2a2d3e", text_color=TEXT_DIM,
                          corner_radius=20, command=lambda t=s: self._quick_send(t)
                          ).pack(side="left", padx=(0, 8))

        # Input row
        input_row = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=12)
        input_row.pack(fill="x", padx=24, pady=(0, 20))
        input_row.grid_columnconfigure(0, weight=1)

        self.input_entry = ctk.CTkEntry(
            input_row, height=46, placeholder_text="Écrivez votre question ici…",
            fg_color="transparent", border_width=0, text_color=TEXT_MAIN,
            font=("Segoe UI", 14)
        )
        self.input_entry.grid(row=0, column=0, padx=(16, 8), pady=8, sticky="ew")
        self.input_entry.bind("<Return>", lambda e: self.send_message())

        self.send_btn = ctk.CTkButton(
            input_row, text="Envoyer ➤", width=110, height=38,
            fg_color=ACCENT, hover_color="#3a7de8", font=("Segoe UI", 13, "bold"),
            command=self.send_message
        )
        self.send_btn.grid(row=0, column=1, padx=(0, 10), pady=8)

    # ── Message bubbles ──────────────────────────
    def _add_user_message(self, text):
        frame = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        frame.pack(fill="x", pady=4)
        bubble = ctk.CTkFrame(frame, fg_color=ACCENT, corner_radius=16)
        bubble.pack(side="right", padx=(80, 8))
        ctk.CTkLabel(bubble, text=text, font=("Segoe UI", 13), text_color="white",
                     wraplength=420, justify="left", anchor="w"
                     ).pack(padx=14, pady=10)

    def _add_bot_message(self, text):
        frame = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        frame.pack(fill="x", pady=4)
        inner = ctk.CTkFrame(frame, fg_color="transparent")
        inner.pack(side="left", padx=(8, 80), fill="x")

        avatar = ctk.CTkLabel(inner, text="🤖", font=("Segoe UI", 20))
        avatar.pack(side="left", anchor="n", padx=(0, 8), pady=4)

        bubble = ctk.CTkFrame(inner, fg_color="#1e2235", corner_radius=16)
        bubble.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(bubble, text=text, font=("Segoe UI", 13), text_color=TEXT_MAIN,
                     wraplength=440, justify="left", anchor="w"
                     ).pack(padx=14, pady=10)

    def _add_typing_indicator(self):
        frame = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        frame.pack(fill="x", pady=4)
        frame._is_typing = True
        inner = ctk.CTkFrame(frame, fg_color="transparent")
        inner.pack(side="left", padx=(8, 80))
        ctk.CTkLabel(inner, text="🤖", font=("Segoe UI", 20)).pack(side="left", anchor="n", padx=(0, 8))
        bubble = ctk.CTkFrame(inner, fg_color="#1e2235", corner_radius=16)
        bubble.pack(side="left")
        ctk.CTkLabel(bubble, text="⏳  BiblioBot est en train d'écrire…",
                     font=("Segoe UI", 12, "italic"), text_color=TEXT_DIM
                     ).pack(padx=14, pady=10)
        self.chat_frame._parent_canvas.yview_moveto(1.0)
        return frame

    def _scroll_bottom(self):
        self.chat_frame._parent_canvas.yview_moveto(1.0)

    # ── Sending ──────────────────────────────────
    def _quick_send(self, text):
        self.input_entry.delete(0, "end")
        self.input_entry.insert(0, text)
        self.send_message()

    def send_message(self):
        msg = self.input_entry.get().strip()
        if not msg:
            return
        self.input_entry.delete(0, "end")
        self.send_btn.configure(state="disabled")
        self._add_user_message(msg)
        typing = self._add_typing_indicator()
        self._scroll_bottom()

        def worker():
            data, err = api("POST", "/chat", json={"message": msg})
            self.after(0, lambda: self._handle_response(data, err, typing))

        threading.Thread(target=worker, daemon=True).start()

    def _handle_response(self, data, err, typing_frame):
        typing_frame.destroy()
        if err:
            self._add_bot_message(f"❌ {err}")
        else:
            self._add_bot_message(data.get("reply", "…"))
        self.send_btn.configure(state="normal")
        self._scroll_bottom()



#  StatsPage
class StatsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="📊  Statistiques de la Bibliothèque",
                     font=("Segoe UI", 22, "bold"), text_color=TEXT_MAIN
                     ).pack(padx=24, pady=(20, 16), anchor="w")

        self.cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.cards_frame.pack(fill="x", padx=24, pady=(0, 20))

        self.detail_frame = ctk.CTkScrollableFrame(self, fg_color=BG_CARD, corner_radius=12)
        self.detail_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self.refresh()

    def refresh(self):
        data, err = api("GET", "/books")
        if err or data is None:
            return

        total = len(data)
        available = sum(1 for b in data if b["statut"] == "disponible")
        borrowed   = sum(1 for b in data if b["statut"] == "emprunté")
        reserved   = sum(1 for b in data if b["statut"] == "réservé")

        for w in self.cards_frame.winfo_children():
            w.destroy()

        stats = [
            ("📚 Total livres",    str(total),     ACCENT),
            ("✅ Disponibles",     str(available), SUCCESS),
            ("📤 Empruntés",       str(borrowed),  DANGER),
            ("🔖 Réservés",        str(reserved),  WARNING),
        ]
        for label, value, color in stats:
            card = ctk.CTkFrame(self.cards_frame, fg_color=BG_CARD, corner_radius=12, width=140, height=90)
            card.pack(side="left", padx=(0, 12), ipadx=10, ipady=10)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=value, font=("Segoe UI", 32, "bold"), text_color=color).pack(pady=(10, 0))
            ctk.CTkLabel(card, text=label, font=("Segoe UI", 11),  text_color=TEXT_DIM).pack()

        # Category breakdown
        for w in self.detail_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.detail_frame, text="Répartition par catégorie",
                     font=("Segoe UI", 14, "bold"), text_color=TEXT_MAIN
                     ).pack(anchor="w", padx=16, pady=(12, 8))

        cats = {}
        for b in data:
            cats[b["categorie"]] = cats.get(b["categorie"], 0) + 1

        for cat, cnt in sorted(cats.items(), key=lambda x: -x[1]):
            row = ctk.CTkFrame(self.detail_frame, fg_color="#1e2235", corner_radius=8)
            row.pack(fill="x", padx=12, pady=3)
            ctk.CTkLabel(row, text=cat,  font=("Segoe UI", 12), text_color=TEXT_MAIN, width=180, anchor="w").pack(side="left", padx=12, pady=6)
            ctk.CTkLabel(row, text=f"{cnt} livre(s)", font=("Segoe UI", 12), text_color=ACCENT).pack(side="right", padx=12)


#  Main Application Window
class App(ctk.CTk):
    NAV_ITEMS = [
        ("📚  Livres",         "books"),
        ("🤖  BiblioBot",      "chat"),
        ("📊  Statistiques",   "stats"),
    ]

    def __init__(self):
        super().__init__()
        self.title("Bibliothèque Intelligente — iTeam University")
        self.geometry("1200x720")
        self.minsize(900, 600)
        self.configure(fg_color=BG_DARK)
        self._build()
        self.show_page("books")

    def _build(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ── Sidebar ──────────────────────────────
        sidebar = ctk.CTkFrame(self, fg_color=BG_SIDEBAR, width=220, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        # Logo area
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=16, pady=(24, 8))
        ctk.CTkLabel(logo_frame, text="📖", font=("Segoe UI", 36)).pack()
        ctk.CTkLabel(logo_frame, text="Bibliothèque\nIntelligente",
                     font=("Segoe UI", 15, "bold"), text_color=TEXT_MAIN,
                     justify="center").pack(pady=(4, 0))
        ctk.CTkLabel(logo_frame, text="iTeam University • 2025–2026",
                     font=("Segoe UI", 9), text_color=TEXT_DIM).pack()

        ctk.CTkFrame(sidebar, height=1, fg_color=BORDER).pack(fill="x", padx=16, pady=16)

        # Nav buttons
        self.nav_btns = {}
        for label, key in self.NAV_ITEMS:
            btn = ctk.CTkButton(
                sidebar, text=label, height=44, anchor="w",
                font=("Segoe UI", 13), corner_radius=10,
                fg_color="transparent", hover_color="#1e2235",
                text_color=TEXT_DIM,
                command=lambda k=key: self.show_page(k)
            )
            btn.pack(fill="x", padx=12, pady=2)
            self.nav_btns[key] = btn

        # Bottom info
        ctk.CTkFrame(sidebar, height=1, fg_color=BORDER).pack(fill="x", padx=16, pady=16, side="bottom")
        ctk.CTkLabel(sidebar, text="Flask + SQLite + Gemini",
                     font=("Segoe UI", 10), text_color=TEXT_DIM
                     ).pack(side="bottom", pady=(0, 16))

        # ── Content area ────────────────────────
        self.content = ctk.CTkFrame(self, fg_color=BG_DARK, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.pages = {
            "books": BooksPage(self.content),
            "chat":  ChatPage(self.content),
            "stats": StatsPage(self.content),
        }
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

    def show_page(self, key):
        for k, btn in self.nav_btns.items():
            if k == key:
                btn.configure(fg_color=ACCENT, text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=TEXT_DIM)

        self.pages[key].tkraise()
        if key == "stats":
            self.pages["stats"].refresh()


# Entry point
if __name__ == "__main__":
    App().mainloop()