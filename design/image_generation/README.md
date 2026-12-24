# Régénérer les images du jeu

Ce dossier contient de quoi refaire toutes les images avec **ComfyUI**, sur une carte de 16 Go de VRAM et 32 Go de RAM. Un script envoie les prompts à ComfyUI, vous choisissez les meilleures variantes, puis il les met au bon format dans `resources/images`.

## Pourquoi ComfyUI et ces modèles

ComfyUI est gratuit, tourne en local, gère bien les modèles plus gros que la VRAM et se pilote par script.

| Usage | Modèle | Pourquoi |
| --- | --- | --- |
| Personnages et expressions | Qwen-Image-Edit 2511, version GGUF Q4_K_M, avec la LoRA Lightning en 8 étapes | Il modifie une image de référence en gardant le même visage. Il remplace l'ancien script d'expressions faciales |
| Décors, icônes, médailles, drapeaux | Z-Image Turbo, version int8 | 8 étapes suffisent, et il tient en entier dans la VRAM |
| Détourage | BiRefNet | Il gère bien les cheveux |

Tous ont une licence Apache 2.0 ou MIT, qui permet un usage commercial. À éviter pour ce jeu : Qwen-Image 2.1 et FLUX.2 klein 9B ou dev, dont les licences limitent l'usage commercial.

## Installation

1. Installez [ComfyUI](https://www.comfy.org/download), dans une version récente : le détourage utilise des nœuds intégrés depuis peu.
2. Dans ComfyUI, ouvrez le gestionnaire d'extensions et installez **ComfyUI-GGUF** (de city96), puis redémarrez.
3. Depuis la racine du projet, téléchargez les modèles (36 Go) en indiquant le dossier de ComfyUI qui contient `models` :

```bash
python design/image_generation/generate_images.py models --download "CHEMIN/VERS/ComfyUI"
```

4. Gardez ComfyUI ouvert et vérifiez que rien ne manque :

```bash
python design/image_generation/generate_images.py check
```

L'application de bureau écoute souvent sur le port 8000 au lieu de 8188. Dans ce cas, ajoutez `--server http://127.0.0.1:8000` juste après `generate_images.py`.

## Ordre conseillé

### 1. Les références des personnages

Tout le reste des personnages en dépend. Le script redessine les anciens portraits, rangés dans `references/`.

```bash
python design/image_generation/generate_images.py generate "references/*"
python design/image_generation/generate_images.py sheet "references/*"
python design/image_generation/generate_images.py choose references/olympe 3
```

La planche des variantes est enregistrée dans `output/sheet.png`. Sans choix de votre part, la variante 1 est utilisée.

### 2. Les expressions, les cadres et les scènes à plusieurs

```bash
python design/image_generation/generate_images.py generate "characters/*" "backgrounds/ariane_ending.png"
```

### 3. Les décors, les icônes et les médailles

```bash
python design/image_generation/generate_images.py generate
```

Sans nom d'image, la commande génère tout ce qui manque : elle peut donc être interrompue et relancée. Les 14 icônes géométriques (flèches, plus, moins…) et les 16 drapeaux sont facultatifs, car les versions actuelles ne vieillissent pas. Ajoutez `--all` pour les refaire aussi.

### 4. L'installation dans le jeu

```bash
python design/image_generation/generate_images.py install
```

Le script détoure, recadre et redimensionne les images, ajoute les cadres de couleur, puis compose le logo et l'écran de chargement. Les anciennes images sont copiées dans `output/backup`.

## Réglages

- **Prompts** : tout est dans `prompts.json`. La partie `styles` change le style de toutes les images d'un coup, et `characters` décrit les personnages. La commande `list` affiche les prompts complets.
- **Refaire une image** : supprimez son dossier dans `output/variants`, ou demandez plus de variantes avec `--variants 8`. Les variantes existantes sont conservées.
- **Expression trop timide ou visage abîmé** : essayez `--quality best`. Elle n'utilise pas la LoRA et fait 20 étapes : c'est nettement plus lent.
- **Mémoire insuffisante** : remplacez Q4_K_M par Q4_K_S dans `workflows/edit_image.json` et `models.json`. Si tout va bien, Q5_K_S est un peu plus fidèle.
- **Utilisation à la main** : les fichiers de `workflows/` peuvent être glissés dans la fenêtre de ComfyUI.

| Type d'image | Taille générée | Taille dans le jeu |
| --- | --- | --- |
| Décors | 864 x 1536 | 1080 x 1920 |
| Salles du complexe | 1216 x 832 | 1080 x 720 |
| Expressions | 1024 x 1024 | 640 x 640, transparent |
| Icônes et médailles | 1024 x 1024 | 512 x 512, transparent |

## À vérifier ensuite

- Relisez chaque image, surtout les mains, les textes et la cohérence d'un même visage.
- `licenses/credits.json` cite les auteurs des anciennes images : retirez ceux dont les images sont remplacées.
- `loading.png` et `lupa_logo.png` sont le logo du studio et ne sont pas régénérés.
