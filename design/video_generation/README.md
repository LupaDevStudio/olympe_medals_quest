# Animer les décors des dialogues

Ce dossier transforme un décor du jeu en une boucle vidéo de 5 secondes avec **ComfyUI**, sur une carte de 16 Go de VRAM et 32 Go de RAM. C'est un essai : le jeu n'utilise pas encore ces vidéos.

## Le modèle

**Wan 2.2 14B image vers vidéo**, en version fp8 avec l'accélérateur en 4 étapes. Sa licence Apache 2.0 permet un usage commercial. L'image du décor sert à la fois de première et de dernière image : la vidéo revient donc à son point de départ et tourne en boucle sans saut visible.

Les modèles pèsent 38 Go. Ils passent l'un après l'autre sur la carte graphique, donc fermez les gros logiciels pendant la génération.

## Installation

Aucune extension n'est nécessaire, mais ComfyUI doit être à jour. Depuis la racine du projet :

```bash
python design/video_generation/generate_videos.py models --download "CHEMIN/VERS/ComfyUI"
```

```bash
python design/video_generation/generate_videos.py check
```

## Essai

Le plus simple est d'utiliser la section « Images animées » de la page `python design/image_generation/app.py`. Les commandes ci-dessous font la même chose.

Gardez ComfyUI ouvert, puis commencez par deux décors dont l'image existe déjà :

```bash
python design/video_generation/generate_videos.py generate office president_speech
```

Ouvrez ensuite `design/video_generation/output/preview.html` : les vidéos y tournent en boucle, avec un faux panneau de dialogue par-dessus.

Le script anime la variante choisie avec `design/image_generation`, ou à défaut l'image actuelle du jeu. Choisissez donc d'abord la nouvelle image. `images`, dans `prompts.json`, indique celles qui ne sont pas des décors.

Pour garder une vidéo : `generate_videos.py choose office 2`.

## Réglages

- **Mouvements** : ils sont décrits dans `prompts.json`. Citez seulement ce qui doit bouger, en peu de mots.
- **Autres essais** : `--variants 4` crée quatre versions dans `output/NOM`, les vidéos existantes sont conservées.
- **Netteté** : `--size sharp` passe de 480 x 832 à 720 x 1280. C'est bien plus long, donc à garder pour les vidéos retenues.
- **Rien ne bouge** : essayez d'autres variantes, puis décrivez un mouvement plus ample. L'accélérateur réduit un peu les mouvements.
- **Mémoire insuffisante** : baissez `length` à 49 et la longueur du nœud « Remove the last image » à 48 dans le workflow.
- **À la main** : glissez `workflows/animate_background.json` dans la fenêtre de ComfyUI et choisissez l'image dans le nœud « Background ».

## Tests

```bash
python -m unittest design/video_generation/test_generate_videos.py
```
