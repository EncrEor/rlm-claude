# RLM - Mémoire Infinie pour Claude Code

> Vos sessions Claude Code oublient tout après `/compact`. RLM règle ça.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![MCP Server](https://img.shields.io/badge/MCP-Server-green.svg)](https://modelcontextprotocol.io)
[![CI](https://github.com/EncrEor/rlm-claude/actions/workflows/ci.yml/badge.svg)](https://github.com/EncrEor/rlm-claude/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/EncrEor/rlm-claude/branch/main/graph/badge.svg)](https://codecov.io/gh/EncrEor/rlm-claude)
[![PyPI version](https://img.shields.io/pypi/v/mcp-rlm-server.svg)](https://pypi.org/project/mcp-rlm-server/)

[English](README.md) | Français | [日本語](README.ja.md)

---

## Le Problème

Claude Code a une **limite de fenêtre de contexte**. Quand elle est atteinte :
- `/compact` efface votre historique de conversation
- Les décisions, insights et contexte précédents sont **perdus**
- Vous vous répétez. Claude refait les mêmes erreurs. La productivité chute.

## La Solution

**RLM** est un serveur MCP qui donne à Claude Code une **mémoire persistante entre les sessions** :

```
Vous : "Retiens que le client préfère les bouteilles de 500ml"
     → Sauvegardé. Pour toujours. Dans toutes les sessions.

Vous : "Qu'est-ce qu'on avait décidé pour l'architecture API ?"
     → Claude cherche dans sa mémoire et trouve la réponse.
```

**3 lignes pour installer. 14 outils. Zéro configuration.**

---

## Installation rapide

> **Prérequis** : Python 3.10+ ([télécharger](https://www.python.org/downloads/)), Claude Code CLI

### Via PyPI (recommandé)

```bash
pip install mcp-rlm-server[all]
```

Les hooks et les templates sont livrés dans le paquet. Une installation pip ne
vous donnant aucun dépôt cloné, demandez au paquet où ils ont atterri :

```bash
python -m mcp_server --hooks-dir       # ex. .../site-packages/mcp_server/hooks
python -m mcp_server --templates-dir
```

Faites pointer les commandes de hooks de votre `~/.claude/settings.json` vers ce
chemin, ou copiez-les dans `~/.claude/rlm/hooks/`.

### Via uv (rapide, sans pollution globale)

```bash
uv tool install mcp-rlm-server[all] --python 3.12
```

### Via Git (installation complète avec hooks)

```bash
git clone https://github.com/EncrEor/rlm-claude.git
cd rlm-claude
./install.sh
```

### Via Docker

```bash
docker build -t rlm-server .
# Ou depuis le registre (quand publié) :
# docker pull ghcr.io/encreor/rlm-claude
```

Puis configurez Claude Code pour utiliser le conteneur Docker (voir [Configuration Docker](#configuration-docker) ci-dessous).

Relancez Claude Code. C'est prêt.

### Mise à jour depuis v0.9.0 ou antérieur

La v0.9.1 a déplacé le code source de `mcp_server/` vers `src/mcp_server/` (bonne pratique PyPA). Un lien symbolique de compatibilité est inclus, mais nous recommandons de relancer l'installeur :

```bash
cd rlm-claude
git pull
./install.sh          # reconfigure le chemin du serveur MCP
```

Vos données (`~/.claude/rlm/`) ne sont pas touchées. Seul le chemin du serveur est mis à jour.

---

## Comment ça marche

```
                    ┌─────────────────────────┐
                    │     Claude Code CLI      │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │    Serveur MCP RLM       │
                    │    (14 outils)           │
                    └────────────┬────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                   │
    ┌─────────▼────────┐ ┌──────▼──────┐ ┌──────────▼─────────┐
    │    Insights       │ │   Chunks    │ │    Rétention        │
    │ (décisions clés,  │ │ (historique │ │ (auto-archivage,    │
    │  faits, prefs)    │ │  complet)   │ │  restauration,      │
    └──────────────────┘ └─────────────┘ │  purge)             │
                                          └────────────────────┘
```

### Rien ne se perd en silence

Chunker est un acte délibéré : RLM n'écrit jamais un chunk de lui-même. En revanche, il veille à ce qu'une session non sauvegardée ne passe pas inaperçue :

- **Avant `/compact`** : un `/compact` manuel est bloqué si rien n'a été chunké dans les 15 dernières minutes. Chunkez, relancez, il passe. Un compact automatique est retenu de la même façon : un hook demande à Claude de chunker, et la tentative suivante passe. Une sécurité le laisse passer bien avant la limite du modèle, avec ou sans chunk.
- **Après une session** : un hook trace ce que chaque session a touché (chemins de fichiers et noms de programmes autorisés, jamais de ligne de commande). Au démarrage suivant, une session qui a modifié des choses et s'est terminée sans chunk est listée avec son transcript, pour pouvoir encore la rattraper. Les plantages et les terminaux fermés sont couverts aussi : c'est l'absence de chunk qui est détectée, pas une sortie propre.

### Deux systèmes de mémoire

| Système | Ce qu'il stocke | Comment l'utiliser |
|---------|----------------|-------------------|
| **Insights** | Décisions clés, faits, préférences | `rlm_remember()` / `rlm_recall()` |
| **Chunks** | Segments de conversation complets | `rlm_chunk()` / `rlm_peek()` / `rlm_grep()` |

---

## Fonctionnalités

### Mémoire et Insights
- **`rlm_remember`** - Sauvegarder des décisions, faits, préférences avec catégories et niveaux d'importance
- **`rlm_recall`** - Rechercher des insights par mot-clé (multi-mots tokenisés), catégorie ou importance
  - Sans query, le classement se fait par **importance d'abord**, puis récence — une règle `critical` ancienne passe devant une note `medium` du jour
  - **Un résultat tronqué le dit** : la réponse annonce le nombre de correspondances, donc un recall limité ne peut plus passer pour complet
- **`rlm_forget`** - Supprimer un insight
- **`rlm_status`** - Vue d'ensemble du système (nombre d'insights, stats chunks, métriques d'accès)

### Historique de conversation
- **`rlm_chunk`** - Sauvegarder des segments de conversation avec catégorisation typée (`snapshot`, `session`, `debug` ; `insight` redirige vers `rlm_remember`)
- **`rlm_peek`** - Lire un chunk (entier ou partiel par plage de lignes)
- **`rlm_grep`** - Recherche regex dans tous les chunks (+ recherche floue pour tolérance aux typos)
- **`rlm_search`** - Recherche hybride : BM25 + similarité cosinus sémantique (FR/EN, accents normalisés, chunks + insights)
- **`rlm_list_chunks`** - Lister tous les chunks avec métadonnées

### Organisation multi-projet
- **`rlm_sessions`** - Parcourir les sessions par projet ou domaine
- **`rlm_domains`** - Lister les domaines disponibles pour la catégorisation
- Auto-détection du projet depuis git ou le répertoire de travail
- Filtrage cross-projet sur tous les outils de recherche

### Rétention intelligente
- **`rlm_retention_preview`** - Prévisualiser ce qui serait archivé (dry-run)
- **`rlm_retention_run`** - Archiver les vieux chunks inutilisés, purger les anciens
- **`rlm_restore`** - Restaurer des chunks archivés
- Cycle de vie en 3 zones : **Actif** &rarr; **Archive** (.gz) &rarr; **Purge**
- Système d'immunité : les tags critiques, l'accès fréquent et certains mots-clés protègent un chunk de l'archivage
- **Archiver rétrograde, ne supprime pas** : un chunk archivé quitte l'index actif, mais `rlm_search` le retrouve toujours par son résumé et ses tags et le renvoie dans `archived_matches` — `rlm_peek(chunk_id)` le restaure intégralement
- **Toute lecture compte comme un accès** (peek, grep et search), donc un chunk que vos recherches font remonter atteint l'immunité au lieu d'être archivé comme inutilisé

### Filets de sécurité & Routage mémoire (Hooks)
- **Hook PreCompact** : retient un compact, manuel ou automatique, quand **cette session** n'a aucun chunk depuis 15 minutes, puis demande au résumé de garder mot pour mot les réponses et décisions de l'utilisateur. Il ne crée jamais de chunk lui-même
- **Hook PostToolBatch / UserPromptSubmit / Stop** : tant qu'un compact automatique est retenu, demande à Claude de sauvegarder ; ne fait rien le reste du temps. Si la session est inactive, un hook PreCompact en arrière-plan réveille Claude pour qu'il sauvegarde
- **Hook PostToolUse (rlm_chunk)** : relie le chunk à sa session : heure dans la trace de session (lue par le hook PreCompact), `session_id` et `transcript_path` dans l'index
- **Hook PostToolUse (Edit/Write/Bash)** — *trace de session* : ajoute dans `~/.claude/rlm/sessions/<session_id>.jsonl` les chemins modifiés et le nom des programmes autorisés qu'une session lance. Jamais la ligne de commande : elle peut contenir un mot de passe
- **Hook SessionStart** — *sessions non sauvegardées* : liste les sessions passées qui ont modifié des choses et se sont terminées sans chunk ni acquittement, avec le chemin de leur transcript. Acquitter : `python3 ~/.claude/rlm/hooks/session_orphans.py --ack <session_id> "raison"`
- **Hook PostToolUse (Write/Edit)** : Détecte les écritures dans l'auto-memory de Claude Code et redirige vers RLM pour les décisions, insights et logs de session
- Philosophie user-driven : vous décidez quand chunker, le système sauvegarde avant la perte

### Recherche sémantique (optionnel)
- **Hybride BM25 + cosinus** - Combine le matching par mots-clés avec la similarité vectorielle
- **Auto-embedding** - Les nouveaux chunks sont automatiquement embeddés à la création
- **Deux providers** - Model2Vec (rapide, 256d) ou FastEmbed (précis, 384d)
- **Dégradation gracieuse** - Retombe sur BM25 pur si les dépendances sémantiques ne sont pas installées

#### Comparaison des providers (benchmark sur 108 chunks)

| | Model2Vec (défaut) | FastEmbed |
|---|---|---|
| **Modèle** | `potion-multilingual-128M` | `paraphrase-multilingual-MiniLM-L12-v2` |
| **Dimensions** | 256 | 384 |
| **Embedding 108 chunks** | 0.06s | 1.30s |
| **Latence recherche** | 0.1ms/requête | 1.5ms/requête |
| **Mémoire** | 0.1 Mo | 0.3 Mo |
| **Disque (modèle)** | ~35 Mo | ~230 Mo |
| **Qualité sémantique** | Bonne (orientée mots-clés) | Meilleure (vrai sémantique) |
| **Vitesse** | **21x plus rapide** | Référence |

Chevauchement Top-5 entre providers : ~1.6/5 (résultats différents pour 7/8 requêtes). FastEmbed capture mieux le sens sémantique, Model2Vec penche vers la similarité par mots-clés. La fusion BM25 + cosinus compense les faiblesses des deux.

**Recommandation** : Commencez avec Model2Vec (défaut). Passez à FastEmbed uniquement si vous avez besoin d'une meilleure précision sémantique et pouvez accepter un démarrage plus lent.

```bash
# Model2Vec (défaut) — rapide, ~35 Mo
pip install mcp-rlm-server[semantic]

# FastEmbed — plus précis, ~230 Mo, plus lent
pip install mcp-rlm-server[semantic-fastembed]
export RLM_EMBEDDING_PROVIDER=fastembed

# Comparer les deux providers sur vos données
python3 scripts/benchmark_providers.py

# Backfill des chunks existants (à lancer une fois après installation)
python3 scripts/backfill_embeddings.py
```

#### Vérifier la couverture des embeddings

L'embedding est au mieux : un chunk est toujours écrit, même si le provider est
indisponible. Ce chunk reste alors invisible à la recherche sémantique tant
qu'il n'a pas de vecteur — le manque est donc signalé, jamais laissé à
découvrir des semaines plus tard.

`rlm_status` alerte dès que la couverture est incomplète, nomme la raison quand
le provider n'a pas pu se charger, et affiche les dernières lignes de `rlm.log`
(journal en append-only dans votre répertoire de contexte). Pour combler un
trou :

```bash
# Dry-run d'abord : liste les chunks qui seraient vectorisés
python3 scripts/reconcile_stores.py

# Vectorise tout ce qui manque, avec sauvegardes horodatées
python3 scripts/reconcile_stores.py --apply
```

Les deux respectent `RLM_CONTEXT_DIR`. Utilisez le même
`RLM_EMBEDDING_PROVIDER` que votre serveur — le script refuse de mélanger des
dimensions de vecteurs.

### Skills Sub-Agent
- **`/rlm-analyze`** - Analyser un chunk avec un sub-agent isolé
- **`/rlm-parallel`** - Analyser plusieurs chunks en parallèle (pattern Map-Reduce du paper MIT RLM)

---

## Comparaison

| Fonctionnalité | Contexte brut | Letta/MemGPT | claude-mem | **RLM** |
|---------------|---------------|--------------|------------|---------|
| Mémoire persistante | Non | Oui | Oui | **Oui** |
| Fonctionne avec Claude Code | N/A | Non (runtime propre) | Plugin (hooks + worker) | **MCP natif + hooks** |
| Ce qui est sauvegardé | Rien | Géré par l'agent | Chaque appel d'outil, compressé par un LLM | **Ce que vous chunkez ; les sessions non sauvegardées sont signalées** |
| Appels LLM en arrière-plan | Non | Oui | Oui (par observation) | **Aucun** |
| Garde-fou avant compact | Non | N/A | N/A (capture en continu) | **Oui (`/compact` manuel bloqué sans chunk)** |
| Recherche (regex + BM25 + sémantique) | Non | Basique | Plein texte + vectoriel optionnel | **Oui** |
| Recherche floue (tolérance typos) | Non | Non | — | **Oui** |
| Support multi-projet | Non | Non | Oui | **Oui** |
| Rétention intelligente (archive/purge) | Non | Basique | — | **Oui** |
| Analyse sub-agent | Non | Non | — | **Oui** |
| Installation sans config | N/A | Complexe | Une commande | **3 lignes** |
| Support FR/EN/JA | N/A | EN uniquement | Modes multilingues | **3 langues** |
| Coût | Gratuit | Self-hosted | Usage LLM ou offre hébergée | **Gratuit** |

— = non évalué. La colonne claude-mem reflète sa documentation d'octobre 2026.

claude-mem et RLM font des paris opposés. claude-mem enregistre tout automatiquement et dépense des appels de modèle pour le compresser ; RLM ne garde que ce que vous décidez de garder, sans coût de modèle, et veille à ce qu'une session oubliée vous soit signalée au lieu d'être perdue en silence.

---

## Exemples d'utilisation

### Démarrage de session (recommandé)

```python
# Charger les règles universelles (applicables quel que soit le sujet).
# Passer un limit supérieur à votre nombre de critical — le défaut est 10, et
# un recall qui rend 10 règles sur 34 ressemble trait pour trait à un recall complet.
rlm_recall(importance="critical", limit=50)

# Charger le contexte du sujet en cours
rlm_recall(query="deployment")

# Vérifier l'état de la mémoire
rlm_status()
```

### Sauvegarder et retrouver des insights

```python
# Sauvegarder une règle universelle (chargée à chaque session)
rlm_remember("Toujours déployer LOCAL → VPS, jamais en direct",
             category="decision", importance="critical",
             tags="deploy,workflow")

# Sauvegarder un insight lié à un sujet
rlm_remember("WeasyPrint nécessite du CSS inline pour le rendu PDF",
             category="finding", importance="high",
             tags="weasyprint,pdf")

# Retrouver des insights
rlm_recall(query="source de vérité")
rlm_recall(category="decision")
rlm_recall(importance="critical", limit=50)   # toutes les règles universelles (le défaut est 10)
```

### Niveaux d'importance

| Niveau | Quand l'utiliser | Chargement |
|--------|-----------------|------------|
| `critical` | Règle universelle (s'applique quel que soit le sujet) | Chaque session |
| `high` | Règle liée à un sujet spécifique | Quand on travaille sur ce sujet |
| `medium` | Info utile, pas bloquante | Sur recherche explicite |

**Test** : "Cette règle s'applique même si on travaille sur un tout autre sujet ?" Si oui → `critical`.

### Gérer l'historique de conversation

```python
# Sauvegarder une discussion importante (typée)
rlm_chunk("Discussion sur le redesign de l'API... [contenu long]",
          summary="Décisions architecture API v2",
          tags="api,architecture",
          chunk_type="session")        # ou "snapshot", "debug"

# Chercher dans tout l'historique
rlm_search("décisions architecture API")      # Classement BM25 + sémantique
rlm_grep("authentication", fuzzy=True)         # Tolérant aux typos

# Lire un chunk spécifique
rlm_peek("2026-01-18_MonProjet_001")
```

### Organisation multi-projet

```python
# Filtrer par projet
rlm_search("problèmes de déploiement", project="MonApp")
rlm_grep("database", project="MonApp", domain="infra")

# Parcourir les sessions
rlm_sessions(project="MonApp")
```

---

## Structure du projet

```
rlm-claude/
├── src/mcp_server/
│   ├── server.py              # Serveur MCP (14 outils)
│   └── tools/
│       ├── memory.py          # Insights (remember/recall/forget)
│       ├── navigation.py      # Chunks (chunk/peek/grep/list)
│       ├── search.py          # Moteur de recherche BM25 + sémantique
│       ├── tokenizer_fr.py    # Tokenisation FR/EN
│       ├── sessions.py        # Gestion multi-sessions
│       ├── retention.py       # Cycle de vie archive/restauration/purge
│       ├── embeddings.py      # Providers d'embedding (Model2Vec, FastEmbed)
│       ├── vecstore.py        # Stockage vectoriel (.npz) pour recherche sémantique
│       ├── diagnostics.py     # Journal d'avertissements (rlm.log) — les dégradations restent visibles
│       └── fileutil.py        # I/O sécurisé (écritures atomiques, validation chemins, verrous)
│
├── hooks/                     # Hooks Claude Code
│   ├── i18n.py                # Traductions (EN/FR/JA) pour les messages des hooks
│   ├── pre_compact_chunk.py   # Garde-fou avant tout compact (hook PreCompact)
│   ├── compact_guard.py       # Session sauvegardée ? Compact retenu ?
│   ├── compact_nudge.py       # Demande à Claude de sauvegarder tant qu'un compact est retenu
│   ├── compact_wake.py        # Réveille une session inactive pour qu'elle sauvegarde (hook PreCompact)
│   ├── memory_write_redirect.py # Redirection auto-memory vers RLM (hook PostToolUse)
│   ├── reset_chunk_counter.py # Lien chunk ↔ session, avec son heure (hook PostToolUse)
│   ├── session_trace.py       # Ce qu'une session touche, métadonnées seules (hook PostToolUse)
│   ├── session_orphans.py     # Sessions non sauvegardées au démarrage, --ack (hook SessionStart)
│   └── session_common.py      # Chemins, config et mise à jour verrouillée de l'index
│
├── templates/
│   ├── hooks_settings.json    # Template de config hooks
│   ├── CLAUDE_RLM_SNIPPET.md  # Instructions CLAUDE.md
│   └── skills/                # Skills sub-agent
│
├── context/                   # Stockage (créé à l'install, git-ignored)
│   ├── session_memory.json    # Insights
│   ├── index.json             # Index des chunks
│   ├── chunks/                # Historique de conversation
│   ├── archive/               # Archives compressées (.gz)
│   ├── embeddings.npz         # Vecteurs sémantiques (Phase 8)
│   └── sessions.json          # Index des sessions
│
├── install.sh                 # Installeur en une commande
└── README.md
```

---

## Configuration

### Configuration des hooks

L'installeur configure automatiquement les hooks dans `~/.claude/settings.json` :

```json
{
  "hooks": {
    "PreCompact": [
      {
        "matcher": "manual",
        "hooks": [{ "type": "command", "command": "python3 ~/.claude/rlm/hooks/pre_compact_chunk.py" }]
      },
      {
        "matcher": "auto",
        "hooks": [
          { "type": "command", "command": "python3 ~/.claude/rlm/hooks/pre_compact_chunk.py" },
          { "type": "command", "command": "python3 ~/.claude/rlm/hooks/compact_wake.py", "asyncRewake": true, "timeout": 30 }
        ]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "mcp__rlm-server__rlm_chunk",
        "hooks": [{ "type": "command", "command": "python3 ~/.claude/rlm/hooks/reset_chunk_counter.py" }]
      },
      {
        "matcher": "Write",
        "hooks": [{ "type": "command", "command": "python3 ~/.claude/rlm/hooks/memory_write_redirect.py" }]
      },
      {
        "matcher": "Edit",
        "hooks": [{ "type": "command", "command": "python3 ~/.claude/rlm/hooks/memory_write_redirect.py" }]
      },
      {
        "matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash",
        "hooks": [{ "type": "command", "command": "python3 ~/.claude/rlm/hooks/session_trace.py" }]
      }
    ],
    "PostToolBatch": [{
      "hooks": [{ "type": "command", "command": "[ ! -d ~/.claude/rlm/compact_pending ] || python3 ~/.claude/rlm/hooks/compact_nudge.py" }]
    }],
    "UserPromptSubmit": [{
      "hooks": [{ "type": "command", "command": "[ ! -d ~/.claude/rlm/compact_pending ] || python3 ~/.claude/rlm/hooks/compact_nudge.py" }]
    }],
    "Stop": [{
      "hooks": [{ "type": "command", "command": "[ ! -d ~/.claude/rlm/compact_pending ] || python3 ~/.claude/rlm/hooks/compact_nudge.py" }]
    }],
    "SessionStart": [{
      "matcher": "",
      "hooks": [{ "type": "command", "command": "python3 ~/.claude/rlm/hooks/session_orphans.py" }]
    }]
  }
}
```

Le même bloc vit dans `templates/hooks_settings.json`, que l'installeur lit.

### Trace de session

Fichier optionnel `~/.claude/rlm/session_trace.json` (chaque clé est optionnelle) :

```json
{
  "notable_commands": ["ssh", "scp", "rsync", "psql", "kubectl", "terraform", "ansible-playbook", "deploy.sh"],
  "min_edits": 5,
  "idle_hours": 2,
  "retention_days": 30,
  "max_listed": 5,
  "block_auto_compact": true,
  "compact_checklist": ""
}
```

- `notable_commands` : programmes dont le **nom** est noté quand une session les lance (jamais les arguments). Un seul lancement suffit pour qu'une session compte.
- `min_edits` : une session compte au-delà de ce nombre d'Edit/Write.
- `idle_hours` : une session inactive depuis moins longtemps est présumée encore en cours (les sessions parallèles ne sont pas signalées).
- `retention_days` : les traces plus anciennes sont supprimées. À aligner sur `cleanupPeriodDays` de Claude Code (30 par défaut) : au-delà, le transcript a disparu et la session n'est de toute façon plus rattrapable.
- `block_auto_compact` : `false` ne garde que le contrôle du `/compact` manuel.
- `compact_checklist` : ce que Claude doit passer en revue avant le chunk, par exemple le nom d'un skill.

### Langue

Les messages des hooks sont en anglais par défaut. Utilisez `RLM_LANG=fr` pour le français ou `RLM_LANG=ja` pour le japonais :

```bash
# Option 1 : Définir globalement dans votre profil shell (~/.zshrc, ~/.bashrc)
export RLM_LANG=fr   # ou ja

# Option 2 : Définir par hook dans ~/.claude/settings.json
# Remplacer la commande par :
"command": "RLM_LANG=fr python3 ~/.claude/rlm/hooks/pre_compact_chunk.py"
```

Langues supportées : `en` (défaut), `fr`, `ja`.

### Répertoire de stockage

RLM stocke les données dans `~/.claude/rlm/context/` par défaut. Remplacer avec `RLM_CONTEXT_DIR` :

```bash
export RLM_CONTEXT_DIR=/chemin/vers/stockage/custom
```

Particulièrement utile pour les déploiements Docker (voir ci-dessous).

### Domaines personnalisés

Organisez vos chunks par sujet avec des domaines personnalisés :

```json
{
  "domains": {
    "mon_projet": {
      "description": "Domaines pour mon projet",
      "list": ["feature", "bugfix", "infra", "docs"]
    }
  }
}
```

Éditez `context/domains.json` après l'installation.

---

## Installation manuelle

### Via pip

```bash
pip install -e ".[all]"
claude mcp add rlm-server -- python3 -m mcp_server
```

### Via uv

```bash
uv tool install mcp-rlm-server[all] --python 3.12
claude mcp add rlm-server -- ~/.local/bin/mcp-rlm-server
```

### Configuration des hooks (requis pour pip et uv)

Le script `./install.sh` gère cela automatiquement. Pour les installations manuelles :

```bash
# Récupérer les scripts de hooks depuis le repo
git clone https://github.com/EncrEor/rlm-claude.git /tmp/rlm-setup

# Installer les hooks et i18n
mkdir -p ~/.claude/rlm/hooks
cp /tmp/rlm-setup/hooks/*.py ~/.claude/rlm/hooks/
chmod +x ~/.claude/rlm/hooks/*.py

# Installer les skills (optionnel)
mkdir -p ~/.claude/skills/rlm-analyze ~/.claude/skills/rlm-parallel
cp /tmp/rlm-setup/templates/skills/rlm-analyze/skill.md ~/.claude/skills/rlm-analyze/
cp /tmp/rlm-setup/templates/skills/rlm-parallel/skill.md ~/.claude/skills/rlm-parallel/

# Nettoyage
rm -rf /tmp/rlm-setup
```

Puis configurez les hooks dans `~/.claude/settings.json` (voir [Configuration des hooks](#configuration-des-hooks) ci-dessus).

### Configuration Docker

Construire l'image :

```bash
git clone https://github.com/EncrEor/rlm-claude.git
cd rlm-claude
docker build -t rlm-server .
```

Configurer Claude Code MCP pour utiliser Docker :

```bash
claude mcp add rlm-server -- docker run -i --rm -v ~/.claude/rlm/context:/data rlm-server
```

Ou manuellement dans `~/.claude/settings.json` :

```json
{
  "mcpServers": {
    "rlm-server": {
      "type": "stdio",
      "command": "docker",
      "args": ["run", "-i", "--rm", "-v", "~/.claude/rlm/context:/data", "rlm-server"]
    }
  }
}
```

L'image Docker utilise `RLM_CONTEXT_DIR=/data` en interne, et le montage de volume le mappe vers votre stockage local.

## Désinstallation

```bash
./uninstall.sh              # Interactif (choix de garder ou supprimer les données)
./uninstall.sh --keep-data  # Supprime la config RLM, garde vos chunks/insights
./uninstall.sh --all        # Supprime tout
./uninstall.sh --dry-run    # Prévisualiser ce qui serait supprimé
```

---

## Sécurité

RLM inclut des protections intégrées pour un fonctionnement sûr :

- **Prévention du path traversal** - Les IDs de chunks sont validés par une allowlist stricte (`[a-zA-Z0-9_.-&]`), et les chemins résolus sont vérifiés pour rester dans le répertoire de stockage
- **Écritures atomiques** - Tous les fichiers JSON et chunks utilisent le pattern write-to-temp-then-rename, empêchant la corruption en cas d'interruption ou de crash
- **Verrouillage fichier** - Les opérations concurrentes de lecture-modification-écriture sur les index partagés utilisent des verrous exclusifs `fcntl.flock`
- **Limites de taille** - Les chunks sont limités à 2 Mo, et la décompression gzip (restauration d'archive) est plafonnée à 10 Mo pour prévenir l'épuisement des ressources
- **Hachage SHA-256** - La déduplication de contenu utilise SHA-256 (pas MD5)

Toutes les primitives de sécurité I/O sont centralisées dans `mcp_server/tools/fileutil.py`.

---

## Dépannage

### "MCP server not found"

```bash
claude mcp list                    # Vérifier les serveurs
claude mcp remove rlm-server       # Supprimer si existe
claude mcp add rlm-server -- python3 -m mcp_server
```

### "Les hooks ne fonctionnent pas"

```bash
cat ~/.claude/settings.json | grep -A 10 "PreCompact"  # Vérifier la config hooks
ls ~/.claude/rlm/hooks/                                  # Vérifier les hooks installés
```

---

## Roadmap

- [x] **Phase 1** : Outils mémoire (remember/recall/forget/status)
- [x] **Phase 2** : Outils navigation (chunk/peek/grep/list)
- [x] **Phase 3** : Auto-chunking + skills sub-agent
- [x] **Phase 4** : Production (auto-résumé, dédup, suivi d'accès)
- [x] **Phase 5** : Avancé (recherche BM25, grep flou, multi-sessions, rétention)
- [x] **Phase 6** : Production-ready (tests, CI/CD, PyPI)
- [x] **Phase 7** : Inspiré MAGMA (filtrage temporel, extraction d'entités)
- [x] **Phase 8** : Recherche sémantique hybride (BM25 + cosinus, Model2Vec)
- [x] **Phase 9** : Chunking typé — paramètre `chunk_type` (snapshot/session/debug/redirection insight)
- [x] **Phase 10** : Cohabitation auto-memory/RLM — hook Write/Edit redirige l'auto-memory vers RLM + i18n japonais
- [x] **Phase 11** : Filets de sécurité — garde-fou PreCompact v2, recall trié par importance avec troncature signalée, trace de session + rapport des sessions non sauvegardées
- [x] **Phase 12** : Compact automatique retenu tant que la session n'est pas sauvegardée — rappel pendant un tour, réveil si elle est inactive, sécurité avant la limite du modèle

Voir [ROADMAP.md](ROADMAP.md) pour les détails.

---

## Inspiré par

### Articles de recherche
- [Paper RLM (MIT CSAIL)](https://arxiv.org/abs/2512.24601) - Zhang et al., Dec 2025 - "Recursive Language Models" — architecture fondatrice (chunk/peek/grep, analyse sub-agent)
- [MAGMA (arXiv:2601.03236)](https://arxiv.org/abs/2601.03236) - Jan 2026 - "Memory-Augmented Generation with Memory Agents" — filtrage temporel, extraction d'entités (Phase 7)

### Bibliothèques & outils
- [Model2Vec](https://github.com/MinishLab/model2vec) - Embeddings statiques pour recherche sémantique rapide (Phase 8)
- [BM25S](https://github.com/xhluca/bm25s) - Implémentation BM25 rapide en Python pur (Phase 5)
- [FastEmbed](https://github.com/qdrant/fastembed) - Embeddings ONNX, provider optionnel (Phase 8)
- [Letta/MemGPT](https://github.com/letta-ai/letta) - Framework mémoire pour agents IA — inspiration initiale

### Standards & plateforme
- [MCP Specification](https://modelcontextprotocol.io/specification) - Model Context Protocol
- [Claude Code Hooks](https://docs.anthropic.com/claude-code/hooks) - Hooks PreCompact / PostToolUse

---

## Contribuer

### Traductions

Le dépôt est maintenu en anglais. Les fichiers destinés aux utilisateurs peuvent être traduits dans votre langue :

| Fichier | Rôle | Traductions bienvenues |
|---------|------|----------------------|
| `README.md` | Documentation principale | `README.xx.md` (ex : `README.fr.md`, `README.ja.md`) |
| `templates/CLAUDE_RLM_SNIPPET.md` | Instructions CLAUDE.md | `CLAUDE_RLM_SNIPPET.xx.md` |

Le code, les commentaires et les messages de commit restent en anglais.

---

## Auteurs

- Ahmed MAKNI ([@EncrEor](https://github.com/EncrEor))
- Claude Opus 4.6 (R&D conjointe)

## Licence

MIT License - voir [LICENSE](LICENSE)
