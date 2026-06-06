from dotenv import load_dotenv
import os
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
import google.generativeai as genai

# Chargement variables .env
load_dotenv()

# ─────────────────────────────────────────────
# App Setup
# ─────────────────────────────────────────────
app = Flask(__name__)
CORS(app)

DATABASE = os.path.join(os.path.dirname(__file__), "library.db")

# ─────────────────────────────────────────────
# Gemini Configuration
# ─────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY introuvable dans le fichier .env"
    )

genai.configure(api_key=GEMINI_API_KEY)

try:
    gemini_model = genai.GenerativeModel("gemini-2.5-flash")
    print("✅ Gemini 2.5 Flash initialisé")
except Exception as e:
    print("❌ Erreur Gemini :", e)
    gemini_model = None


# Database Helpers
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    # Création de la table livres
    conn.execute("""
        CREATE TABLE IF NOT EXISTS livres (
            id_livre INTEGER PRIMARY KEY AUTOINCREMENT,
            titre TEXT NOT NULL,
            auteur TEXT NOT NULL,
            categorie TEXT NOT NULL,
            annee_publication INTEGER,
            quantite_disponible INTEGER DEFAULT 1,
            statut TEXT DEFAULT 'disponible'
        )
    """)

    # Compter le nombre de livres dans la table
    count = conn.execute(
        "SELECT COUNT(*) FROM livres"
    ).fetchone()[0]

    # Liste des livres à insérer automatiquement
    if count == 0:
        sample_books = [
            ("Le Petit Prince", "Antoine de Saint-Exupéry",
             "Roman", 1943, 3, "disponible"),

            ("Les Misérables", "Victor Hugo",
             "Roman", 1862, 0, "emprunté"),

            ("Notre-Dame de Paris", "Victor Hugo",
             "Roman", 1831, 2, "disponible"),

            ("Les Contemplations", "Victor Hugo",
             "Poésie", 1856, 1, "disponible"),

            ("Orgueil et Préjugés", "Jane Austen",
             "Roman", 1813, 4, "disponible"),

            ("Jane Eyre", "Charlotte Brontë",
             "Roman", 1847, 2, "disponible"),

            ("Le Rouge et le Noir", "Stendhal",
             "Roman", 1830, 0, "emprunté"),

            ("L'Étranger", "Albert Camus",
             "Philosophie", 1942, 3, "disponible"),

            ("Python pour les nuls",
             "John Paul Mueller",
             "Informatique", 2019, 5, "disponible"),

            ("Clean Code",
             "Robert C. Martin",
             "Informatique", 2008, 2, "disponible")
        ]

        # Insertion multiple des livres
        conn.executemany(
            """
            INSERT INTO livres
            (
                titre,
                auteur,
                categorie,
                annee_publication,
                quantite_disponible,
                statut
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            sample_books
        )

    conn.commit() #SAVE MODIFICATIONS
    conn.close()


def book_to_dict(row):
    # Convertit une ligne SQLite en dictionnaire Python
    return dict(row)


# Création automatique de la base
init_db()



#  Book CRUD Endpoints

@app.route("/books", methods=["GET"])
def list_books():
    """Return all books, optionally filtered by ?q=search_term."""
    # Récupérer le paramètre de recherche (?q=...)    
    q = request.args.get("q", "").strip()
    conn = get_db()
    if q:
        # Recherche par titre, auteur ou ID
        rows = conn.execute(
            """SELECT * FROM livres
               WHERE titre  LIKE ? OR auteur LIKE ? OR id_livre = ?
               ORDER BY titre""",
            (f"%{q}%", f"%{q}%", q if q.isdigit() else -1),
        ).fetchall()
    else:
        # Retourner tous les livres
        rows = conn.execute("""SELECT * FROM livres ORDER BY id_livre ASC, titre ASC""").fetchall()
    conn.close()
    # Retourner la liste au format JSON
    return jsonify([book_to_dict(r) for r in rows])


@app.route("/books/<int:book_id>", methods=["GET"])
def get_book(book_id):
    conn = get_db()
    # Recherche du livre par son ID
    row = conn.execute("SELECT * FROM livres WHERE id_livre = ?", (book_id,)).fetchone()
    conn.close()

    # Vérifier si le livre existe    
    if row is None:
        return jsonify({"error": "Livre non trouvé"}), 404
    return jsonify(book_to_dict(row))


@app.route("/books", methods=["POST"])
def add_book():
    # Récupération des données JSON envoyées par le client
    data = request.get_json()
    current_year = datetime.now().year
    annee = data.get("annee_publication")

    # Vérification que l'année n'est pas future
    if annee is not None:
        try:
            if int(annee) > current_year:
                return jsonify({
                    "error": f"Année invalide : max autorisé = {current_year}"
                }), 400
        except ValueError:
            return jsonify({
                "error": "Année invalide"
            }), 400
    
    # Vérification des champs obligatoires
    required = ["titre", "auteur", "categorie"]
    if not all(data.get(k) for k in required):
        return jsonify({"error": "Champs requis : titre, auteur, categorie"}), 400

    conn = get_db()

    # Insertion du nouveau livre
    cursor = conn.execute(
        """INSERT INTO livres (titre, auteur, categorie, annee_publication, quantite_disponible, statut)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            data["titre"],
            data["auteur"],
            data["categorie"],
            data.get("annee_publication"),
            data.get("quantite_disponible", 1),
            data.get("statut", "disponible"),
        ),
    )
    conn.commit()
    # ID du livre ajouté
    new_id = cursor.lastrowid

    # Récupération du livre créé
    row = conn.execute("SELECT * FROM livres WHERE id_livre = ?", (new_id,)).fetchone()
    conn.close()
    return jsonify(book_to_dict(row)), 201


@app.route("/books/<int:book_id>", methods=["PUT"])
def update_book(book_id):
    conn = get_db()
    # Vérifier si le livre existe    
    row = conn.execute("SELECT * FROM livres WHERE id_livre = ?", (book_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Livre non trouvé"}), 404
    
    # Récupération des données envoyées par le client
    data = request.get_json()
    current_year = datetime.now().year

    # Validation de l'année de publication
    if "annee_publication" in data:
        try:
            if int(data["annee_publication"]) > current_year:
                return jsonify({
                    "error": f"Année invalide : max = {current_year}"
                }), 400
        except ValueError:
            return jsonify({
                "error": "Année invalide"
            }), 400

    # Liste des champs pouvant être modifiés
    fields = ["titre", "auteur", "categorie", "annee_publication", "quantite_disponible", "statut"]

    # Construction dynamique des champs à mettre à jour
    updates = {f: data[f] for f in fields if f in data}
 
    # Vérifier qu'au moins un champ a été envoyé
    if not updates:
        conn.close()
        return jsonify({"error": "Aucun champ à mettre à jour"}), 400

    # Génération de la clause SET de la requête SQL
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    # Valeurs à injecter dans la requête SQL
    values = list(updates.values()) + [book_id]
    # Mise à jour du livre
    conn.execute(f"UPDATE livres SET {set_clause} WHERE id_livre = ?", values)
    conn.commit()
    # Récupération du livre mis à jour
    row = conn.execute("SELECT * FROM livres WHERE id_livre = ?", (book_id,)).fetchone()
    conn.close()
    return jsonify(book_to_dict(row))


@app.route("/books/<int:book_id>", methods=["DELETE"])
def delete_book(book_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM livres WHERE id_livre = ?", (book_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Livre non trouvé"}), 404
    conn.execute("DELETE FROM livres WHERE id_livre = ?", (book_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Livre {book_id} supprimé avec succès"})


#  Chatbot Endpoint (Gemini + DB context)
@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True)

# Vérifier que des données ont été envoyées
    if not data:
        return jsonify({
            "error": "Aucune donnée reçue"
        }), 400

    user_message = data.get("message", "").strip()

# Vérification que le message n'est pas vide
    if not user_message:
        return jsonify({
            "error": "Message vide"
        }), 400

    conn = get_db()

#recherche par ID
    if user_message.isdigit():

        books = conn.execute(
            """
            SELECT *
            FROM livres
            WHERE id_livre = ?
            """,
            (int(user_message),)
        ).fetchall()

    else:

        #recherche textuelle
        books = conn.execute(
            """
            SELECT *
            FROM livres
            WHERE titre LIKE ?
               OR auteur LIKE ?
               OR categorie LIKE ?
            ORDER BY id_livre ASC, titre ASC
            LIMIT 10
            """,
            (
                f"%{user_message}%",
                f"%{user_message}%",
                f"%{user_message}%"
            )
        ).fetchall()

        if not books:
            books = conn.execute(
                """
                SELECT *
                FROM livres
                ORDER BY id_livre ASC, titre ASC
                LIMIT 20
                """
            ).fetchall()

    conn.close()

    #Construction du contexte envoyé à Gemini
    books_context = "\n".join(
        f"- ID:{b['id_livre']} | "
        f"Titre:{b['titre']} | "
        f"Auteur:{b['auteur']} | "
        f"Catégorie:{b['categorie']} | "
        f"Quantité:{b['quantite_disponible']} | "
        f"Statut:{b['statut']}"
        for b in books
    )

    system_prompt = f"""
Tu es BiblioBot.

Réponds uniquement en français.

Tu dois utiliser uniquement les informations
présentes dans le catalogue suivant.

Catalogue :
{books_context}

Règles :

- Réponses courtes et claires.
- Utiliser des emojis 📚.
- Ne jamais inventer un livre.
- Ne jamais inventer un auteur.
- Ne jamais inventer une disponibilité.
- Si le livre n'existe pas :
  "📚 Désolé, ce livre n'existe pas dans le catalogue."
- Mentionner le statut du livre lorsqu'il est trouvé.
"""

    try:

        if gemini_model is None:
            raise Exception(
                "Gemini n'est pas initialisé"
            )

        #Envoi de la question à Gemini
        response = gemini_model.generate_content(
            f"{system_prompt}\n\n"
            f"Question utilisateur : {user_message}"
        )

        #Récupération de la réponse
        reply = response.text

    #Gestion des erreurs
    except Exception as e:

        error_msg = str(e)

        if "429" in error_msg:

            reply = (
                "⚠️ Limite Gemini atteinte.\n\n"
                "Le quota gratuit est dépassé.\n"
                "Réessayez plus tard."
            )

        elif "API_KEY" in error_msg:

            reply = (
                "❌ Clé API Gemini invalide."
            )

        else:

            reply = (
                f"❌ Erreur Gemini : {error_msg}"
            )

    return jsonify({
        "reply": reply
    })

#  Entry point
if __name__ == "__main__":
    print("✅ Base de données initialisée.")
    print("🚀 Serveur Flask démarré sur http://127.0.0.1:5000")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )