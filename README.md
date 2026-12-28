# KingStudy AI

Plateforme web moderne et **100 % locale** d'analyse de cours (PDF, Word `.docx`, `.txt`) et de révision interactive par intelligence artificielle locale — gratuite, sans abonnement, sans clé API et respectueuse de la confidentialité.

---

## Fonctionnalités principales

- **Importation & Analyse de cours** : glisser-déposer multi-fichiers (PDF, DOCX, TXT), extraction page par page (PyMuPDF), détection automatique des pages scannées + **OCR Tesseract**, extraction des titres, définitions, concepts clés, dates et formules, découpage en blocs cohérents.
- **Moteurs d'IA locaux modulaires (`AIProvider`)** :
  - **llama.cpp** (`llama-cpp-python`) avec modèles GGUF locaux (threads, contexte, GPU configurables)
  - **Ollama** (détection automatique, ex: `qwen3:4b`, embeddings `nomic-embed-text`)
  - **LM Studio** (API locale compatible OpenAI)
  - Fonctionnement complet de la bibliothèque de cours même sans moteur IA actif.
- **Supports de révision générés par IA (validés par Pydantic)** :
  - **QCM** (entraînement / examen, correction immédiate ou finale, note /20, référence page source)
  - **Flashcards interactives** avec retournement 3D, répétition espacée **SM-2**, export CSV & Anki
  - **Vrai / Faux**, **Textes à trous**, **Questions à réponse libre** (avec évaluation IA indicative)
  - **Résumés intelligents** (8 formats, rendu Markdown + KaTeX, export PDF & Markdown)
  - **Examens blancs** multi-cours et multi-formats chronométrés
- **Assistant pédagogique RAG** : recherche des passages pertinents uniquement, citations de pages sources.
- **Tableau de bord & Statistiques réelles** : graphiques Recharts, notions à retravailler, export CSV.
- **Sauvegarde complète** : export/import `.zip` de la base SQLite et des documents.

---

## Prérequis

- **Python** 3.10+ (recommandé : 3.11 – 3.14)
- **Node.js** 18+ et **npm**
- **Tesseract OCR** (optionnel, uniquement pour les PDF scannés) :
  - Ubuntu/Debian : `sudo apt install tesseract-ocr tesseract-ocr-fra`
  - macOS : `brew install tesseract tesseract-lang`
  - Windows : installeur UB-Mannheim Tesseract
- **Moteur IA local** (au choix) :
  - **Ollama** : https://ollama.com puis `ollama pull qwen3:4b` et `ollama pull nomic-embed-text`
  - **llama.cpp** : `pip install llama-cpp-python` et placez un fichier `.gguf` dans `data/models/`
  - **LM Studio** : démarrez le serveur local sur `http://127.0.0.1:1234/v1`

---

## Installation et démarrage rapide

### Linux / macOS
```bash
chmod +x start.sh
./start.sh
```

### Windows 10 / 11
Double-cliquez sur `start.bat` ou lancez dans un terminal :
```bat
start.bat
```

### Commandes manuelles
**Backend :**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
PYTHONPATH=. uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Frontend :**
```bash
cd frontend
npm install
npm run dev
```

Accédez à l'application sur **http://localhost:5173** et à la documentation OpenAPI sur **http://127.0.0.1:8000/docs**.

---

## Tests

**Tests Backend (pytest) :**
```bash
cd backend
PYTHONPATH=. .venv/bin/pytest -v
```

**Vérification TypeScript, Build & Tests Frontend :**
```bash
cd frontend
npm run build
npm test
```

---

## Résolution des erreurs courantes

- **Ollama inaccessible** : vérifiez qu'Ollama est lancé (`ollama serve`) et que le modèle est téléchargé (`ollama list`).
- **Aucun modèle GGUF trouvé** : placez un fichier `.gguf` dans `KingStudy-AI/data/models/` ou indiquez son chemin complet dans *Paramètres*.
- **PDF scanné illisible** : activez l'OCR dans *Paramètres* et vérifiez que `tesseract` avec le pack `fra` est installé.

---

## Déploiement en ligne (Vercel + Backend persistant + Gemini API)

1. **Frontend sur Vercel** :
   - Déployez le dossier `frontend/` sur Vercel (`vercel.json` gère déjà le routage SPA).
   - Ajoutez la variable d'environnement `VITE_API_URL=https://votre-backend.onrender.com` (sans slash final).
2. **Backend (Render / Fly.io / Railway / VPS)** :
   - Déployez avec `backend/Dockerfile` (ou `uvicorn app.main:app --host 0.0.0.0 --port 8000`) avec un volume persistant monté sur `/app/data`.
   - Définissez les variables d'environnement :
     - `KINGSTUDY_ACCESS_PASSWORD=votre_code_acces` (protège l'application par mot de passe)
     - `KINGSTUDY_EXTRA_CORS_ORIGINS=https://votre-app.vercel.app`
     - `KINGSTUDY_GEMINI_API_KEY=votre_cle_google_ai_studio` (optionnel, puis sélectionnez **Google Gemini API** dans *Paramètres*).
