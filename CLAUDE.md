# Clipping — mémoire du projet

Ce fichier existe pour qu'une nouvelle conversation reprenne le projet sans tout réexpliquer.
**Parle français, simplement : l'utilisateur n'est pas développeur.** Explique ce que font les
commandes avant de les donner, et évite le jargon.

## Ce que fait le projet

Un site qui transforme une vidéo longue en shorts verticaux 9:16 prêts pour TikTok.
Usage réel : clips de streams **GTA** (facecam + gameplay), pour des campagnes de clipping.

Chaîne de traitement (`app/`) :

| Étape | Fichier | Détail |
|---|---|---|
| Téléchargement | `pipeline.py` | yt-dlp dans un processus séparé, arrêté au-delà de 20 min |
| Transcription | `cloud_transcribe.py` | Groq (gratuit, rapide) ; repli Whisper local, très lent. Confiance `p` par mot (Groq : par phrase) |
| Analyse des sous-titres | `analyse_sous_titres.py` + `corrections.json` | noms corrigés (Michou, GTA 6… + streamer/jeu), phrases fantômes et boucles retirées |
| Niveau sonore | `pipeline.py` → `energy_profile` | rires, cris : note E0–E9 par passage, donnée à l'IA |
| Action à l'image | `pipeline.py` → `motion_profile` | crashs, poursuites : note V0–V9, donnée à l'IA |
| Zoom | `pipeline.py` → `_zoom_filter` | zoompan sur le pic son+image, avant les sous-titres |
| Choix des moments | `highlights.py` | Réglage « Qui choisit les moments ? » : clé Claude (payant), **copier-coller avec Claude.ai** (gratuit, défaut sans clé), ou méthode basique |
| Spécialisation | `presets.py` | 7 types : critères, durées, cadrage, style de sous-titres |
| Cadrage 9:16 | `reframe.py` | facecam auto OU coin indiqué par l'utilisateur → écran partagé ; sinon suivi du visage ou fond flou |
| Sous-titres | `subtitles.py` | ASS, 2–4 mots, mot actif en jaune ; mot < 50 % ou groupe < 60 % masqué, clip < 60 % = pas de sous-titres |
| Interface | `static/` | envoi par morceaux, éditeur de clip, notation, 3 accroches, légendes par plateforme |
| Bibliothèque | `main.py` → `garder_automatiquement` | tout clip monté est gardé 30 jours (lien matériel : aucun espace en plus) |

Skills du compte utilisés comme référence : `choix-moments-clips-gta` (grille de sélection,
intégrée dans `presets.py`) et `gta6-clip-production` (3 accroches, légendes TikTok/YouTube/Reels,
vérification des règles de campagne). `youtube-upload-auto` → `youtube_upload.py` + `publier.sh` (publication **locale**, jamais
depuis le Space : le jeton YouTube ne doit pas être sur un serveur public).

## État au 23/11/2026

- **Hébergé sur Hugging Face Spaces** (PRO, ~9 $/mois), Space **public** + mot de passe
  (`APP_PASSWORD`), parce que les Spaces privés ne s'ouvrent pas depuis Safari iOS.
- Tout est prêt pour un **VPS auto-hébergé** (`deploy_vps.sh`, Docker Compose + Caddy,
  HTTPS gratuit via sslip.io). Moins cher, clips conservés, reste privé. Décision reportée.
- **Résultats** : 1er lot = 5 clips, 3 très bons, 2 au cadrage raté (facecam non reconnue →
  cadrage « visage plein écran », corrigé : seuils élargis + choix manuel du coin).
  2e lot jugé **« très bien »** : la chaîne est validée.
- **Mot de passe du site oublié** par l'utilisateur → il doit relancer `./deploy_hf.sh` pour en
  choisir un nouveau (il est ensuite lisible dans `.env`), et **remettre le Space en public**.
- **Objectif actuel : les campagnes Content Rewards** (contentrewards.com). Notes et sources
  datées dans `gta6/campagnes.md`. Les campagnes fournissent les rushs → plus de combat avec
  YouTube. L'utilisateur a TikTok + YouTube Shorts, sans préférence de streamer.
  Je ne peux PAS parcourir les campagnes : liste derrière connexion, et la lecture des pages a
  été refusée par une sécurité de l'environnement. Il colle les briefs, je règle le site dessus.
- **Campagne visée maintenant : « FR $4,000 BICHOU MIAMI »** (public français, plus logique
  pour lui que Boeshi qui exige 40 % de public anglophone). Il poste depuis un **compte dédié
  à Bichou, lien en bio**. Brief pas encore reçu → ensuite ajouter un choix « Campagne → Bichou »
  dans `static/app.js` (comme Boeshi), en français.
- Campagne Boeshi (mise de côté) : « Boeshi GTA 6 Clipping » (brief complet résumé dans `gta6/campagnes.md`).
  Écartées : Fanvue (pub pour site adulte), Puffco (matériel de cannabis, risque de retrait).
  Le site a un choix « Campagne → Boeshi » qui remplit tout (anglais, 15 clips de 15–45 s,
  mention `twitch.tv/darealboeshi` ajoutée à chaque légende, consignes du brief).
  **Overlay** obligatoire : `static/overlays/boeshi.png` (bandeau Twitch @darealboeshi, fourni
  par la campagne), choisi automatiquement. Les overlays de `static/overlays/` survivent aux
  redémarrages, contrairement à ceux envoyés depuis l'interface. Marges transparentes rognées,
  70 % de la largeur, 280 px au-dessus du bas, sous les sous-titres.

- **24/11 : retour à l'ancien site + analyse des sous-titres seulement** (à sa demande :
  « il fallait juste ajouter une analyse des sous-titres plus approfondie »). J'avais fait
  6 améliorations (moments recalés sur le pic, 1 clip / 10 min, floutage du texte source,
  accroches/titres/hashtags sans IA, zooms multiples, réaction, rapport et mise de côté) :
  annulées par le commit « Retour au site d'avant », **récupérables** (commits e2f8035 à
  5b74eed). Ne pas les remettre sans qu'il le demande. Leçon : faire exactement ce qui est
  demandé, et demander avant d'élargir.
  Réglages sous-titres dans `.env` : `SEUIL_SOUS_TITRES_MOT` (0.5), `SEUIL_SOUS_TITRES` (0.6),
  `SEUIL_SOUS_TITRES_CLIP` (0.6). Testé sur une vidéo de 20 min à voix de synthèse (Whisper
  local) ; **le calcul de confiance Groq n'a pas pu être testé** (Groq inaccessible ici).

- **24/11 : publication automatique via Buffer** (offre gratuite : 3 chaînes, 10 publications
  programmées par chaîne à la fois), TikTok + YouTube Shorts, depuis son iPhone. **Ça marche.**
  Mode automatique = vidéo publiée telle quelle (pas de texte ni musique TikTok) → cocher
  « Incruster l'accroche » sur le site s'il veut l'accroche à l'écran. `programmer.sh` reste
  pour YouTube mais les vidéos restent privées tant que le projet Google n'a pas passé l'audit.
  Podcasts : clips jugés « bien » après le cadrage plein écran et les accroches « sujet ».
- **Envoi automatique vers Buffer depuis le site** (`buffer_pub.py`, encadré « 📤 Envoyer sur
  Buffer » dans chaque projet et dans la Bibliothèque). Buffer n'accepte pas de fichier, seulement
  un lien public durable → chaque clip est d'abord rangé sur **Cloudinary** (gratuit), puis
  `createPost` (automatic, addToQueue ; YouTube : titre + catégorie 24 obligatoires). Vidéos
  Cloudinary de plus de 21 jours supprimées automatiquement. Clés dans `.env` → secrets du Space
  par `deploy_hf.py` : `BUFFER_API_KEY`, `CLOUDINARY_URL`. Case « Test : brouillon » pour
  essayer sans publier. Testé avec de faux Buffer/Cloudinary qui vérifient chaque demande ;
  **pas avec ses vraies clés** (le premier envoi réel doit se faire en mode brouillon).
  Doc API : developers.buffer.com (autorisé dans l'environnement de dev, avec api.buffer.com).

- **Clips pixelisés (24/11)** : cause n°1 = source en 720p (je lui avais conseillé `QUALITE=720`,
  erreur : en 9:16 on garde une bande de 405 px étirée à 1080). Toujours télécharger en 1080p
  ou plus. Compression relevée : CRF 17 (`CRF` dans .env), preset veryfast/faster au lieu de
  superfast/veryfast, profil High, plafond 16 Mbit/s.

- **11/12 : copier-coller avec Claude.ai** (il ne veut pas payer l'API). Sans clé, le projet
  s'arrête après l'analyse (statut `attente_ia`) : encadré « 🤖 À toi de jouer » → il copie la
  consigne (`/api/jobs/{id}/consigne` = mêmes consignes que l'API + transcription + format JSON
  `FORMAT_REPONSE`), la colle dans Claude.ai, recolle la réponse (`POST /api/jobs/{id}/reponse`,
  `highlights.lire_reponse` : tolère texte et ```json autour, refuse en français sans casser le
  projet). Un projet en attente survit à un redémarrage si sa vidéo est encore là. Testé de bout
  en bout (vidéo de 20 min, réponse au format Claude, copie du presse-papiers dans Chromium) ;
  **pas testé avec une vraie réponse de Claude.ai** ni sur iPhone (la copie est préparée
  d'avance pour Safari ; secours : bouton « En fichier »).

- **11/12 : plus d'abonnement Hugging Face PRO** → le Space ne tourne plus (fichiers du Space
  perdus ; code et clés intacts : GitHub + `.env` du Chromebook). Solution gratuite proposée :
  le site **en local** sur le Chromebook (`./start.sh`, http://localhost:8000 ; YouTube y
  marche, pas de blocage serveur ; montage lent sur Celeron). Plus tard, si besoin d'y accéder
  de partout : serveur gratuit Oracle Cloud « Always Free » + `deploy_vps.sh`.

## Pièges rencontrés (ne pas refaire le diagnostic)

1. **YouTube bloque les serveurs.** Depuis Hugging Face : connexion coupée (`SSL: UNEXPECTED_EOF`).
   Les cookies n'y changent rien, le blocage est antérieur à toute authentification.
   → L'utilisateur télécharge sur son Chromebook (`telecharger.sh`) puis envoie le fichier.
2. **YouTube bloque aussi par adresse IP** après plusieurs essais ratés. Ne jamais enchaîner
   les tentatives : `telecharger.sh` n'en fait que 2. Attendre un jour si ça bloque.
3. **Cookies YouTube** : à exporter en navigation privée, puis fermer la fenêtre sans se
   déconnecter, sinon ils sont invalidés. Les scripts trouvent le fichier quel que soit son nom.
4. **`yt-dlp` a besoin de deno + yt-dlp-ejs** (défis JavaScript), sinon « No video formats found ».
   Installés par `install_deno.sh` en local et directement dans le `Dockerfile` côté serveur.
5. **Téléchargement interrompu** = fichiers `.fNNN.mp4` + `.fNNN.m4a` + `.temp.mp4` inutilisable.
   `reparer.sh` assemble les morceaux sans rien retélécharger. Les envois ratés de l'utilisateur
   venaient de là : il envoyait des `.temp.mp4`.
6. **Envois coupés** : résolu par l'envoi en morceaux de 8 Mo avec reprise automatique.
7. **Hugging Face efface les fichiers** à chaque veille ou redémarrage : les clips et le fichier
   d'avis sont perdus. Toujours dire de télécharger les clips tout de suite. Conséquence :
   les notes 👍/👎 ne survivent pas à un redéploiement, donc tant qu'on est sur Hugging Face,
   mieux vaut que l'utilisateur dise ses retours en conversation (on les encode dans
   `presets.py`). Le VPS réglerait ça.
8. **`deploy_hf.sh` ne touche plus à la visibilité du Space** (il la forçait en privé à chaque
   déploiement, ce qui cassait l'accès iPhone et `programmer.sh`). Privé = inaccessible depuis
   Safari iOS et depuis les scripts locaux.
9. **Redéployer annule les vidéos en cours** — prévenir avant de proposer `deploy_hf.sh`.
10. **Confusion sources / clips** : `~/videos` contient les vidéos d'origine (streams de 30 min),
   pas les clips. Les clips se téléchargent depuis le site vers les Téléchargements ChromeOS.
   `youtube_upload.py` prévient si la vidéo dépasse 3 min ou n'est pas verticale.
11. **Emojis incrustés = noir et blanc** (libass ne rend pas les emojis en couleur). Sans
   importance : l'utilisateur écrit ses accroches lui-même sur TikTok, où elles s'affichent
   en couleur. Les emojis sont donc demandés dans le texte, pas dans l'incrustation.

12. **Modèle Whisper bloqué dans l'environnement de dev** : huggingface.co + ses CDN ont été
   autorisés dans l'environnement « clipping » ; si le téléchargement échoue (serveur xet),
   `HF_HUB_DISABLE_XET=1`.

13. **Le Chromebook récupère la MAUVAISE branche.** Chaque conversation travaille sur sa propre
   branche (`ccr-…`), mais son `git pull` suit l'ancienne (`ccr-9cb66513-00vl9x`, branche par
   défaut sur GitHub). Résultat le 24/11 : `deploy_hf.sh` remettait en ligne le site du
   23/11 matin (pas de Boeshi, ni overlay, ni sous-titres, ni cadrage podcast). À chaque
   nouvelle branche, lui faire basculer : `git fetch origin BRANCHE && git checkout -B BRANCHE FETCH_HEAD`.

## Son matériel et ses habitudes

- **Chromebook** (Linux/penguin), Celeron N4020, 2 cœurs : très lent pour l'encodage.
  Disque Linux petit, souvent plein ; vérifier avec `df -h ~`.
- **iPhone** pour récupérer les clips et publier.
- Réponses courtes, souvent sans détail. **Poser une question précise à la fois**, ou proposer
  une commande unique de diagnostic (`diagnostic.sh`) plutôt que plusieurs allers-retours.

## Scripts (tous à la racine, lancés depuis `~/clipping-`)

```bash
./install.sh                      # installation complète (environnement Python, ffmpeg, deno)
./start.sh                        # site en local sur http://localhost:8000
./telecharger.sh "LIEN"           # télécharge une vidéo ; QUALITE=720 pour un fichier léger
./reparer.sh                      # assemble les téléchargements interrompus
./decouper.sh [fichier] [minutes] # découpe une vidéo longue en parties
./diagnostic.sh "LIEN"            # bilan complet quand YouTube refuse
./deploy_hf.sh                    # met à jour le site sur Hugging Face
./deploy_vps.sh                   # déploie sur un serveur auto-hébergé
./publier.sh "clip.mp4" "Titre"   # publie sur YouTube (aperçu + confirmation obligatoires)
./programmer.sh                   # récupère les clips SUR LE SITE puis programme la série
./programmer.sh --bibliotheque    # idem, depuis la bibliothèque
                                  # (SITE_URL + APP_PASSWORD écrits dans .env par deploy_hf.sh)
```

## Clés et réglages (`.env`, jamais dans git)

`ANTHROPIC_API_KEY` (choix des moments, ~5–10 centimes par vidéo) ·
`GROQ_API_KEY` (transcription, gratuit) · `APP_PASSWORD` · `WHISPER_MODEL` ·
`CLAUDE_MODEL` · `QUALITE` · `MAX_UPLOAD_GB`.

## Règles de travail sur ce projet

- **Tester avant d'affirmer.** Playwright pour l'interface, ffmpeg pour le rendu. Dire clairement
  ce qui n'a pas pu être testé ici : YouTube, Groq, l'API Claude et les dépôts Debian sont
  inaccessibles depuis l'environnement de développement.
- **Ne jamais proposer de contourner les protections** d'une plateforme. Pour les campagnes,
  la bonne source reste les fichiers fournis par le créateur.
- Commits en français, poussés sur la branche de travail. Ne pas créer de pull request
  sans demande explicite.
- `lessons.json` (avis sur les clips) est relu par `highlights.py` à chaque analyse :
  c'est la boucle d'amélioration, ne pas la casser.

## Ce que l'interface sait faire (détails utiles)

- **Accroches** : 3 propositions de 3 styles — descriptif (celui que l'utilisateur veut :
  `<streamer> <action au présent> dans <jeu>` + 2 emojis), citation, question. Champs
  « Nom du streamer » et « Jeu » obligatoires pour le style descriptif.
- **Bouton « 🎬 Sur la vidéo »** sur chaque accroche : refait ce clip seul avec elle incrustée,
  en écriture normale, **juste sous les sous-titres** (position calquée sur un exemple TikTok
  qu'il a envoyé). Non incrustée par défaut : il préfère l'écrire lui-même sur TikTok.
- **Modification impossible pendant le montage** : boutons désactivés, message explicite.
- **Projet terminé = rafraîchissement lent (10 s)** pour voir les changements faits depuis un
  autre appareil (son iPhone restait figé avant).
- **Overlay de campagne** : image incrustée sur tout le clip (`render_clip(overlay=…)`).
  Image 9:16 → plein écran ; sinon centrée en haut / milieu / bas (bas = au-dessus de la
  légende TikTok, sous les sous-titres). Gardée aussi quand on modifie un clip.
- **Liens Twitch** acceptés (site et `telecharger.sh`). Pas testé ici (pas d'accès réseau).
- **Bibliothèque** : onglet 📚, tout clip gardé 30 jours automatiquement.
- **Téléchargement groupé** : clips + `textes.md` (accroches, légendes, vérifications).

## Pistes non faites

1. ~~Suivi de la personne qui parle~~ : fait le 24/11, cadrage « Podcast : suivre la personne
   qui parle » (`layout=parole`, `reframe.analyze_parole`). Visages 6 fois/s, mouvement du
   bas du visage pendant que le son indique une voix, plan net de 1,5 s minimum. Testé sur un
   faux podcast (2 photos, bouches animées) avec le détecteur de secours Haar ; **pas sur un
   vrai podcast** (YuNet, le détecteur principal, est bloqué dans l'environnement de dev).
   Il veut se lancer dans les **podcasts business et discussion** (compte TikTok à part,
   « Podcast Clips FR »). Le type « Podcast / interview » utilise ce cadrage par défaut
   (plein écran 9:16 au lieu de la vidéo entière sur fond flou, demandé le 24/11) ; fond flou
   seulement si aucun visage n'est trouvé. Testé ensuite sur un **vrai** extrait (« Vraiment
   Riches », clip_06 qu'il a envoyé, fait avec l'ancien fond flou) : les podcasts montés
   changent de caméra → cadrage décidé **plan par plan** (`_coupures`, `_parole_plan`).
2. Musique de fond libre de droits, publication directe TikTok.
2b. Suivi des gains : `gta6/suivi.csv` décrit par le skill `gta6-campagnes-et-gains`, pas encore
   créé (attendre qu'il publie ses premiers clips sous campagne).
3. YouTube : projet Google en mode **Test** (la production exige site web + page de
   confidentialité) → autorisation renouvelée tous les 7 jours, automatiquement par le script.
   Quota ~6 envois/jour ; vidéos forcées en privé tant que le projet n'a pas passé l'audit.
   `client_secret.json` et `token.json` sont dans `.gitignore`.
