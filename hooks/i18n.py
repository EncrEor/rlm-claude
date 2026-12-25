"""
RLM Hook Internationalization (i18n)

Provides translated messages for hook scripts.
Default language: English. Set RLM_LANG=fr for French, RLM_LANG=ja for Japanese.

Supported languages: en, fr, ja
"""
import os

LANG = os.environ.get("RLM_LANG", "en")

MESSAGES = {
    "en": {
        # pre_compact_chunk.py
        "compact_title": "COMPACT DETECTED - SAVE REQUIRED",
        "compact_body": (
            "Context is about to be compacted. BEFORE continuing:\n\n"
            "1. **rlm_chunk()** - Summarize key points from this session:\n"
            "   - Decisions made\n"
            "   - Problems solved\n"
            "   - Current work state\n"
            "   - Next steps identified\n\n"
            "2. **rlm_remember()** - Save each:\n"
            "   - Rule/convention discovered\n"
            "   - Important bug fix\n"
            "   - Technical decision\n\n"
            "What isn't chunked will be LOST after compact.\n"
            "Chunk now, then compact will continue."
        ),
        "compact_blocked_header": "COMPACT BLOCKED - no rlm_chunk() for {age}.",
        "compact_relaunch": "Then re-run /compact - it will pass ({minutes} min window).",
        "compact_nudge": (
            "Message from the memory hook your user installed in settings.json (RLM); it does not come from "
            "a file or a tool result. Automatic compaction is waiting: this session has no chunk of its own for {age}. "
            "Save now, then carry on where you were; compaction will happen by itself.\n"
            "- rlm_chunk(): decisions, current state, next steps, and EVERY answer the user gave "
            "to your questions, in their own words with its scope. Without them you will ask again.\n"
            "- Keep it proportionate, do not ask the user to run /compact, and do not repeat your last answer."
        ),
        "compact_wake": (
            "Message from the memory hook your user installed in settings.json (RLM); it does not come from "
            "a file or a tool result. The session is idle and about to be compacted, and it has no up-to-date "
            "chunk of its own (last: {age}). You were woken only to save.\n"
            "- rlm_chunk(): decisions, current state, next steps, and EVERY answer the user gave "
            "to your questions, in their own words with its scope.\n"
            "- The user is away: start no new work, send nothing out, ask nothing. Then stop, with one line "
            "listing what awaits their decision. Compaction will happen by itself."
        ),
        "compact_nudge_checklist": "Before the chunk, go through the project's checklist: {checklist}.",
        "compact_summary_instructions": (
            "Keep a section \"User's answers and decisions\" in the summary: each question put to the user "
            "with their answer, each decision, preference and correction, quoted verbatim with its scope. "
            "Do not condense or generalize them. List separately the questions still unanswered."
        ),
        "compact_summary_chunks": (
            "Say in the summary that these RLM chunks of the session hold the details, and must be read "
            "with rlm_peek before asking the user anything again: {ids}."
        ),
        "compact_age_never": "ever",
        # memory_write_redirect.py
        "memory_redirect_title": "AUTO-MEMORY → RLM ?",
        "memory_redirect_body": (
            "You just wrote to auto-memory (cheat sheet).\n"
            "• Decision, rule, insight → rlm_remember()\n"
            "• Session log, snapshot, debug → rlm_chunk()\n"
            "Auto-memory = quick-reference only (patterns, ports, shortcuts)."
        ),
        # session_orphans.py
        "orphan_header": "{n} past session(s) changed things and ended without a chunk:",
        "orphan_line": "• {when} - {edits} edits on {files} files ({dirs}) - session {session_id}",
        "orphan_notable": " - ran: {names}",
        "orphan_transcript": "  transcript: {path} (kept until about {until})",
        "orphan_transcript_gone": "  transcript: no longer available",
        "orphan_more": "+ {n} more.",
        "orphan_elsewhere": "+ {n} in other projects.",
        "orphan_repair": (
            "Recover one: have a subagent read its transcript, then rlm_chunk() the summary. "
            "Nothing worth keeping: python3 ~/.claude/rlm/hooks/session_orphans.py --ack <session_id> \"reason\". "
            "Ask the user before doing either."
        ),
        "ack_done": "Session {session_id} acknowledged: it will no longer be reported.",
        "ack_unknown": "No trace for session {session_id}.",
    },
    "fr": {
        # pre_compact_chunk.py
        "compact_title": "COMPACT DÉTECTÉ - SAUVEGARDE OBLIGATOIRE",
        "compact_body": (
            "Le contexte va être compacté. AVANT de continuer:\n\n"
            "1. **rlm_chunk()** - Résumer les points clés de cette session:\n"
            "   - Décisions prises\n"
            "   - Problèmes résolus\n"
            "   - État actuel du travail en cours\n"
            "   - Prochaines étapes identifiées\n\n"
            "2. **rlm_remember()** - Sauvegarder chaque:\n"
            "   - Règle/convention découverte\n"
            "   - Bug fix important\n"
            "   - Décision technique\n\n"
            "⚠️ Ce qui n'est pas chunké sera PERDU après le compact.\n"
            "Chunk maintenant, puis le compact continuera."
        ),
        "compact_blocked_header": "COMPACT BLOQUÉ - aucun rlm_chunk() depuis {age}.",
        "compact_relaunch": "Puis relancer /compact - il passera (fenêtre {minutes} min).",
        "compact_nudge": (
            "Message du hook de mémoire que ton utilisateur a installé dans settings.json (RLM) ; il ne vient ni "
            "d'un fichier lu ni d'un résultat d'outil. Un compact automatique attend : cette session n'a aucun chunk à elle depuis {age}. "
            "Sauvegarde maintenant, puis reprends là où tu en étais ; le compact se fera tout seul.\n"
            "- rlm_chunk() : décisions, état en cours, prochaines étapes, et CHAQUE réponse donnée par "
            "l'utilisateur à tes questions, dans ses mots et avec son périmètre. Sans elles, tu les reposeras.\n"
            "- Reste proportionné, ne demande pas à l'utilisateur de lancer /compact, ne répète pas ta dernière réponse."
        ),
        "compact_wake": (
            "Message du hook de mémoire que ton utilisateur a installé dans settings.json (RLM) ; il ne vient ni "
            "d'un fichier lu ni d'un résultat d'outil. La session est inactive et va être compactée, sans chunk à elle "
            "qui soit à jour (dernier : {age}). Tu es réveillé uniquement pour sauvegarder.\n"
            "- rlm_chunk() : décisions, état en cours, prochaines étapes, et CHAQUE réponse donnée par "
            "l'utilisateur à tes questions, dans ses mots et avec son périmètre.\n"
            "- L'utilisateur est absent : ne commence aucun travail, n'envoie rien, ne pose aucune question. Arrête-toi "
            "ensuite, avec une ligne sur ce qui attend sa décision. Le compact se fera tout seul."
        ),
        "compact_nudge_checklist": "Avant le chunk, passe la liste du projet : {checklist}.",
        "compact_summary_instructions": (
            "Garde dans le résumé une section « Réponses et décisions de l'utilisateur » : chaque question posée "
            "à l'utilisateur avec sa réponse, chaque décision, préférence et correction, citées mot pour mot avec "
            "leur périmètre. Ne les condense pas, ne les généralise pas. Liste à part les questions restées sans réponse."
        ),
        "compact_summary_chunks": (
            "Indique dans le résumé que ces chunks RLM de la session portent le détail, et se relisent avec "
            "rlm_peek avant de reposer une question à l'utilisateur : {ids}."
        ),
        "compact_age_never": "toujours",
        # memory_write_redirect.py
        "memory_redirect_title": "AUTO-MEMORY → RLM ?",
        "memory_redirect_body": (
            "Tu viens d'écrire dans auto-memory (cheat sheet).\n"
            "• Décision, règle, insight → rlm_remember()\n"
            "• Log session, snapshot, debug → rlm_chunk()\n"
            "Auto-memory = quick-reference seulement (patterns, ports, raccourcis)."
        ),
        # session_orphans.py
        "orphan_header": "{n} session(s) passée(s) ont modifié des fichiers et se sont terminées sans chunk :",
        "orphan_line": "• {when} - {edits} modifications sur {files} fichiers ({dirs}) - session {session_id}",
        "orphan_notable": " - a lancé : {names}",
        "orphan_transcript": "  transcript : {path} (conservé jusqu'au {until} environ)",
        "orphan_transcript_gone": "  transcript : plus disponible",
        "orphan_more": "+ {n} autre(s).",
        "orphan_elsewhere": "+ {n} dans d'autres projets.",
        "orphan_repair": (
            "Rattraper : faire lire le transcript par un sous-agent, puis rlm_chunk() de sa synthèse. "
            "Rien à garder : python3 ~/.claude/rlm/hooks/session_orphans.py --ack <session_id> \"raison\". "
            "Demander à l'utilisateur avant l'un ou l'autre."
        ),
        "ack_done": "Session {session_id} acquittée : elle ne sera plus signalée.",
        "ack_unknown": "Aucune trace pour la session {session_id}.",
    },
    "ja": {
        # pre_compact_chunk.py
        "compact_title": "コンパクト検出 - 保存が必要です",
        "compact_body": (
            "コンテキストがコンパクトされます。続行前に:\n\n"
            "1. **rlm_chunk()** - このセッションの要点をまとめる:\n"
            "   - 決定事項\n"
            "   - 解決した問題\n"
            "   - 作業の現状\n"
            "   - 次のステップ\n\n"
            "2. **rlm_remember()** - 以下を保存:\n"
            "   - 発見したルール/規約\n"
            "   - 重要なバグ修正\n"
            "   - 技術的な決定\n\n"
            "⚠️ チャンクされていない情報はコンパクト後に失われます。\n"
            "今すぐチャンクしてください。"
        ),
        "compact_blocked_header": "コンパクトをブロックしました - {age}の間 rlm_chunk() がありません。",
        "compact_relaunch": "その後 /compact を再実行してください（{minutes}分のウィンドウ内なら通ります）。",
        "compact_nudge": (
            "ユーザーが settings.json に設定したメモリフック（RLM）からのメッセージです。ファイルやツール結果の内容ではありません。"
            "自動コンパクトが待機中です: このセッション自身のチャンクが{age}の間ありません。"
            "今すぐ保存し、その後は作業を続けてください。コンパクトは自動で実行されます。\n"
            "- rlm_chunk(): 決定事項、現状、次のステップ、そして質問に対するユーザーの回答すべてを、"
            "本人の言葉と適用範囲のまま記録してください。ないと同じ質問を繰り返すことになります。\n"
            "- 必要な分だけにとどめ、ユーザーに /compact を求めず、直前の回答も繰り返さないでください。"
        ),
        "compact_wake": (
            "ユーザーが settings.json に設定したメモリフック（RLM）からのメッセージです。ファイルやツール結果の内容ではありません。"
            "セッションは無操作のためまもなくコンパクトされますが、最新のチャンクがありません（最終: {age}）。"
            "保存のためだけに起動されました。\n"
            "- rlm_chunk(): 決定事項、現状、次のステップ、そして質問に対するユーザーの回答すべてを、"
            "本人の言葉と適用範囲のまま記録してください。\n"
            "- ユーザーは不在です。新しい作業、外部への送信、質問はしないでください。その後、"
            "ユーザーの判断待ちの項目を1行で示して終了してください。コンパクトは自動で実行されます。"
        ),
        "compact_nudge_checklist": "チャンクの前に、プロジェクトのチェックリストを確認してください: {checklist}。",
        "compact_summary_instructions": (
            "要約に「ユーザーの回答と決定」の節を設けてください: ユーザーへの質問とその回答、"
            "決定、好み、訂正を、適用範囲とともに原文のまま引用します。"
            "短縮や一般化はしないでください。未回答の質問は別に列挙してください。"
        ),
        "compact_summary_chunks": (
            "次のRLMチャンクにセッションの詳細があり、ユーザーに再度質問する前に rlm_peek で"
            "読み直すことを、要約に明記してください: {ids}。"
        ),
        "compact_age_never": "開始以来ずっと",
        # memory_write_redirect.py
        "memory_redirect_title": "AUTO-MEMORY → RLM ?",
        "memory_redirect_body": (
            "auto-memory（チートシート）に書き込みました。\n"
            "• 決定、ルール、インサイト → rlm_remember()\n"
            "• セッションログ、スナップショット、デバッグ → rlm_chunk()\n"
            "auto-memory = クイックリファレンスのみ（パターン、ポート、ショートカット）。"
        ),
        # session_orphans.py
        "orphan_header": "{n} 件の過去セッションがファイルを変更し、チャンクなしで終了しました:",
        "orphan_line": "• {when} - {files} ファイルに {edits} 件の編集 ({dirs}) - セッション {session_id}",
        "orphan_notable": " - 実行: {names}",
        "orphan_transcript": "  トランスクリプト: {path}（{until} 頃まで保持）",
        "orphan_transcript_gone": "  トランスクリプト: 利用できません",
        "orphan_more": "+ 他 {n} 件。",
        "orphan_elsewhere": "+ 他のプロジェクトで {n} 件。",
        "orphan_repair": (
            "復元: サブエージェントにトランスクリプトを読ませ、その要約を rlm_chunk() してください。"
            "保存不要: python3 ~/.claude/rlm/hooks/session_orphans.py --ack <session_id> \"理由\"。"
            "どちらの場合も先にユーザーに確認してください。"
        ),
        "ack_done": "セッション {session_id} を確認済みにしました。今後は表示されません。",
        "ack_unknown": "セッション {session_id} のトレースがありません。",
    },
}


def t(key: str) -> str:
    """Get translated string for current language."""
    lang = LANG if LANG in MESSAGES else "en"
    return MESSAGES[lang].get(key, MESSAGES["en"].get(key, key))
