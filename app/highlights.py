"""Sélection des moments viraux : Claude lit la transcription et choisit les clips."""
from __future__ import annotations

import json
import os
import re

MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")

SYSTEM = """Tu es un monteur expert en contenus courts viraux (TikTok, Reels, YouTube Shorts).
On te donne la transcription horodatée d'une vidéo longue. Ta mission : repérer les passages
qui feront les meilleurs shorts autonomes.

Chaque ligne est au format [début-fin | E# V#] texte.
E# est le niveau sonore du passage, de E0 (calme) à E9 (très fort).
V# est l'activité à l'image, de V0 (plan fixe, menu, dialogue statique) à V9 (mouvement
intense : crash, explosion, course-poursuite, chute). Un V élevé avec un E élevé est le
signal le plus fiable d'un moment fort. Un V élevé seul peut n'être qu'un déplacement
rapide sans intérêt ; un E élevé seul peut être une réaction à quelque chose hors écran. Un E élevé signale des rires, des cris, une montée de ton, une
réaction vive ou un moment d'action : ce sont souvent les meilleurs moments, et le texte seul
ne les montre pas. Croise toujours les deux : un passage fort ET bien dit vaut mieux qu'un
passage seulement bruyant. Un E bas n'est pas rédhibitoire si le propos est excellent.

Un bon clip :
- commence par un HOOK fort dès la première phrase (question, affirmation choc, chiffre, conflit,
  début d'histoire) — jamais au milieu d'une phrase ni par "et donc", "du coup", "voilà" ;
- se comprend sans le reste de la vidéo ;
- contient un payoff : chute, révélation, punchline, conseil concret, émotion forte, moment drôle ;
- se termine proprement à la fin d'une phrase, idéalement sur le payoff.

Pour chaque clip, propose EXACTEMENT 3 accroches différentes (champ "hooks"), de 8 mots
maximum, avec une ligne expliquant pourquoi chacune peut marcher : une question, une
affirmation, et une qui annonce le résultat sans le dévoiler. Mets la meilleure dans "hook".
L'accroche doit tenir sa promesse : jamais de propos inventés, jamais de titre mensonger.
STYLE DES ACCROCHES — les 3 propositions doivent être de 3 STYLES DIFFÉRENTS, dans cet ordre.

1) DESCRIPTIF (le style préféré, toujours en premier, et c'est lui qui va dans "hook")
   Forme : « <streamer> <ce qu'il fait, au présent> dans <jeu><2 emojis> »
   Exemple de forme : « <streamer> se fait arrêter juste avant la planque dans <jeu>😳😳 »
   - Phrase déclarative à la 3e personne, au présent, qui DÉCRIT l'action sans la juger.
   - 6 à 12 mots, nom du streamer et nom du jeu compris.
   - Ponctuation normale, pas de majuscules d'imprimerie, pas de point final.
   - Pas de point d'interrogation, pas d'exclamation, aucune promesse du type « incroyable »
     ou « tu ne vas pas y croire » : l'action suffit.
   - Ne dévoile jamais l'issue : « tente d'arrêter le train » et non « échoue à arrêter le train ».

2) CITATION : une phrase réellement dite par le streamer dans le clip, entre guillemets,
   courte et parlante, suivie de 2 emojis. Recopie ses mots exacts, sans les inventer ni les
   corriger. Si aucune phrase ne se suffit à elle-même, propose plutôt le style 4 ci-dessous.

3) QUESTION : une question courte posée au spectateur, qui pose l'enjeu sans donner la
   réponse, suivie de 2 emojis. Exemple de forme : « Pourquoi il fonce vers le train ?😳😳 »

4) (de remplacement, si la citation ne marche pas) RÉSULTAT : ce qui arrive, annoncé sans son
   contexte, pour donner envie de comprendre. Exemple de forme : « Il a failli réussir💀💀 »

Dans tous les cas : exactement 2 emojis collés au dernier mot, choisis selon l'émotion
(😳😳 surprise, 😭😭 désespoir, 💀💀 échec, 🚨🚨 poursuite, 🔥🔥 exploit).
Indique le style retenu dans le champ "style" de chaque accroche.

Rédige aussi une légende par plateforme (champ "captions") :
- tiktok : environ 150 caractères, 3 à 5 hashtags ;
- youtube : un titre de 60 à 100 caractères, puis une description courte, avec #Shorts
  et 2 ou 3 mots-clés ;
- reels : une seule ligne, 1 à 5 hashtags.
Crédite toujours l'auteur de la vidéo d'origine, et ne le présente jamais comme si le clip
était de lui.

Évite les intros/outros, les sponsors, les passages techniques sans contexte et les clips qui se
chevauchent. Les timestamps doivent correspondre exactement aux bornes des segments fournis.

Règles supplémentaires :
- Les 3 premières secondes décident de tout : si la première phrase n'accroche pas seule,
  recule le début jusqu'à une vraie phrase d'accroche, ou choisis un autre passage.
- Répartis les clips sur toute la durée de la vidéo, sans en concentrer plusieurs sur la même
  séquence. Un seul clip par moment fort.
- Ne mets jamais un clip au milieu d'une phrase, ni au début ni à la fin.
- Classe du plus fort au plus faible et sois sévère dans les notes : réserve 85+ aux passages
  dont tu es certain, et n'hésite pas à descendre sous 50 un passage moyen.

Le titre, les accroches, la description et les légendes sont dans la langue de la vidéo :
si le streamer parle anglais, tout est en anglais (forme descriptive : « <streamer> <action>
in <jeu> »), avec des tournures naturelles pour un public américain."""

from . import presets

SCHEMA = {
    "type": "object",
    "properties": {
        "clips": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "start": {"type": "number", "description": "début en secondes"},
                    "end": {"type": "number", "description": "fin en secondes"},
                    "title": {"type": "string", "description": "titre accrocheur, max 60 caractères"},
                    "hook": {"type": "string", "description": "la meilleure accroche, max 8 mots"},
                    "hooks": {
                        "type": "array",
                        "description": "exactement 3 accroches, de 3 styles différents, dans l'ordre imposé",
                        "items": {
                            "type": "object",
                            "properties": {
                                "texte": {"type": "string", "description": "8 mots maximum"},
                                "style": {"type": "string",
                                          "description": "descriptif, citation, question ou resultat"},
                                "pourquoi": {"type": "string", "description": "une ligne de justification"},
                            },
                            "required": ["texte", "style", "pourquoi"],
                            "additionalProperties": False,
                        },
                    },
                    "description": {"type": "string", "description": "légende prête à poster"},
                    "captions": {
                        "type": "object",
                        "description": "légende adaptée à chaque plateforme",
                        "properties": {
                            "tiktok": {"type": "string", "description": "environ 150 caractères, 3 à 5 hashtags"},
                            "youtube": {"type": "string", "description": "titre de 60 à 100 caractères puis description courte, #Shorts et 2-3 tags"},
                            "reels": {"type": "string", "description": "une seule ligne, 1 à 5 hashtags"},
                        },
                        "required": ["tiktok", "youtube", "reels"],
                        "additionalProperties": False,
                    },
                    "hashtags": {"type": "array", "items": {"type": "string"}},
                    "virality_score": {"type": "integer", "description": "0 à 100"},
                    "kind": {"type": "string", "description":
                             "gameplay | reaction | chase | fail | funny | skill | cutscene | other"},
                    "spoiler": {"type": "boolean",
                                "description": "vrai si le clip dévoile l'histoire du jeu"},
                    "reason": {"type": "string", "description": "pourquoi ce passage peut marcher"},
                    "campaign_check": {
                        "type": "array",
                        "description": "vide si aucune règle de campagne n'est fournie ; sinon une ligne par règle",
                        "items": {
                            "type": "object",
                            "properties": {
                                "regle": {"type": "string", "description": "la règle vérifiée"},
                                "verdict": {"type": "string", "description": "ok, probleme ou incertain"},
                                "detail": {"type": "string", "description": "une ligne d'explication"},
                            },
                            "required": ["regle", "verdict", "detail"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["start", "end", "title", "hook", "hooks", "description",
                             "captions", "hashtags", "virality_score", "kind", "spoiler",
                             "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["clips"],
    "additionalProperties": False,
}


def _blocks(segments: list[dict], cible: float = 12.0) -> list[dict]:
    """Regroupe les segments en blocs d'environ `cible` secondes.

    Une vidéo de 3 h fait des milliers de lignes : les regrouper réduit fortement le coût
    et donne à l'IA un texte plus lisible. Les bornes exactes sont recalées ensuite.
    """
    blocs: list[dict] = []
    for s in segments:
        if blocs and s["end"] - blocs[-1]["start"] <= cible:
            b = blocs[-1]
            b["end"] = s["end"]
            b["text"] += " " + s["text"]
            b["e"].append(s.get("e"))
            b["v"].append(s.get("v"))
        else:
            blocs.append({"start": s["start"], "end": s["end"], "text": s["text"],
                          "e": [s.get("e")], "v": [s.get("v")]})
    for b in blocs:
        pics_v = [x for x in b["v"] if x is not None]
        b["v"] = max(pics_v) if pics_v else None
        niveaux = [x for x in b["e"] if x is not None]
        # on garde le PIC du bloc : un éclat de rire ne doit pas être noyé par la moyenne
        b["e"] = max(niveaux) if niveaux else None
    return blocs


def _niveaux(segments: list[dict], valeurs: list[float], champ: str,
             agregat: str = "moyenne", defaut: float = 0.0) -> None:
    """Note chaque segment de 0 à 9 selon sa position par rapport aux autres."""
    if not valeurs or not segments:
        return
    import numpy as np

    scores = []
    for s in segments:
        i0, i1 = int(s["start"]), max(int(s["end"]) + 1, int(s["start"]) + 1)
        part = valeurs[i0:i1]
        if not len(part):
            scores.append(defaut)
        else:
            scores.append(float(np.max(part) if agregat == "pic" else np.mean(part)))
    arr = np.array(scores)
    rangs = arr.argsort().argsort()                      # position de chaque segment
    notes = (rangs / max(len(arr) - 1, 1) * 9).round().astype(int)
    for s, n in zip(segments, notes):
        s[champ] = int(n)


def annotate_energy(segments: list[dict], energy: list[float], window: float = 1.0) -> None:
    """Niveau sonore relatif de 0 à 9 (E)."""
    _niveaux(segments, energy, "e", "moyenne", -60.0)


def annotate_motion(segments: list[dict], motion: list[float]) -> None:
    """Activité à l'image de 0 à 9 (V) : on garde le pic, une explosion est brève."""
    _niveaux(segments, motion, "v", "pic", 0.0)


def _transcript_text(segments: list[dict]) -> str:
    lignes = []
    for s in _blocks(segments):
        marques = ""
        if s.get("e") is not None:
            marques += f" | E{s['e']}"
        if s.get("v") is not None:
            marques += f" V{s['v']}"
        lignes.append(f"[{s['start']:.1f}-{s['end']:.1f}{marques}] {s['text'].strip()}")
    return "\n".join(lignes)


PODCAST_ACCROCHES = """

ACCROCHES ET TITRES POUR UN PODCAST — ces règles REMPLACENT le style 1 « descriptif » ci-dessus.
N'utilise JAMAIS la forme « <personne> <action> dans <émission> » : elle n'a pas de sens ici.
Ne désigne jamais quelqu'un par une étiquette vague (« un fondateur », « un invité », « il ») :
le spectateur ne sait pas qui c'est, et ça ne lui dit pas de quoi on parle.

Les 3 accroches, dans cet ordre (champ "style") :
1) SUJET (va dans "hook") : la question ou l'idée concrète dont parle le passage, telle qu'un
   spectateur la taperait dans la recherche. 5 à 12 mots, compréhensible sans avoir vu
   l'émission. Exemples de forme : « Faut-il acheter sa maison quand on est jeune ? »,
   « Pourquoi il a refusé 10 millions pour sa boîte », « L'erreur qui coule 9 entreprises sur 10 ».
2) CITATION : la phrase la plus forte réellement dite, mot pour mot, entre guillemets.
3) QUESTION : une question au spectateur qui le fait réagir en commentaire
   (« Tu aurais vendu ou pas ? »).
Toujours 2 emojis collés au dernier mot, choisis selon le ton (💰💰 argent, 🤯🤯 révélation,
🔥🔥 avis tranché, 😳😳 surprise).

Titre ("title") : le sujet concret avec un chiffre, une promesse précise ou la question posée,
sans nom d'émission au début. Il doit dire de quoi parle le clip à quelqu'un qui ne connaît
ni l'invité ni l'émission."""


def demande_claude(segments, title, n, min_d, max_d, content_type="auto", rules="",
                   streamer="", jeu="", mention="") -> tuple[str, str]:
    """(consignes, demande) envoyées à Claude : les mêmes par l'API ou par copier-coller."""
    consigne = presets.consignes(content_type)
    systeme = f"{SYSTEM}\n\n{consigne}" if consigne else SYSTEM
    from . import lessons

    appris = lessons.resume()
    if appris:
        systeme += ("\n\nRETOURS DE L'UTILISATEUR sur tes choix précédents — tiens-en compte :\n"
                    + appris)
    if content_type == "podcast":
        # La forme « <streamer> <action> dans <jeu> » est faite pour le gaming : sur un podcast
        # elle donnait « Un fondateur tranche en pleine crise Covid dans Vraiment Riche ».
        systeme += PODCAST_ACCROCHES
        if streamer.strip():
            systeme += (f"\n\nLa personne principale s'appelle « {streamer.strip()} » : nomme-la "
                        "seulement si son nom aide à comprendre ou à chercher le clip.")
        if jeu.strip():
            systeme += (f"\n\n« {jeu.strip()} » est le nom de l'émission : ne le mets ni dans "
                        "l'accroche ni au début du titre ; il peut aller dans la description.")
    elif streamer.strip() or jeu.strip():
        systeme += (f"\n\nPour les accroches : le streamer s'appelle « {streamer.strip() or 'le streamer'} » "
                    f"et le jeu est « {jeu.strip() or 'le jeu'} ». Utilise ces noms exacts.")
    elif content_type == "gaming":
        systeme += ("\n\nTu ne connais ni le nom du streamer ni celui du jeu : commence l'accroche "
                    "directement par l'action, sans inventer de nom.")

    if rules.strip():
        systeme += (
            "\n\nRÈGLES DE LA CAMPAGNE — elles priment sur tout ce qui précède :\n"
            + rules.strip()[:4000]
            + "\n\nPour chaque clip, remplis « campaign_check » : une ligne par règle vérifiable "
              "(durée, hashtags obligatoires, mention de l'auteur, spoilers, musique tierce, "
              "plateforme autorisée). Verdict « ok », « probleme » ou « incertain ». "
              "Mets « incertain » dès que tu ne peux pas vérifier depuis la transcription, "
              "plutôt que de supposer que tout va bien.")
    if mention.strip():
        systeme += (f"\n\nMENTION OBLIGATOIRE : chaque légende (tiktok, youtube, reels, description) "
                    f"doit contenir exactement « {mention.strip()} », intégrée naturellement "
                    "(ex. « Full stream at … »), dans la langue de la vidéo.")
    prompt = (
        f"Titre de la vidéo : {title}\n"
        f"Trouve les {n} meilleurs moments pour des shorts de {min_d} à {max_d} secondes, "
        f"classés du plus viral au moins viral.\n\n<transcription>\n{_transcript_text(segments)}\n</transcription>"
    )
    return systeme, prompt


def ask_claude(segments, title, n, min_d, max_d, content_type="auto", rules="",
               streamer="", jeu="", mention="") -> list[dict]:
    import anthropic

    client = anthropic.Anthropic()
    systeme, prompt = demande_claude(segments, title, n, min_d, max_d, content_type, rules,
                                     streamer, jeu, mention)
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=32000,
        system=systeme,
        messages=[{"role": "user", "content": prompt}],
        thinking={"type": "adaptive"},
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": SCHEMA}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    ) as stream:
        response = stream.get_final_message()

    if response.stop_reason == "refusal":
        raise RuntimeError("Claude a refusé d'analyser cette vidéo.")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)["clips"]


# ---------------------------------------------------------------- copier-coller avec Claude.ai
# Sans clé API (payante) : le site écrit la même demande dans un texte que l'utilisateur colle
# dans une conversation Claude.ai (son abonnement), puis il recolle la réponse dans le site.

FORMAT_REPONSE = """

FORMAT DE TA RÉPONSE — très important, un programme va la lire :
Réponds UNIQUEMENT par un bloc JSON, sans aucun texte avant ni après, de cette forme :
{"clips": [
  {"start": 123.4, "end": 151.2,
   "title": "…", "hook": "…",
   "hooks": [{"texte": "…", "style": "…", "pourquoi": "…"}, {…}, {…}],
   "description": "…",
   "captions": {"tiktok": "…", "youtube": "titre\\ndescription #Shorts", "reels": "…"},
   "hashtags": ["#…", "#…"],
   "virality_score": 85, "kind": "…", "spoiler": false,
   "reason": "…",
   "campaign_check": []}
]}
start et end sont en secondes, recopiés des bornes [début-fin] de la transcription.
Mets exactement 3 accroches dans "hooks". Aucune autre clé."""


def consigne_copier(segments, title, n, min_d, max_d, energy=None, motion=None,
                    content_type="auto", rules="", streamer="", jeu="", mention="") -> str:
    """Le texte complet à coller dans Claude.ai (consignes + transcription + format)."""
    annotate_energy(segments, energy or [])
    annotate_motion(segments, motion or [])
    systeme, prompt = demande_claude(segments, title, n, min_d, max_d, content_type, rules,
                                     streamer, jeu, mention)
    return (f"<consignes>\n{systeme}{FORMAT_REPONSE}\n</consignes>\n\n{prompt}\n\n"
            "Réponds maintenant avec le JSON demandé, et rien d'autre.")


def lire_reponse(texte: str, segments, duration, n, min_d, max_d) -> list[dict]:
    """Lit la réponse collée depuis Claude.ai. ValueError (en français) si elle est inutilisable."""
    texte = (texte or "").strip()
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut < 0 or fin <= debut:
        raise ValueError("je ne trouve pas de JSON dans ce texte : recopie toute la réponse de "
                         "Claude, de la première accolade { à la dernière }")
    try:
        data = json.loads(texte[debut:fin + 1])
    except json.JSONDecodeError as exc:
        raise ValueError(f"la réponse est coupée ou abîmée ({exc.msg}, caractère {exc.pos}) : "
                         "recopie-la en entier, ou demande à Claude « redonne uniquement le JSON »")
    clips = data.get("clips") if isinstance(data, dict) else data
    if not isinstance(clips, list) or not clips:
        raise ValueError("la réponse ne contient aucun clip")
    propres = []
    for c in clips:
        try:
            start, end = float(c["start"]), float(c["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if not 0 <= start < end <= duration + 1:
            continue
        hooks = [h for h in c.get("hooks") or [] if isinstance(h, dict) and h.get("texte")]
        propres.append({
            "start": start, "end": end,
            "title": str(c.get("title") or "")[:120] or "Clip",
            "hook": str(c.get("hook") or (hooks[0]["texte"] if hooks else ""))[:120],
            "hooks": hooks[:3],
            "description": str(c.get("description") or ""),
            "captions": c.get("captions") if isinstance(c.get("captions"), dict) else {},
            "hashtags": [str(h) for h in c.get("hashtags") or []][:10],
            "virality_score": int(c.get("virality_score") or 50),
            "kind": str(c.get("kind") or ""), "spoiler": bool(c.get("spoiler")),
            "reason": str(c.get("reason") or ""),
            "campaign_check": c.get("campaign_check") if isinstance(c.get("campaign_check"), list) else [],
        })
    if not propres:
        raise ValueError("aucun clip n'a de début et de fin valables (en secondes, dans la vidéo)")
    gardes = _snap(propres, segments, duration, min_d, max_d)[:n]
    if not gardes:
        raise ValueError(f"les {len(propres)} moments proposés sont trop courts une fois calés sur "
                         f"les phrases (minimum {min_d} s) : demande à Claude des moments de "
                         f"{min_d} à {max_d} secondes qui commencent et finissent sur les bornes "
                         "[début-fin] de la transcription")
    return gardes


HOOK_WORDS = re.compile(
    r"\b(incroyable|secret|jamais|personne|pourquoi|comment|vérité|erreur|argent|millions?|"
    r"choqu|fou|dingue|attention|never|secret|why|how|truth|mistake|money|crazy|insane)\w*",
    re.I,
)


def heuristic(segments, title, n, min_d, max_d) -> list[dict]:
    """Repli sans clé API : densité de parole + mots d'accroche + ponctuation forte."""
    candidates = []
    for i, seg in enumerate(segments):
        j, text = i, []
        while j < len(segments) and segments[j]["end"] - seg["start"] <= max_d:
            text.append(segments[j]["text"])
            j += 1
            dur = segments[j - 1]["end"] - seg["start"]
            if dur < min_d:
                continue
            body = " ".join(text)
            words = len(body.split())
            score = words / dur * 10 + 8 * len(HOOK_WORDS.findall(body)) + 4 * body.count("?") + 3 * body.count("!")
            score += 15 * bool(HOOK_WORDS.search(seg["text"]) or "?" in seg["text"])
            candidates.append((score, seg["start"], segments[j - 1]["end"], body))
    candidates.sort(reverse=True)
    picked: list[tuple] = []
    for c in candidates:
        if all(c[2] <= p[1] or c[1] >= p[2] for p in picked):
            picked.append(c)
        if len(picked) == n:
            break
    top = picked[0][0] if picked else 1
    return [{
        "start": s, "end": e,
        "title": body[:57] + ("…" if len(body) > 57 else ""),
        "hook": " ".join(body.split()[:6]),
        "description": f"Extrait de « {title} »",
        "hashtags": ["#shorts", "#viral", "#fyp"],
        "virality_score": int(60 * sc / top) + 20,
        "reason": "Sélection automatique (mode sans IA) : passage dense et accrocheur.",
    } for sc, s, e, body in picked]


def _snap(clips, segments, duration, min_d, max_d) -> list[dict]:
    """Aligne les bornes sur les phrases, borne la durée, supprime les chevauchements."""
    starts = [s["start"] for s in segments]
    ends = [s["end"] for s in segments]
    out = []
    for c in sorted(clips, key=lambda c: -c.get("virality_score", 0)):
        s = min(starts, key=lambda x: abs(x - c["start"]))
        e = min(ends, key=lambda x: abs(x - c["end"]))
        if e - s > max_d:
            # dernière fin de phrase APRÈS le début qui tient dans la durée max (sinon on coupe)
            e = max([x for x in ends if s < x <= s + max_d] or [s + max_d])
        if e - s < min_d * 0.7:
            continue
        s, e = max(0.0, s - 0.15), min(duration, e + 0.35)
        if any(not (e <= o["start"] or s >= o["end"]) for o in out):
            continue
        out.append({**c, "start": round(s, 2), "end": round(e, 2)})
    return out


def find_moments(segments, title, duration, n=8, min_d=20, max_d=60,
                 energy: list[float] | None = None, motion: list[float] | None = None,
                 content_type: str = "auto", rules: str = "",
                 streamer: str = "", jeu: str = "", mention: str = "",
                 sans_ia: bool = False) -> tuple[list[dict], str, str]:
    if not segments:
        return [], "aucune parole détectée", ""
    annotate_energy(segments, energy or [])
    annotate_motion(segments, motion or [])
    engine, note = "claude", ""
    try:
        if sans_ia:
            raise RuntimeError("méthode basique choisie dans les réglages")
        if not (os.getenv("ANTHROPIC_API_KEY") or "").startswith("sk-ant-"):
            raise RuntimeError("aucune clé ANTHROPIC_API_KEY valide dans le fichier .env")
        clips = ask_claude(segments, title, n, min_d, max_d, content_type, rules, streamer, jeu,
                           mention)
    except Exception as exc:  # repli hors-ligne
        note = _explain(exc)
        print(f"[highlights] Claude indisponible ({note}), repli heuristique")
        engine = "heuristique"
        clips = heuristic(segments, title, n, min_d, max_d)
    return _snap(clips, segments, duration, min_d, max_d)[:n], engine, note


def _explain(exc: Exception) -> str:
    import anthropic

    if isinstance(exc, anthropic.AuthenticationError):
        return "clé API refusée (vérifie qu'elle est complète dans .env)"
    if isinstance(exc, anthropic.PermissionDeniedError):
        return "accès refusé par l'API (compte ou clé)"
    if isinstance(exc, anthropic.BadRequestError) and "credit" in str(exc).lower():
        return "crédits épuisés : ajoute des crédits sur console.anthropic.com"
    if isinstance(exc, anthropic.RateLimitError):
        return "trop de requêtes, réessaie dans une minute"
    if isinstance(exc, anthropic.APIConnectionError):
        return "impossible de joindre l'API (connexion internet ?)"
    return str(exc)[:200]
