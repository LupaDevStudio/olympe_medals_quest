# Sons et musiques du jeu

## Les bruitages

Ils sont entièrement calculés par `generate_sounds.py`, donc libres de droits. Chaque son est une petite fonction, et son niveau se règle dans `SOUNDS`, à la fin du fichier. Après une modification :

```bash
python design/sounds/generate_sounds.py
```

Pour remplacer un bruitage par un enregistrement, posez un fichier WAV du même nom dans `resources/sounds/effects`, puis retirez-le de `SOUNDS` pour qu'il ne soit pas écrasé.

## Les bruitages des dialogues

Ils viennent de [La Sonothèque](https://lasonotheque.org), sous licence CC0, sauf les fans, qui viennent de Pixabay. `prepare_dialog_sounds.py` découpe les enregistrements et leur donne le même volume : environ -17 LUFS pour les événements, -21 LUFS pour les ambiances, -28 LUFS pour la mer, qui est continue. Les passages gardés sont dans `SOUNDS`, et les liens dans `licenses/credits.json`. Pour changer une découpe, téléchargez les enregistrements dans un dossier, puis :

```bash
python design/sounds/prepare_dialog_sounds.py "CHEMIN/VERS/LES/ENREGISTREMENTS"
```

```bash
python scripts/generate_assets.py
```

Un son se place dans un dialogue avec le champ `sound` d'une réplique, dans les six langues.

## Les musiques avec ComfyUI

Le script `generate_musics.py` envoie les descriptions de `musics.json` à ComfyUI, sur le même principe que le kit d'images.

### Le modèle

**ACE Music v1 Flash** (décembre 2026) : un seul fichier de 6,9 Go, qui convient à une carte de 16 Go. Sa licence autorise l'usage commercial tant que le revenu annuel ne dépasse pas 500 000 $, et ses auteurs ne réclament aucun droit sur les morceaux produits. Il est interdit d'imiter un artiste réel : ne citez aucun nom dans les descriptions.

### Installation

1. Mettez ComfyUI à jour : les nœuds de ce modèle datent de décembre 2026.
2. Installez les dépendances, dans l'environnement Python qui lance le script :

```bash
pip install numpy pillow soundfile
```

3. Téléchargez le modèle, en indiquant le dossier de ComfyUI qui contient `models` :

```bash
python design/sounds/generate_musics.py models --download "CHEMIN/VERS/ComfyUI"
```

4. Avec ComfyUI ouvert, vérifiez que rien ne manque :

```bash
python design/sounds/generate_musics.py check
```

Pour l'application de bureau, ajoutez `--server http://127.0.0.1:8000` juste après `generate_musics.py`.

### Générer, choisir, installer

Le plus simple est d'utiliser la section « Musiques » de la page `python design/image_generation/app.py`. Les commandes ci-dessous font la même chose.

Commencez par un seul morceau, pour juger du style :

```bash
python design/sounds/generate_musics.py generate emotion
```

Les quatre variantes sont dans `design/sounds/output/emotion`. Gardez votre préférée :

```bash
python design/sounds/generate_musics.py choose emotion 3
```

Puis générez tous les autres :

```bash
python design/sounds/generate_musics.py generate
```

Et mettez-les dans le jeu :

```bash
python design/sounds/generate_musics.py install
```

```bash
python scripts/generate_assets.py
```

`install` retire les silences, supprime le souffle constant ajouté par le modèle (`remove_hiss` dans `audio_tools.py`), adoucit les aigus s'ils dépassent ceux des premières musiques du jeu (`MAX_TREBLE_LEVELS` dans `audio_tools.py`), mélange la fin avec le début pour que la musique boucle sans coupure, et règle le même volume que les autres. Sans choix de votre part, la variante 1 est utilisée. Après avoir modifié une description, relancez `generate NOM --redo`.

| Nom | Où elle est jouée | En attendant |
| --- | --- | --- |
| `emotion` | Lettre de Stygia, retour sans médaille, déception d'Ariane | La musique en cours continue |
| `intrigue` | Narcisse, salle secrète, carnets volés | La musique en cours continue |
| `diana` | Scènes de Diane | La musique en cours continue |
| `olympe_ending` | Fin d'Olympe | Le thème d'Olympe |
| `ariane_ending` | Fin d'Ariane | Le thème d'Ariane |
| `game_1` à `game_5` | Menus de la partie, selon le niveau du complexe sportif | L'ancienne musique des menus, `game`, retirée quand les cinq sont installées |
| `atlas_speech` | Discours d'Atlas, dans l'introduction | L'ancienne musique de la cérémonie |
| `game_title`, `fight`, `fight_ceremony`, `olympe`, `ariane`, `catch_it`, `canteen`, `generic` | Musiques déjà présentes | La version actuelle, à écouter dans la page |

Avec `alternatives` dans `musics.json`, chaque variante d'une musique utilise le style suivant de la liste : 8 pour `intrigue`, 2 pour `atlas_speech` et `catch_it`.

Une musique installée remplace l'ancienne, qui est déplacée dans `output/backup`, et met à jour le générique (`licenses/credits.json`).

Les scènes sont déjà reliées : il suffit que le fichier existe dans `resources/musics`.

### Essayer à la main

Faites glisser `workflows/text_to_music.json` dans ComfyUI. Remplissez `caption` et `duration` de la même façon dans les nœuds « Score » et « Music », et laissez `lyrics` vide pour rester sans voix.
