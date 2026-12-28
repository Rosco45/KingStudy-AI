"""Génère les deux manuels PDF professionnels dans KingStudy-AI/docs/ avec ReportLab."""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

DOCS_DIR = Path(__file__).resolve().parents[1] / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)

PRIMARY = colors.HexColor("#6D5DFC")
SECONDARY = colors.HexColor("#2563EB")
DARK = colors.HexColor("#0F172A")
MUTED = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")


def _build_styles():
    base = getSampleStyleSheet()
    return {
        "cover_title": ParagraphStyle(
            "CoverTitle", parent=base["Title"], fontSize=24, leading=30, textColor=PRIMARY, spaceAfter=12
        ),
        "cover_sub": ParagraphStyle(
            "CoverSub", parent=base["Normal"], fontSize=12, leading=18, textColor=MUTED, spaceAfter=20
        ),
        "h1": ParagraphStyle(
            "H1", parent=base["Heading1"], fontSize=14.5, leading=19, textColor=PRIMARY, spaceBefore=14, spaceAfter=7
        ),
        "h2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontSize=11.5, leading=15.5, textColor=SECONDARY, spaceBefore=10, spaceAfter=4
        ),
        "body": ParagraphStyle(
            "Body", parent=base["Normal"], fontSize=9.8, leading=14, textColor=DARK, spaceAfter=5
        ),
        "bullet": ParagraphStyle(
            "Bullet", parent=base["Normal"], fontSize=9.8, leading=14, leftIndent=14, spaceAfter=3.5
        ),
        "code": ParagraphStyle(
            "Code",
            parent=base["Code"],
            fontSize=8.5,
            leading=12,
            backColor=LIGHT_BG,
            borderColor=colors.HexColor("#CBD5E1"),
            borderWidth=0.5,
            borderPadding=6,
            spaceBefore=4,
            spaceAfter=8,
        ),
    }


def _header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(2 * cm, 1.2 * cm, "KingStudy AI — Documentation officielle")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def _add_bullets(story, items, st):
    for item in items:
        story.append(Paragraph(f"• {item}", st["bullet"]))


def _add_code(story, text, st):
    html = escape(text).replace("\n", "<br/>")
    story.append(Paragraph(html, st["code"]))


def _styled_table(data, col_widths):
    tbl = Table(data, colWidths=col_widths)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ]
        )
    )
    return tbl


def generate_install_deploy_manual():
    out_path = DOCS_DIR / "Manuel_Installation_et_Deploiement_KingStudy_AI.pdf"
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Manuel d'Installation et de Déploiement — KingStudy AI",
    )
    st = _build_styles()
    story = []

    # Cover
    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph("KingStudy AI", st["cover_title"]))
    story.append(Paragraph("Manuel détaillé d'installation locale et de déploiement en ligne", st["cover_sub"]))
    story.append(
        Paragraph(
            "Ce document couvre l'architecture du projet, l'installation complète sur Windows 10/11, Linux (Ubuntu/Debian) et macOS, "
            "la configuration détaillée des moteurs d'IA (llama.cpp, Ollama, LM Studio, Google Gemini API), ainsi que le guide pas-à-pas "
            "pour publier le code sur GitHub, déployer le frontend sur Vercel et héberger le backend de manière persistante et sécurisée.",
            st["body"],
        )
    )
    story.append(Spacer(1, 0.8 * cm))
    story.append(
        _styled_table(
            [
                ["Composant", "Technologie", "Rôle"],
                ["Frontend", "React 18 + Vite + TypeScript + Tailwind CSS", "Interface utilisateur, rendu Markdown/KaTeX, graphiques Recharts"],
                ["Backend", "Python + FastAPI + SQLAlchemy + PyMuPDF", "API REST, extraction PDF/DOCX/TXT, OCR Tesseract, RAG, exports"],
                ["Base de données", "SQLite (data/kingstudy.db)", "Stockage persistant des cours, quiz, flashcards SM-2, stats"],
                ["IA (au choix)", "llama.cpp / Ollama / LM Studio / Gemini API", "Génération structurée JSON validée par Pydantic et chat RAG"],
            ],
            [3.2 * cm, 6.2 * cm, 7.1 * cm],
        )
    )
    story.append(PageBreak())

    # 1. Prérequis détaillés par OS
    story.append(Paragraph("1. Prérequis système et installation des outils", st["h1"]))
    story.append(Paragraph("1.1 Configuration matérielle conseillée", st["h2"]))
    _add_bullets(
        story,
        [
            "<b>Utilisation avec IA cloud (Google Gemini API)</b> : tout ordinateur récent (4 Go de RAM suffisent).",
            "<b>Utilisation 100 % locale (llama.cpp / Ollama)</b> : minimum 8 Go de RAM recommandés, processeur 4+ cœurs (ou GPU NVIDIA/Apple Silicon pour des réponses rapides).",
            "<b>Espace disque</b> : ~1 Go pour les dépendances Python/Node.js + 2 à 5 Go par modèle local GGUF/Ollama.",
        ],
        st,
    )

    story.append(Paragraph("1.2 Windows 10 et Windows 11", st["h2"]))
    _add_bullets(
        story,
        [
            "<b>Python 3.10–3.14</b> : téléchargez sur python.org. <b>Important</b> : cochez la case <i>Add python.exe to PATH</i> lors de l'installation.",
            "<b>Node.js 18+ (LTS)</b> : téléchargez sur nodejs.org (inclut <code>npm</code>).",
            "<b>Tesseract OCR (optionnel, pour PDF scannés)</b> : installez la version UB-Mannheim, cochez les packs de langue <i>French (fra)</i> et <i>English (eng)</i>, et ajoutez <code>C:\\Program Files\\Tesseract-OCR</code> au PATH Windows.",
            "Vérifiez dans PowerShell : <code>python --version</code>, <code>node --version</code>, <code>tesseract --version</code>.",
        ],
        st,
    )

    story.append(Paragraph("1.3 Ubuntu / Debian Linux", st["h2"]))
    _add_code(
        story,
        "sudo apt update\nsudo apt install -y python3 python3-venv python3-pip nodejs npm tesseract-ocr tesseract-ocr-fra\n# Optionnel (uniquement pour compiler llama-cpp-python en local) :\nsudo apt install -y build-essential cmake",
        st,
    )
    story.append(
        Paragraph(
            "<b>Note Ubuntu/Debian (PEP 668)</b> : ne lancez jamais <code>pip install</code> dans le Python système (erreur <i>externally-managed-environment</i>). "
            "Utilisez toujours l'environnement virtuel <code>backend/.venv/bin/pip</code>.",
            st["body"],
        )
    )

    story.append(Paragraph("1.4 macOS", st["h2"]))
    _add_code(
        story,
        "brew install python node tesseract tesseract-lang",
        st,
    )
    story.append(PageBreak())

    # 2. Installation locale
    story.append(Paragraph("2. Installation locale étape par étape", st["h1"]))
    story.append(Paragraph("2.1 Méthode automatique (recommandée)", st["h2"]))
    story.append(
        Paragraph(
            "Les scripts <b>start.sh</b> (Linux/macOS) et <b>start.bat</b> (Windows) vérifient automatiquement Python et Node.js, "
            "créent l'environnement virtuel <code>backend/.venv</code>, proposent d'installer les dépendances manquantes, "
            "initialisent la base SQLite via <code>scripts/check_env.py</code> et lancent le backend + le frontend.",
            st["body"],
        )
    )
    _add_code(story, "# Linux / macOS :\ncd KingStudy-AI\nchmod +x start.sh\n./start.sh\n\n# Windows :\nstart.bat", st)

    story.append(Paragraph("2.2 Méthode manuelle complète", st["h2"]))
    story.append(Paragraph("<b>Étape A — Backend Python :</b>", st["body"]))
    _add_code(
        story,
        "cd KingStudy-AI/backend\npython3 -m venv .venv\nsource .venv/bin/activate       # Windows: .venv\\Scripts\\activate\npip install --upgrade pip\npip install -r requirements.txt\n# Optionnel (moteur local llama.cpp) :\npip install -r requirements-optional.txt\n\n# Démarrer l'API FastAPI :\nPYTHONPATH=. uvicorn app.main:app --host 127.0.0.1 --port 8000",
        st,
    )
    story.append(Paragraph("<b>Étape B — Frontend React / Vite :</b>", st["body"]))
    _add_code(
        story,
        "cd KingStudy-AI/frontend\nnpm install\nnpm run dev",
        st,
    )
    _add_bullets(
        story,
        [
            "Application Web : <b>http://localhost:5173</b>",
            "Documentation interactive API (Swagger/OpenAPI) : <b>http://127.0.0.1:8000/docs</b>",
        ],
        st,
    )

    # 3. Moteurs IA
    story.append(Paragraph("3. Configuration détaillée des moteurs d'IA", st["h1"]))
    story.append(Paragraph("3.1 llama.cpp (modèles GGUF locaux, sans serveur externe)", st["h2"]))
    _add_bullets(
        story,
        [
            "Installez <code>llama-cpp-python</code> dans le venv : <code>backend/.venv/bin/pip install llama-cpp-python</code>.",
            "Téléchargez un modèle quantifié au format <b>.gguf</b> sur Hugging Face (ex. <code>Qwen2.5-1.5B-Instruct-Q4_K_M.gguf</code> ou <code>Qwen3-4B-Q4_K_M.gguf</code>).",
            "Placez le fichier dans <code>KingStudy-AI/data/models/</code> ou indiquez son chemin complet dans <b>Paramètres</b>.",
            "Réglages recommandés sur CPU 4 cœurs : <b>Threads CPU = 4</b>, <b>Contexte = 2048 ou 4096</b>, <b>Couches GPU = 0</b> (ou 35+ avec CUDA/Metal).",
        ],
        st,
    )

    story.append(Paragraph("3.2 Ollama", st["h2"]))
    _add_code(
        story,
        "# Installer Ollama depuis https://ollama.com puis :\nollama serve\nollama pull qwen3:4b\nollama pull nomic-embed-text   # Pour les embeddings RAG",
        st,
    )
    story.append(Paragraph("Dans <b>Paramètres</b>, sélectionnez <b>Ollama</b> (URL par défaut : <code>http://127.0.0.1:11434</code>).", st["body"]))

    story.append(Paragraph("3.3 LM Studio", st["h2"]))
    story.append(
        Paragraph(
            "Ouvrez LM Studio, chargez un modèle, démarrez le <i>Local Server</i> sur le port <code>1234</code>, "
            "puis sélectionnez <b>LM Studio</b> dans les Paramètres (<code>http://127.0.0.1:1234/v1</code>).",
            st["body"],
        )
    )

    story.append(Paragraph("3.4 Google Gemini API (recommandé pour la rapidité ou le cloud)", st["h2"]))
    _add_bullets(
        story,
        [
            "Créez une clé API gratuite sur <b>https://aistudio.google.com</b>.",
            "Dans <b>Paramètres</b>, choisissez <b>Google Gemini API (Rapide — Cloud)</b>, sélectionnez <code>gemini-2.5-flash</code> (ou <code>gemini-2.5-flash-lite</code>) et collez votre clé.",
            "Pour un déploiement en ligne, préférez la variable d'environnement serveur <code>KINGSTUDY_GEMINI_API_KEY</code> afin de ne jamais saisir la clé dans le navigateur.",
        ],
        st,
    )
    story.append(PageBreak())

    # 4. Déploiement GitHub + Backend + Vercel
    story.append(Paragraph("4. Publication sur GitHub et déploiement en ligne", st["h1"]))
    story.append(
        Paragraph(
            "Pour partager l'application en ligne (par exemple pour une amie), l'architecture recommandée sépare le "
            "<b>Frontend statique sur Vercel</b> et le <b>Backend FastAPI sur un serveur persistant</b> (Render, Railway, Fly.io ou VPS). "
            "<i>Important :</i> Vercel Serverless ne conserve pas les fichiers SQLite ni les PDF uploadés ; il ne doit héberger que le dossier <code>frontend/</code>.",
            st["body"],
        )
    )

    story.append(Paragraph("4.1 Étape 1 — Pousser le projet sur GitHub (sans infos personnelles)", st["h2"]))
    story.append(
        Paragraph(
            "Le fichier <b>.gitignore</b> bloque automatiquement <code>data/*.db*</code>, <code>data/uploads/</code>, "
            "<code>data/backups/</code>, <code>data/models/</code>, <code>.env</code>, <code>.venv/</code> et <code>node_modules/</code>.",
            st["body"],
        )
    )
    _add_code(
        story,
        "cd KingStudy-AI\ngit status   # Vérifier qu'aucun fichier personnel n'est suivi\ngit remote add origin https://github.com/VOTRE_COMPTE/KingStudy-AI.git\ngit branch -M main\ngit push -u origin main",
        st,
    )

    story.append(Paragraph("4.2 Étape 2 — Déployer le Backend persistant (selon l'hébergeur choisi)", st["h2"]))
    story.append(
        Paragraph(
            "Le backend FastAPI doit disposer d'un stockage persistant monté sur <code>/app/data</code> pour conserver SQLite et les PDF. "
            "Configurez toujours ces variables d'environnement :",
            st["body"],
        )
    )
    story.append(
        _styled_table(
            [
                ["Variable", "Exemple", "Description"],
                ["KINGSTUDY_ACCESS_PASSWORD", "MonCodeSecret2026", "Active l'écran de connexion par code d'accès"],
                ["KINGSTUDY_GEMINI_API_KEY", "AIzaSy...", "Clé API Google AI Studio stockée côté serveur"],
                ["KINGSTUDY_EXTRA_CORS_ORIGINS", "https://kingstudy.vercel.app", "Autorise votre domaine Vercel à appeler l'API"],
                ["KINGSTUDY_DEFAULT_AI_PROVIDER", "gemini", "Définit Gemini comme moteur par défaut"],
            ],
            [5.2 * cm, 4.8 * cm, 6.5 * cm],
        )
    )
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Option A — Render (interface graphique simple) :</b>", st["body"]))
    _add_bullets(
        story,
        [
            "Sur <b>render.com</b> : <i>New +</i> → <i>Web Service</i> → sélectionnez votre dépôt GitHub.",
            "<b>Language / Runtime</b> : choisissez <b>Docker</b> et indiquez <code>backend/Dockerfile</code> comme Dockerfile Path (Docker Build Context : <code>.</code>).",
            "Dans l'onglet <b>Disks</b> (plan Starter requis pour disque persistant) : cliquez sur <i>Add Disk</i> avec Mount Path = <code>/app/data</code> (1 Go+).",
            "Dans <b>Environment</b> : ajoutez les 4 variables du tableau ci-dessus, puis cliquez sur <i>Create Web Service</i>.",
            "Notez l'URL obtenue (ex. <code>https://kingstudy-api.onrender.com</code>).",
        ],
        st,
    )

    story.append(Paragraph("<b>Option B — Railway :</b>", st["body"]))
    _add_bullets(
        story,
        [
            "Sur <b>railway.app</b> : <i>New Project</i> → <i>Deploy from GitHub repo</i> → sélectionnez <b>KingStudy-AI</b>.",
            "Dans <b>Settings → Build</b> : définissez <i>Dockerfile Path</i> sur <code>backend/Dockerfile</code>.",
            "Dans l'onglet du service : faites un clic droit (ou <i>+ New → Volume</i>) et montez un volume sur <code>/app/data</code>.",
            "Dans <b>Variables</b> : ajoutez les 4 variables d'environnement.",
            "Dans <b>Settings → Networking</b> : cliquez sur <i>Generate Domain</i> (port <code>8000</code>) pour obtenir votre URL HTTPS.",
        ],
        st,
    )

    story.append(Paragraph("<b>Option C — Fly.io (via CLI flyctl) :</b>", st["body"]))
    _add_code(
        story,
        "flyctl auth login\nflyctl launch --dockerfile backend/Dockerfile --no-deploy\nflyctl volumes create kingstudy_data --size 1 --region cdg\n# Ajoutez dans fly.toml :\n# [mounts]\n#   source = \"kingstudy_data\"\n#   destination = \"/app/data\"\nflyctl secrets set KINGSTUDY_ACCESS_PASSWORD=MonCodeSecret2026 KINGSTUDY_GEMINI_API_KEY=AIzaSy... KINGSTUDY_EXTRA_CORS_ORIGINS=https://votre-app.vercel.app KINGSTUDY_DEFAULT_AI_PROVIDER=gemini\nflyctl deploy",
        st,
    )

    story.append(Paragraph("<b>Option D — VPS Linux (OVH, Hetzner, DigitalOcean) avec Docker :</b>", st["body"]))
    _add_code(
        story,
        "git clone https://github.com/VOTRE_COMPTE/KingStudy-AI.git && cd KingStudy-AI\ndocker build -f backend/Dockerfile -t kingstudy-backend .\ndocker run -d --name kingstudy-api --restart unless-stopped -p 8000:8000 \\\n  -v $(pwd)/data:/app/data \\\n  -e KINGSTUDY_ACCESS_PASSWORD=MonCodeSecret2026 \\\n  -e KINGSTUDY_GEMINI_API_KEY=AIzaSy... \\\n  -e KINGSTUDY_EXTRA_CORS_ORIGINS=https://votre-app.vercel.app \\\n  -e KINGSTUDY_DEFAULT_AI_PROVIDER=gemini \\\n  kingstudy-backend\n# Placez ensuite Caddy ou Nginx devant le port 8000 pour le HTTPS automatique.",
        st,
    )

    story.append(Paragraph("4.3 Étape 3 — Importer et déployer le Frontend sur Vercel", st["h2"]))
    _add_bullets(
        story,
        [
            "Connectez-vous sur <b>vercel.com</b> et cliquez sur <i>Add New Project</i> → importez votre dépôt GitHub.",
            "Dans <b>Root Directory</b>, sélectionnez impérativement <code>frontend</code>.",
            "Vérifiez <b>Framework Preset</b> : <code>Vite</code>, Build Command : <code>npm run build</code>, Output Directory : <code>dist</code>.",
            "Dans <b>Environment Variables</b>, ajoutez <code>VITE_API_URL</code> avec l'URL HTTPS de votre backend (ex. <code>https://kingstudy-api.onrender.com</code>, sans slash final).",
            "Déployez, puis reportez l'URL finale <code>https://votre-app.vercel.app</code> dans <code>KINGSTUDY_EXTRA_CORS_ORIGINS</code> côté backend.",
        ],
        st,
    )

    story.append(Paragraph("4.4 Alternative gratuite : héberger le backend sur votre propre PC", st["h2"]))
    story.append(
        Paragraph(
            "Si vous avez un PC puissant avec GPU, lancez le backend localement puis exposez le port <code>8000</code> via <b>Cloudflare Tunnel</b> :",
            st["body"],
        )
    )
    _add_code(story, "cloudflared tunnel --url http://127.0.0.1:8000", st)
    story.append(Paragraph("Copiez l'URL <code>https://....trycloudflare.com</code> générée dans <code>VITE_API_URL</code> sur Vercel.", st["body"]))

    # 5. Vérification et dépannage
    story.append(Paragraph("5. Tests, sauvegarde et dépannage", st["h1"]))
    story.append(Paragraph("5.1 Commandes de vérification", st["h2"]))
    _add_code(
        story,
        "# Tests unitaires et d'intégration Backend :\ncd backend && PYTHONPATH=. .venv/bin/pytest -v\n\n# Vérification TypeScript, build production et tests Frontend :\ncd frontend && npm run build && npm test",
        st,
    )

    story.append(Paragraph("5.2 Tableau de dépannage rapide", st["h2"]))
    story.append(
        _styled_table(
            [
                ["Symptôme", "Cause probable", "Solution"],
                ["externally-managed-environment", "pip exécuté hors venv", "Utiliser backend/.venv/bin/pip"],
                ["timeout of 180000ms exceeded", "CPU trop lent pour 6+ QCM", "Réduire à 3-4 QCM, modèle 1.5B ou Gemini API"],
                ["OCR bloqué à 5%", "Contention OpenMP Tesseract", "Vérifier OMP_THREAD_LIMIT=1 (inclus par défaut)"],
                ["Erreur CORS sur Vercel", "Origine Vercel non autorisée", "Mettre l'URL Vercel dans KINGSTUDY_EXTRA_CORS_ORIGINS"],
                ["Erreur 401 sur l'API", "Code d'accès requis ou expiré", "Saisir le mot de passe KINGSTUDY_ACCESS_PASSWORD"],
            ],
            [4.5 * cm, 5.0 * cm, 7.0 * cm],
        )
    )

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return out_path


def generate_user_manual():
    out_path = DOCS_DIR / "Manuel_Utilisation_KingStudy_AI.pdf"
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Manuel d'Utilisation — KingStudy AI",
    )
    st = _build_styles()
    story = []

    story.append(Spacer(1, 2 * cm))
    story.append(Paragraph("KingStudy AI", st["cover_title"]))
    story.append(Paragraph("Manuel d'utilisation complet pour l'étudiant", st["cover_sub"]))
    story.append(
        Paragraph(
            "Apprenez à importer vos cours, générer des QCM, réviser avec les flashcards à répétition espacée, "
            "créer des fiches de révision et dialoguer avec votre assistant pédagogique.",
            st["body"],
        )
    )
    story.append(PageBreak())

    sections = [
        (
            "1. Tableau de bord et navigation",
            [
                "Le <b>Tableau de bord</b> affiche vos indicateurs réels : cours importés, matières, flashcards à revoir, QCM effectués, temps total d'étude et taux de réussite.",
                "La barre supérieure permet de basculer entre le <b>mode clair / sombre</b> et la langue (<b>FR / EN</b>).",
                "Le voyant en bas de la barre latérale indique si votre moteur IA est prêt.",
            ],
        ),
        (
            "2. Mes matières",
            [
                "Créez vos matières (ex. Informatique, Médecine, Droit) avec une couleur personnalisée.",
                "Cliquez sur <b>Chapitres</b> pour organiser chaque matière en dossiers ou chapitres.",
            ],
        ),
        (
            "3. Mes cours (Importation et Analyse)",
            [
                "Glissez-déposez un ou plusieurs fichiers (<b>PDF, Word .docx, Texte .txt</b>) dans la zone d'importation.",
                "L'application extrait automatiquement le texte page par page, applique l'OCR Tesseract sur les pages scannées, et repère les concepts clés.",
                "Cliquez sur <b>Aperçu</b> pour lire le PDF ou le texte extrait directement dans l'application.",
                "Utilisez les raccourcis <b>QCM</b>, <b>Cartes</b> ou <b>IA</b> sur un cours analysé pour générer immédiatement des supports.",
            ],
        ),
        (
            "4. Flashcards et Répétition Espacée (SM-2)",
            [
                "Sélectionnez un cours analysé, choisissez le nombre de cartes et la difficulté, puis cliquez sur <b>Générer</b>.",
                "Cliquez sur une carte pour la retourner (animation 3D) et voir la réponse et la page source.",
                "Évaluez votre mémorisation (<i>À revoir, Difficile, Bien, Facile</i>) : l'algorithme <b>SM-2</b> planifie automatiquement la prochaine révision.",
                "Vous pouvez ajouter des cartes manuellement, mélanger le paquet ou exporter en <b>CSV compatible Anki</b>.",
            ],
        ),
        (
            "5. QCM, Vrai/Faux, Textes à trous et Réponses libres",
            [
                "Choisissez le format (QCM, Vrai/Faux, Textes à trous, Réponse libre), le niveau de difficulté et le mode (<i>Entraînement</i> ou <i>Examen</i>).",
                "Pour les questions ouvertes, rédigez votre réponse et cliquez sur <b>Évaluer avec l'IA</b> pour recevoir une appréciation et une note indicative.",
                "À la fin du quiz, consultez votre <b>note sur 20</b>, les notions à revoir, les explications détaillées et exportez la correction en <b>PDF</b>.",
            ],
        ),
        (
            "6. Résumés intelligents et Examens blancs",
            [
                "<b>Résumés</b> : générez 8 formats différents (résumé court, détaillé, fiche de révision, définitions, points essentiels, questions probables, plan, concepts) avec formules mathématiques KaTeX, exportables en <b>PDF</b> et <b>Markdown</b>.",
                "<b>Examens blancs</b> : combinez plusieurs cours et plusieurs types de questions dans une épreuve chronométrée.",
            ],
        ),
        (
            "7. Assistant pédagogique (Chat RAG)",
            [
                "Sélectionnez un ou plusieurs cours analysés en haut de la page <b>Assistant IA</b>.",
                "Posez vos questions : l'assistant recherche uniquement les passages pertinents et cite systématiquement le document et le numéro de page.",
                "Si une information est absente du cours, l'assistant vous l'indique clairement sans inventer.",
            ],
        ),
        (
            "8. Statistiques, Paramètres et Sauvegarde",
            [
                "<b>Statistiques</b> : visualisez votre progression quotidienne et exportez vos résultats en CSV.",
                "<b>Paramètres</b> : changez de moteur IA (llama.cpp, Ollama, LM Studio, Google Gemini API), réglez l'OCR et vérifiez l'état du système.",
                "<b>Sauvegarde</b> : exportez une archive <code>.zip</code> complète de vos données (base SQLite + cours) et restaurez-la à tout moment.",
            ],
        ),
    ]

    for title, bullets in sections:
        story.append(Paragraph(title, st["h1"]))
        _add_bullets(story, bullets, st)

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return out_path


if __name__ == "__main__":
    p1 = generate_install_deploy_manual()
    p2 = generate_user_manual()
    print("Generated:", p1)
    print("Generated:", p2)
