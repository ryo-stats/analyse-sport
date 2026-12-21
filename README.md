# Analyse du jour (foot + NHL)

Site installable sur téléphone, mis à jour automatiquement deux fois par jour. Pour chaque match du jour, il affiche :

- les chances de victoire selon l'analyse maison (Elo maison, buts de la saison et des 10 derniers matchs, xG au hockey), les cotes servant seulement de garde-fou invisible ;
- le score le plus probable et les buts attendus ;
- pour chaque équipe, les 6 joueurs les plus susceptibles de marquer, avec leur chance d'être décisifs (but ou passe) ;
- pour la NHL, les gardiens probables et la fatigue (deuxième match en deux soirs).

Un onglet **Bilan** compare chaque pronostic au résultat réel. Quand un match est fini, sa ligne affiche le nombre de pronostics validés (par exemple « 3/5 ✓ »), et l'onglet Pronostics met ✓ ou ✗ devant chacun.

**100 % gratuit, aucune clé d'API.** Sources :
- l'API publique d'ESPN pour le foot (Ligue 1, Premier League, LaLiga, Serie A, Bundesliga, Ligue des champions, Europa League), les effectifs et stats des joueurs, et les cotes NHL ;
- l'API officielle de la NHL pour le reste.

Le calcul et l'hébergement passent par GitHub, gratuitement.

## Mise en place (15 minutes, une seule fois)

1. **Crée un compte** sur https://github.com/signup.
2. **Crée un dépôt** : bouton « + » en haut à droite, puis « New repository ».
   - Nom : `analyse-sport`.
   - Visibilité : **Public**, nécessaire pour l'hébergement gratuit.
   - Clique « Create repository ».
3. **Envoie les fichiers** : lien « uploading an existing file ». Glisse tout le contenu du dossier décompressé (`app.py`, `requirements.txt`, `README.md`, les dossiers `docs` et `tests`), puis « Commit changes ».
4. **Ajoute l'automatisation.** Le dossier `.github` est caché sur Mac et souvent oublié, donc crée-le à la main :
   - « Add file », puis « Create new file » ;
   - nom du fichier, tape exactement : `.github/workflows/update.yml` ;
   - colle le contenu du fichier `update.yml` fourni, puis « Commit changes ».
5. **Autorise l'automatisation à écrire** : Settings, Actions, General, section « Workflow permissions ». Coche « Read and write permissions », puis « Save ».
6. **Active le site** : Settings, Pages. Dans « Build and deployment », choisis Source « Deploy from a branch », Branch `main`, dossier `/docs`, puis « Save ».
7. **Lance la première analyse** : onglet Actions, workflow « Mise à jour des analyses », bouton « Run workflow ».
8. **Ouvre ton site** 2 à 3 minutes plus tard : `https://TON-PSEUDO.github.io/analyse-sport/`.
   - Sur iPhone : Partager, puis « Sur l'écran d'accueil ».
   - Sur Android : menu ⋮, puis « Ajouter à l'écran d'accueil ».

## Comment savoir si ça marche

- Dans l'onglet **Actions**, chaque passage affiche une coche verte. Une croix rouge signifie une erreur : clique dessus pour lire le message, ou envoie-le moi.
- En haut du site, la date de mise à jour doit changer chaque jour vers 10 h et 18 h 30. GitHub peut décaler un passage de quelques minutes.
- Si une source ne répond plus, l'encadré « À savoir aujourd'hui » l'indique.

## Limites à connaître

- **L'API d'ESPN n'est pas officielle.** Si ESPN change son format, la partie foot s'arrête jusqu'à correction. La NHL continue de fonctionner.
- **L'analyse maison n'utilise pas les cotes.** Le marché des paris intègre des informations qu'elle n'a pas (blessés, rotation, motivation) : il est en général un peu plus précis. Le Bilan compare les deux notes d'erreur sur les mêmes matchs ; à juger après 200 matchs.
- **Les blessés ne sont pas vérifiés automatiquement.**
  - NHL : seuls les joueurs alignés au match précédent sont retenus.
  - Foot : les blessés ne sont pas filtrés tant que les compositions ne sont pas sorties. Dès qu'ESPN publie la composition officielle (environ 1 h avant le match), elle est prise en compte au passage suivant : un remplaçant voit ses chances réduites (il joue en moyenne 25 minutes), un joueur absent tombe à 0 %, et le pronostic buteur va à un titulaire. Les passages de 12 h 20, 14 h 20, 16 h 20, 17 h 50 et 20 h 20 couvrent la plupart des coups d'envoi ; pour un match à 13 h 30 ou 18 h 30, la compo peut sortir après le dernier passage, vérifie-la alors toi-même.
- **En coupe d'Europe (Ligue des champions, Europa League)**, les stats des joueurs viennent du championnat national du club. Pour les clubs dont ESPN ne suit pas le championnat (Azerbaïdjan, Tchéquie…), seuls les matchs européens comptent : le site le signale et les chiffres sont très incertains.
- **Les gardiens NHL sont une projection** : le gardien le plus utilisé, ou son remplaçant si l'équipe a joué la veille. Ils ne sont pas confirmés.
- **Le Bilan n'a de sens qu'après 200 à 300 matchs.**
- **GitHub met en pause les automatisations planifiées** d'un dépôt resté 60 jours sans activité. Les mises à jour quotidiennes comptent normalement comme de l'activité. Si ça s'arrête, relance-le depuis l'onglet Actions.

## Alertes en direct (site ouvert, sans appli ni compte)

- **Chacun ses favoris** : l'étoile ☆ à côté de l'heure met un match en favori, 15 au plus par téléphone. Ils sont regroupés dans l'onglet ★ Favoris. Chaque téléphone ne reçoit que les alertes de SES favoris.
- **Notifications du site** (Web Push, `docs/sw.js`) : onglet ★ Favoris, puis **Activer les notifications**. Un guide pas à pas s'y trouve, et un bandeau le signale en haut du site.
  - Android et PC : Chrome, Edge, Firefox, Samsung Internet.
  - iPhone : il faut d'abord ajouter le site à l'écran d'accueil (iOS 16.4+), puis l'ouvrir depuis l'icône.
- **Ce qui est envoyé** :
  - les buts (et les buts annulés) ;
  - le résultat final, avec le compte des pronostics validés et chaque pronostic ✅ ou ❌ : Safe, Vainqueur, Buteur, Fun et score exact ;
  - le résumé du matin vers 8 h, seulement pour ceux qui l'activent.
- **Délai** : 1 à 2 minutes, téléphone verrouillé.
- **Le robot** (`worker/`, offre gratuite Cloudflare Workers) se réveille chaque minute :
  - il suit les matchs mis en favori par au moins une personne et lit les scores ESPN ;
  - il reconnaît chaque téléphone à son adresse d'abonnement, sans compte, sans e-mail et sans code ;
  - il n'accepte que les adresses des vrais services de notification (Google, Apple, Mozilla, Microsoft) ;
  - il crée lui-même ses clés VAPID ; le chiffrement est vérifié sur l'exemple de la RFC 8291.
- **Envoi réparti** : chaque minute, au plus 10 lots de 40 notifications, chacun confié à un petit robot « Envoi ». Le surplus part la minute suivante. De quoi servir quelques centaines de personnes gratuitement (confiance moyenne). Au-delà, il faudrait l'offre payante de Cloudflare (5 $ par mois).
- **Robustesse** : chaque lecture (analyses, scores ESPN) est retentée tout de suite en cas d'échec, puis ESPN est relu par une adresse de secours sans date. Un but survenu pendant une panne n'est pas perdu (le robot compare au dernier score connu). `/etat › sante` dit si ESPN et les analyses répondent. Côté site, un bandeau « Analyses en retard » apparaît si la dernière mise à jour a plus de 6 h (entre 8 h et minuit). La publication des analyses (GitHub Actions) réessaie 3 fois si l'envoi est refusé.
- **Anti-panne** (27/10) :
  - GitHub retarde ou saute des lancements programmés (le 26/10, rien entre 0 h 21 et 12 h 16) : le workflow est maintenant lancé toutes les 10 minutes, à des minutes creuses, et `horaires.py` rattrape tout passage sauté au lancement suivant.
  - Secours facultatif : avec un jeton GitHub (secret `GH_TOKEN` du robot, droit « Actions : Read and write » sur ce seul dépôt), le robot demande lui-même un passage quand les analyses ont plus de 25 minutes (au plus toutes les 14 min, pas de 2 h à 6 h). `/etat › sante › relance_github` dit si ça marche.
  - Une étape du calcul qui plante (format d'une source changé, bug) n'empêche plus la publication : le reste est publié, une ligne l'indique sur le site, et la partie en panne garde les données du passage précédent du même jour.
  - Robot : un passage lent n'est jamais doublé (pas d'alerte de but en double) ; une notification refusée par un service saturé repart la minute suivante (3 essais) ; le résumé du matin part jusqu'à 13 h si les analyses arrivent en retard ; tests lancés par Cloudflare avant chaque mise en ligne.
- **Libération des favoris** : un favori se libère 8 h après le coup d'envoi.
- **Abonnements expirés** : ils sont oubliés automatiquement.
- **Pronostics › En direct** recalcule les pourcentages dans la page à partir du score, de la minute et des cartons rouges (`docs/live.js`, partagé avec le robot). En foot, le déroulement du match compte aussi : tirs, tirs cadrés et corners (tableau des scores ESPN, toutes les 30 s) corrigent les buts attendus d'ici la fin. Le rythme d'avant-match pèse comme 2 matchs entiers, donc les tirs comptent pour environ 20 % à la mi-temps et un tiers en fin de match ; l'équipe qui a au moins 68 % des occasions est signalée « 📈 domine ». En NHL, ESPN ne donne pas les tirs du match en direct : seuls le score et le temps comptent. Ces chiffres n'entrent pas dans le Bilan.
- Pendant un match, un **Safe du moment** (75 à 90 %) et un **Fun du moment** (cote juste d'au moins ~2,4) s'affichent sous ses pronostics (onglet Pronostics), en haut de son analyse (onglet Matchs) et dans les alertes de but.
- **Buteurs (foot)** : l'analyse des joueurs (probabilité de marquer selon sa part des buts de l'équipe cette saison et les buts attendus du match) n'est pas modifiée ; le buteur proposé en découle. Un joueur par match : le plus probable dans l'équipe annoncée gagnante, titulaire dès que la compo est publiée, défenseur seulement s'il dépasse nettement (×1,3) le meilleur attaquant ou milieu. Le site affiche pourquoi (buts et passes de la saison, titulaire, équipe favorite, buts attendus). Deux paris : **Buteur** et **Buteur ou passeur** (vérifié par la feuille de match, sinon par les buts + passes de la saison du joueur avant et après le match). Rangés dans **Pronostics › Paris foot › Buteur** et **› Décisif** (buteur ou passeur) ; même chose dans **Paris NHL** (Buteur = marque, Décisif = au moins 1 point), avec le texte « pourquoi lui ». Les fiches de match (sous-onglet Matchs) ne montrent plus que Safe, Fun, Vainqueur et score exact.
- **Analyse maison, cotes en garde-fou** : les probabilités affichées ne viennent pas des cotes.
  - Foot : moitié **Elo maison**, moitié **buts**. L'Elo maison est calculé à partir de tous les résultats ESPN des deux saisons passées (la plus ancienne sert de rodage) et de la saison en cours, par identifiant d'équipe ESPN (aucun nom à faire correspondre) : 1500 = club moyen, avantage du terrain 65 points, promus 80 points sous la moyenne, 20 % de retour vers la moyenne entre deux saisons, écart de buts pris en compte. Saisons terminées gardées dans `cache/elo.json`. Les buts : attaque et défense de chaque équipe d'après ses buts marqués et encaissés cette saison, les 10 derniers matchs comptant une deuxième fois, ramenés vers la moyenne du championnat tant que peu de matchs sont joués, avantage du terrain ×1,12. En coupe d'Europe, chaque club est jugé dans son championnat, corrigé du niveau de ce championnat (Angleterre 0, Espagne −15, Italie −25, Allemagne −30, France −55, autres −110 points Elo).
  - NHL : buts attendus (xG) de chaque équipe, données [MoneyPuck.com](https://moneypuck.com) (usage non commercial, source citée), ramenés vers la saison passée en début de saison, avantage de la glace, −5 % pour une équipe qui a joué la veille.
  - Recalibrage du 20/11/2026 (313 matchs analysés depuis le 27/10, réglages cherchés sur la 1re moitié et vérifiés sur la 2e) : foot, buts attendus ×1,08 (le site en attendait 13 % de moins que la réalité et annonçait trop de nuls) ; NHL, avantage de la glace ramené de +3 % à +1,5 %. Dosage classement maison / buts (50/50) et étoiles inchangés : les tests ne donnaient pas de gain stable.
  - Contrôle du 20/12 et réglage du 21/12/2026 (405 matchs de foot, 383 de NHL, 27/10–19/12) : en foot, un 1N2 moitié analyse maison, moitié marché des paris bat l'analyse seule sur chacune des trois périodes testées (−0,009 de note d'erreur, 2,2 fois la marge du hasard) ; il est appliqué (`MKT_WEIGHT = 0.5`, 0 pour revenir à l'analyse seule). Les buts attendus sont réajustés au nouveau 1N2, le total de buts reste celui de l'analyse ; le garde-fou « avis partagés » compare toujours l'analyse seule au marché ; l'historique garde l'analyse seule dans `p_house`. Rien de changé en NHL (gain trop faible), ni sur les nuls, les buts ou les étoiles (les deux moitiés se contredisent).
  - Essai xG invisible (depuis le 21/12/2026) : pour les 5 grands championnats (et les matchs européens entre leurs clubs), le robot refait l'analyse maison avec les buts attendus (xG) d'Understat (`getLeagueData/{championnat}/{saison}`) à la place des buts marqués et encaissés, avec les mêmes étapes (classement maison, compos, fatigue). Le résultat est archivé dans `history.json` (`p_xg`, `lam_xg`) et n'est jamais affiché ; le diagnostic de lecture est dans `data.json › second › xg`. Contrôle prévu le 20/01/2027 : l'essai ne remplace l'analyse actuelle que s'il fait mieux sur les deux moitiés de la période, avec l'accord de l'utilisateur.
  - NHL, gardien probable : les xG ne disent rien de l'arrêt. Le % d'arrêts du gardien prévu (ramené vers la moyenne de la ligue, 0,900, comme s'il avait déjà reçu 600 tirs moyens) change les buts de l'adversaire de la moitié de l'écart estimé, ±12 % au plus. Écart d'au moins 3 % : une ligne dans l'onglet Analyse.
  - Foot, fatigue : une équipe qui a joué il y a 3 jours et demi ou moins (toutes compétitions suivies, souvent une coupe d'Europe) contre une équipe reposée marque 4 % de moins et encaisse 4 % de plus. Une ligne dans l'onglet Analyse.
  - Garde-fou : les cotes ESPN ne sont ni affichées ni envoyées au site. Si le marché des paris voit un autre favori, ou juge le Safe au moins 12 points moins sûr, le match affiche « ⚠️ Avis partagés » et **n'a pas de Safe** (il sort de la sélection, des combinés et du Bilan). Sinon, rien n'est affiché (accord = cas normal). Sans données pour l'analyse maison, le site retombe sur les cotes et le dit dans la source. `data.json › second.foot.elo` donne le nombre de résultats lus par championnat.
  - ClubElo n'est plus utilisé : son API répond 502 depuis le 19/10/2026.
  - Compo officielle (environ 1 h avant le match) : si un buteur important ne commence pas, l'attaque de son équipe baisse de la moitié de sa part des buts de la saison (remplaçant : la part du temps qu'il ne joue pas), au plus −25 %. Le détail s'affiche dans l'onglet Analyse.
  - Sous chaque Safe, une ligne explique pourquoi : buts marqués et encaissés des deux équipes sur leurs derniers matchs (NHL : victoires sur les 10 derniers). Le site ne parle jamais d'« Elo » : l'interface dit « classement maison ».
- **Cohérence** : tous les pronostics d'un match racontent la même histoire. Avant le match, le Fun est choisi parmi les paris qui vont dans le sens de l'analyse : quand il passe, le Safe et le Vainqueur ont au moins autant de chances de passer (calcul exact sur la grille des scores, `market_fn` / `marketTest`). Le score exact est le plus probable parmi ceux où le Safe et le Vainqueur passent, et le buteur vient de l'équipe annoncée gagnante. Pendant le match, l'histoire est celle de l'équipe qui a le plus de chances de gagner à cet instant (à égalité ou presque, le Vainqueur de l'analyse) ; le Fun du moment ne contredit ni elle ni le Safe du moment. S'il n'existe aucun pari cohérent dans la fourchette, rien n'est proposé.
- **État du robot** : adresse du robot suivie de `/etat` (nombres seulement, aucune donnée personnelle).

## Présentation et bankroll

- **Menu** (5 onglets : Aujourd'hui, Matchs, Mes paris, Pronos, Bilan) : sur la gauche sur ordinateur, barre en bas sur téléphone.
  - **Pronos** : tous les pronostics (Paris foot / NHL, Buteur, Décisif, Combinés, En direct, Fun), aussi ouverts par « Tout voir » sur Aujourd'hui. Combinés : sous-onglets **⚽ Foot / 🏒 NHL / Mixte**, chacun avec son combiné safe (3 matchs) et son combiné fun (2 matchs). Foot et NHL : un seul sport. Mixte : les deux mélangés, toujours au moins une sélection de chaque sport, chaque sélection marquée ⚽ ou 🏒. Par défaut, le sport qui a le plus de matchs à venir. Fun : mêmes sous-onglets ⚽ Foot / 🏒 NHL, puis un bandeau par championnat comme dans Paris foot / Paris NHL (matchs dans l'ordre des coups d'envoi, ceux en direct en haut). Une ligne par match, comme l'onglet Matchs : équipes, logos et le meilleur pari fun avec son % ; toucher la ligne affiche ses 3 paris fun (cote mini, bouton +).
  - Toucher une notification de match ouvre directement la fiche de ce match (adresse `…#m=foot-123`).
  - **Sans réseau** : le site garde sur le téléphone une copie de lui-même et des dernières analyses (`docs/sw.js`, réseau d'abord, copie si pas de réponse en 5 s) et l'indique par un bandeau « 📴 Hors ligne » ; il se recharge seul au retour du réseau.
  - **Aujourd'hui** : le pari du jour (réussite, cote minimum, mise conseillée, bouton « Ajouter »), les 4 plus sûrs suivants (un clic ouvre la fiche du match), le direct et le nombre de matchs analysés. « Tout voir » ouvre tous les pronostics (Paris foot / NHL, Buteur, Décisif, Combinés, En direct, Fun).
  - **Matchs** : Foot / NHL, filtre Tous / ★ Suivis ; chaque ligne montre la barre des chances et le pronostic sûr. La fiche dépliée a trois onglets : Pronos, Analyse, Joueurs.
  - **Mes paris** : bankroll, « Que jouer aujourd'hui ? » (pari simple, plusieurs, combiné), mes paris, courbe, dépôts, réglages.
  - **Bilan** : filtre Tous / Foot / NHL, total depuis l'ouverture résumé en une phrase (« Quand le site annonce 53 %, ça passe 54 % du temps : les pourcentages sont fiables »), « Détails techniques » repliés en bas, puis un **calendrier du mois** : chaque jour joué affiche son % de pronostics validés, en vert s'il dépasse l'attendu, en orange sinon (flèches pour les mois précédents). Toucher un jour ouvre son détail : score du jour, répartition Foot / NHL / Fun, 3 matchs avec chaque pronostic ✓ / ✗, puis « Voir les N matchs du jour ». En dessous : par championnat, par niveau de confiance, favoris foot et NHL.
  - En haut : bouton lune / soleil (mode nuit / jour) et cloche 🔔 (notifications et matchs suivis). Réglage Apparence Auto / Jour / Nuit dans Mes paris (Auto suit le téléphone), gardé sur le téléphone.
- **Accueil** : bénéfice net total, bankroll actuelle, dépôts, retraits, courbe d'évolution (Auj. / 7j / 30j / 90j / 1a / Tout), puis les pronostics les plus sûrs du jour.
- **Bankroll**, gardée uniquement sur le téléphone (localStorage, sans sauvegarde) :
  - dépôts et retraits ;
  - **Paris conseillés**, trois façons de jouer bien séparées : **Pari simple** (le plus sûr du jour, mise complète), **Plusieurs paris** (les 5 plus sûrs, mises partagées sous le plafond) et **Combiné** (les deux plus sûrs). Pronostics à 55 % et plus, un par match, matchs pas encore commencés et pas déjà joués. La mise est une part de la bankroll actuelle (dépôts − retraits + gains − pertes) qui dépend de la probabilité de l'analyse, pas de la cote, selon le **profil de mise** choisi dans Réglages :
    - Prudent : 1 / 1,5 / 2 / 3 % (55-60, 60-70, 70-80, 80 % et plus), 10 % en jeu au plus ;
    - Normal : 2 / 3 / 4 / 5 %, 15 % en jeu au plus ;
    - Offensif : 3 / 4 / 6 / 8 %, 25 % en jeu au plus. Chaque pari affiche sa **cote minimum** (cote juste) ; dans la fenêtre d'ajout, une cote plus basse donne « ne pas jouer, 0 ». La mise conseillée est préremplie pour tous les **+** du site ;
  - paris ajoutés avec le bouton **+** à côté d'un pronostic (cote du bookmaker, ou cote juste) ou avec « Nouveau pari » ;
  - résultat automatique pour les pronostics du site, sinon ✓ Gagné / ✗ Perdu / ↺ Remboursé à cocher ;
  - **Mes paris** : tous les paris par jour, filtres Tous / En cours / Gagnés / Perdus / Remboursés, avec mise, bénéfice et ROI du filtre ; pour un pari en cours, le score et la minute en direct ;
  - indicateurs : ROI, taux de réussite, série en cours ;
  - monnaie CHF ou EUR.

## Bilan des pronostics

- **Filtre** : Tous, ⚽ Foot ou 🏒 NHL.
- **Deux cases** : le dernier jour, et le total depuis l'ouverture du site.
- **Jour par jour** : on touche un jour pour voir ses matchs, rangés par sport (Foot, puis NHL), puis par championnat (Ligue 1, Premier League, LaLiga, Serie A, Bundesliga, Ligue des champions, Europa League). Chaque match affiche son score final, le compte des pronostics réussis et chaque pronostic ✓ ou ✗.
- **Pronostics vérifiés par championnat** : rangés en catégories Foot et NHL ; on touche un championnat pour voir ses pronostics. Le détail couvre les 30 derniers jours, le score toute la période.
- **Fun et score exact** : comptés sur une ligne à part, pour ne pas fausser le taux des pronostics sûrs. Dans les listes, ils sont marqués 🎲.
- **Niveau de confiance** : un tableau compare le taux de réussite annoncé et le taux réel, par nombre d'étoiles.

## Cotes, Safe, Fun et enjeu

- **Cotes du bookmaker** : les cotes d'avant-match relayées par ESPN, en décimal, sont affichées sur chaque match. Elles sont archivées pour rester visibles après le coup d'envoi, car ESPN ne fournit pas de cotes en direct.
- **Cote minimum** (« cote mini », aussi appelée cote juste) : 1 ÷ la probabilité calculée, sans la marge du bookmaker. Si un bookmaker propose plus, le pari est mathématiquement intéressant.
- **Safe ✅ / Fun 🎲** :
  - pour chaque match, le pari le plus sûr et un pari plus risqué (35 à 66 %), toujours différents (et différent du vainqueur annoncé) ;
  - le Fun d'avant-match et le score exact sont choisis par le calcul automatique, archivés avant le coup d'envoi et vérifiés après le match ;
  - pendant le match, « Pronostics du moment » : Safe entre 75 et 90 % et Fun, recalculés selon le score, la minute et les cartons rouges ;
  - un pari qui profite à l'équipe à 11 contre 10 passe devant ;
  - le sous-onglet **Pronostics › Fun** les regroupe, en direct et avant le match.
  - **Paris fun = vrais paris à cote** : cote juste d'au moins ~2,4 (18 à 42 % de chances). Sur ces marchés, la marge des bookmakers est forte (15 à 20 % en mi-temps/fin de match, contre 6 à 8 % sur le résultat simple), donc avec une cote juste de 2,4 ou plus la cote réelle reste en général au-dessus de 2. Foot : victoire + les deux équipes marquent, victoire + plus de 2,5 buts, victoire sans encaisser, victoire d'un seul but, 2 ou 3 buts d'écart, mi-temps/fin de match (45 % des buts en première période), les deux équipes marquent + plus de 2,5 buts, plus de 3,5 buts, nul, buteur + victoire de son équipe, joueur qui marque 2 buts ou plus. NHL : victoire + plus de 5,5 / 6,5 buts, puck line (2 ou 3 buts d'écart ; 25 % des victoires d'un but deviennent +2 grâce au but dans la cage vide), victoire d'un seul but prolongation comprise, prolongation, victoire dans le temps réglementaire, plus de 6,5 buts. Jusqu'à 3 par match (familles différentes), toujours dans le sens de l'analyse ; vérifiés après le match (score à la mi-temps tiré des minutes des buts ESPN).
- **Enjeu** dans la lecture du match :
  - foot : choc au sommet, Europe, maintien, adversaires directs, début de saison ; en Ligue des champions et en Europa League, top 8, barrages ou élimination ;
  - NHL : match de division, places en séries.

## Fichiers

| Fichier | Rôle |
|---|---|
| `app.py` | Récupère les données, calcule, écrit `docs/data.json`, `docs/live.json` et `docs/history.json` |
| `docs/index.html` | Le site (onglets Foot, NHL, Pronostics, Bilan) |
| `docs/live.js` | Calcul des pronostics en direct (site et robot) |
| `worker/`, `wrangler.jsonc` | Robot d'alertes Cloudflare. Tests : `node worker/test.mjs` et `node worker/test-etat.mjs`, lancés aussi par Cloudflare avant chaque mise en ligne (en cas d'échec, l'ancienne version reste en service) |
| `docs/manifest.webmanifest`, `docs/icon.svg` | Installation sur l'écran d'accueil |
| `.github/workflows/update.yml` | Lance `app.py` aux 7 passages de `horaires.py` ; un passage que GitHub lance en retard ou saute est rattrapé au lancement suivant (30 min plus tard au plus) ; en plus, recalcul toutes les 30 min de 75 à 5 min avant chaque coup d'envoi (compositions officielles, blessés de dernière minute, dernières cotes) |
| `tests/test_app.py` | Vérifie les calculs avant chaque mise à jour |

Pour tester sur ton ordinateur : `pip install -r requirements.txt`, puis `python -m unittest discover -s tests`, puis `python app.py`.
