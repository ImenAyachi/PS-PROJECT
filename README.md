# 📖 Bibliothèque Intelligente — iTeam University (AU 2025–2026)

Application Python de gestion de bibliothèque avec chatbot IA.

## 🏗 Architecture

```
library_app/
├── app.py          ← Flask backend (REST API + SQLite + Gemini)
├── gui.py          ← CustomTkinter desktop frontend
├── requirements.txt
└── library.db      ← Créé automatiquement au premier lancement
```

**Stack :**
- 🖥 **Frontend** — CustomTkinter (interface graphique moderne)
- ⚙️ **Backend**  — Flask (API REST)
- 🗄 **Database** — SQLite (via sqlite3 intégré)
- 🤖 **IA**       — Google Gemini 1.5 Flash

---

## 🚀 Installation & Lancement

### 1. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 2. Configurer la clé API Gemini

Obtenez une clé gratuite sur : https://ai.google.dev

**Option A — Variable d'environnement (recommandé) :**
```bash
# Windows
set GEMINI_API_KEY=votre_cle_ici

# macOS/Linux
export GEMINI_API_KEY=votre_cle_ici
```

**Option B — Directement dans le code :**
Dans `app.py`, ligne 18, remplacez :
```python
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_HERE")
```
par :
```python
GEMINI_API_KEY = "votre_vraie_cle_ici"
```

### 3. Lancer le backend (Terminal 1)

```bash
python app.py
```
→ Le serveur démarre sur `http://127.0.0.1:5000`
→ La base de données `library.db` est créée avec 10 livres exemples

### 4. Lancer l'interface graphique (Terminal 2)

```bash
python gui.py
```

---

## 📋 Fonctionnalités

### CRUD des Livres
| Champ | Description |
|-------|-------------|
| `id_livre` | Identifiant auto-généré |
| `titre` | Titre du livre |
| `auteur` | Nom de l'auteur |
| `categorie` | Roman, Science, Informatique… |
| `annee_publication` | Année de parution |
| `quantite_disponible` | Nombre d'exemplaires |
| `statut` | disponible / emprunté / réservé |

**Opérations :**
- ➕ Ajouter un livre
- 👁 Afficher tous les livres
- ✏️ Modifier un livre (cliquer dessus → Modifier)
- 🗑 Supprimer un livre
- 🔍 Rechercher par titre, auteur ou ID

### Chatbot BiblioBot
Exemples de questions :
- *"Est-ce que le livre avec l'ID 2 existe ?"*
- *"Les Misérables est-il disponible ?"*
- *"Je veux un roman romantique facile à lire."*
- *"Je cherche un livre de Victor Hugo."*
- *"Quels livres d'informatique sont disponibles ?"*

---

## 🛠 Endpoints API Flask

| Méthode | Route | Description |
|---------|-------|-------------|
| GET | `/books` | Lister tous les livres |
| GET | `/books?q=terme` | Rechercher |
| GET | `/books/<id>` | Obtenir un livre |
| POST | `/books` | Ajouter un livre |
| PUT | `/books/<id>` | Modifier un livre |
| DELETE | `/books/<id>` | Supprimer un livre |
| POST | `/chat` | Chatbot Gemini |

---

## 📦 Technologies

| Technologie | Rôle | Installation |
|-------------|------|-------------|
| Python 3.10+ | Langage | — |
| Flask 3.0 | Backend REST | `pip install flask flask-cors` |
| SQLite | Base de données | Intégré à Python |
| CustomTkinter | Interface graphique | `pip install customtkinter` |
| Google Gemini | IA Chatbot | `pip install google-generativeai` |
| Requests | HTTP client GUI→API | `pip install requests` |

---

## ⚠️ Dépannage

**"Impossible de joindre le serveur Flask"**
→ Assurez-vous que `python app.py` est lancé dans un terminal séparé.

**"Erreur Gemini : API key not valid"**
→ Vérifiez que votre clé API Gemini est correctement configurée.

**La base de données est vide**
→ Supprimez `library.db` et relancez `app.py` pour réinitialiser avec les données exemple.
"# bib_chatbot" 
"# PS-PROJECT" 
