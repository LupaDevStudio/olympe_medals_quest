# Régénérer les images du jeu

Ce dossier contient de quoi refaire toutes les images avec **ComfyUI**, sur une carte de 16 Go de VRAM et 32 Go de RAM. Un script envoie les prompts à ComfyUI, vous choisissez les meilleures variantes, puis il les met au bon format dans `resources/images`.

## Pourquoi ComfyUI et ces modèles

ComfyUI est gratuit, tourne en local, gère bien les modèles plus gros que la VRAM et se pilote par script.

| Usage | Modèle | Pourquoi |
| --- | --- | --- |
| Décors et arènes | Z-Image Turbo, version int8 | 8 étapes suffisent, et il suit bien la description |
| Références des personnages, expressions, cadres et scènes à plusieurs | FLUX.2 klein 4B, version fp8 | Il modifie une image de référence en 4 étapes, en gardant le même visage |
| Détourage | BiRefNet | Il gère bien les cheveux |
| Zoom sur un décor | Real-ESRGAN x4plus | Il agrandit l'image sans la redessiner |

Le modèle et son encodeur de texte tiennent ensemble dans 16 Go de VRAM. C'est ce qui évite de les recharger à chaque image. Tous ont une licence Apache 2.0, MIT ou BSD, qui permet un usage commercial. À éviter pour ce jeu : Qwen-Image 2.1 et FLUX.2 klein 9B ou dev, dont les licences limitent l'usage commercial.

## Installation

1. Installez [ComfyUI](https://www.comfy.org/download), dans une version récente : le détourage utilise des nœuds intégrés depuis peu.
2. Aucune extension n'est nécessaire.
3. Depuis la racine du projet, téléchargez les modèles (17 Go) en indiquant le dossier de ComfyUI qui contient `models` :

```bash
python design/image_generation/generate_images.py models --download "CHEMIN/VERS/ComfyUI"
```

4. Gardez ComfyUI ouvert et vérifiez que rien ne manque :

```bash
python design/image_generation/generate_images.py check
```

L'application de bureau écoute souvent sur le port 8000 au lieu de 8188. Dans ce cas, ajoutez `--server http://127.0.0.1:8000` juste après `generate_images.py`.

## La page de sélection

Le plus simple est de tout faire depuis le navigateur, avec ComfyUI ouvert :

```bash
python design/image_generation/app.py
```

- **Cliquer sur une image** la choisit, et cliquer de nouveau annule le choix. « Agrandir » permet de comparer les variantes avec les flèches du clavier.
- **Ajouter** crée de nouvelles variantes. **Remplacer** fait de même, puis supprime les anciennes, sauf celle qui est choisie. Les nouvelles sont toujours différentes des précédentes.
- **Compléter** et **Remplacer les non choisies** font la même chose pour tout un personnage, y compris pour les images choisies qui ont une remarque : leur choix est gardé en attendant.
- **Remarque** : notez ce qui ne va pas, puis utilisez « Copier le bilan » pour tout récupérer.
- **Exporter les choix** télécharge une archive avec les décors, les arènes, l'écran titre et les références choisis, et des planches pour comparer leur style.
- **Installer dans le jeu** n'installe que les images choisies, refait les vignettes des salles et met à jour `src/assets/images.ts`. Attendez le message « Installation terminée » avant d'envoyer les images.

La page contient aussi deux autres sections, qui utilisent la même file d'attente :

- **Images animées** : elles partent de l'image choisie dans les autres sections. Comparez en qualité « rapide », puis ajoutez une variante « nette » pour celles que vous gardez. Le jeu ne les affiche pas encore.
- **Musiques** : elles s'écoutent telles qu'elles seront dans le jeu, avec le même volume. « Écouter la boucle » joue la fin suivie du début. Il faut `pip install numpy soundfile`.

Leurs modèles se téléchargent à part : voir `design/video_generation/README.md` et `design/sounds/README.md`.

Les choix sont les mêmes que ceux de la commande `choose`. Si les prompts changent, relancez la page. L'option `--server` indique une autre adresse de ComfyUI, comme ci-dessus, et `--batch 2` réduit la mémoire utilisée.

## Ordre conseillé

Les commandes ci-dessous font la même chose que la page.

### 1. Les références des personnages

Tout le reste des personnages en dépend. Le script part des premiers portraits du jeu, rangés dans `originals/` : il place chaque tête au même endroit et à la même taille, puis FLUX.2 klein redessine l'image en haute définition, de face et avec une expression neutre. C'est ce qui garde le style d'origine, alors qu'un prompt seul donne un dessin animé.

La `description` du personnage dans `prompts.json` corrige l'original : âge, vêtements, regard. Pour changer sa coiffure, ajoutez `changed_hairstyle`. Trois personnages n'ont pas de portrait d'origine et reprennent le style d'un autre : Argus, l'agent du guichet (à partir de Simon), Icare (à partir de Phil) et l'inspecteur des haltères (à partir de Midas, puisque c'est lui sous le déguisement).

```bash
python design/image_generation/generate_images.py generate "references/*"
python design/image_generation/generate_images.py sheet "references/*"
python design/image_generation/generate_images.py choose references/olympe 3
```

La planche des variantes est enregistrée dans `output/sheet.png`, puis `sheet_2.png`, etc. s'il y a plus de quatorze images. La commande `choose` accepte plusieurs images à la suite : `choose references/olympe 2 references/phil 1`. Sans choix de votre part, la variante 1 est utilisée. L'expression neutre du jeu est la référence elle-même, simplement détourée.

Si vous changez de référence après coup, relancez les expressions du personnage avec `--redo`.

Certains personnages ont une correction (`retouch` dans `prompts.json`), par exemple Icare pour le rouge de son nez. Générez-la et choisissez une variante de la même façon : elle remplace ensuite la référence pour toutes les autres images.

```bash
python design/image_generation/generate_images.py generate "retouches/*"
python design/image_generation/generate_images.py sheet "retouches/*"
python design/image_generation/generate_images.py choose retouches/icarus 2
```

### 2. Les expressions, les cadres et les scènes à plusieurs

```bash
python design/image_generation/generate_images.py generate "characters/*" "backgrounds/ariane_ending.png"
```

Ariane tient un stylo dans trois expressions : `thinking`, `disinterested` et `worry`. Vérifiez que c'est le même sur les trois, et que la main est correcte.

Sans `--redo`, le script ne refait pas une image qui a déjà des variantes. Si vous avez généré les personnages avant la dernière mise à jour des prompts, relancez celles qui sont nouvelles ou dont la description a changé :

```bash
python design/image_generation/generate_images.py generate "characters/ariane/thinking.png" "characters/ariane/disinterested.png" "characters/ariane/worry.png" "characters/hector/worry.png" "characters/narcisse/embarrassed.png" "characters/narcisse/blushing.png" "characters/midas/proud.png" "characters/midas/disinterested.png" "characters/clio/happy.png" "characters/clio/malicious.png" "characters/icarus/proud.png" "backgrounds/fight_harbour.jpg" --redo
```

### 3. Les décors

Pour les décors seuls, vérifiez d'abord les lieux qui n'ont pas encore d'image dans le jeu :

```bash
python design/image_generation/generate_images.py generate "backgrounds/*"
```

L'histoire se lit dans des bulles qui couvrent la moitié basse de l'écran : les prompts placent donc l'essentiel en haut de l'image. `canteen_dark` et `canteen_birthday` modifient la cantine choisie. Si vous changez de cantine, refaites-les avec `--redo`. Tant qu'un décor manque, le jeu utilise le plus proche (`CLOSEST_BACKGROUNDS` dans `src/components/Background.tsx`).

Puis, pour tout le reste :

```bash
python design/image_generation/generate_images.py generate
```

Sans nom d'image, la commande génère tout ce qui manque : elle peut donc être interrompue et relancée.

Les médailles, les drapeaux et le logo gardent leurs images actuelles : un modèle de diffusion ne donne pas des formes assez nettes et régulières.

Les icônes de l'interface ne viennent pas de ComfyUI : elles sont dessinées par `python design/icons/generate_icons.py`.

Les 30 icônes des sports sont encore à part : ce sont des poses des pictogrammes animés de `design/pictograms/pictograms.py`. Après une modification, relancez `python design/pictograms/generate_icons.py`.

### 4. L'installation dans le jeu

```bash
python design/image_generation/generate_images.py install
```

Le script détoure, recadre et redimensionne les images, ajoute les cadres de couleur, puis compose l'écran de chargement. Les anciennes images sont copiées dans `output/backup`.

React Native ne trouve que les images de la liste `src/assets/images.ts`. Mettez-la à jour après chaque installation, sinon les nouvelles expressions ne s'affichent pas :

```bash
python scripts/generate_assets.py
```

### 5. L'écran titre

L'affiche `title/illustration.jpg` montre Olympe devant, avec Phil et Diane. Ses variantes alternent entre quatre nouvelles compositions, faites à partir des références des trois personnages, et quatre retouches de l'affiche **choisie**. La page indique le nom de chacune : générez-en huit à la fois pour les avoir toutes.

Il faut d'abord les références d'Olympe, de Phil et de Diane, et une affiche choisie pour les retouches.

```bash
python design/image_generation/generate_images.py generate "title/*" --variants 8
```

```bash
python design/image_generation/generate_images.py sheet "title/*"
```

```bash
python design/image_generation/generate_images.py choose title/illustration.jpg 4
```

```bash
python design/image_generation/generate_images.py install "title/*"
```

Le haut de l'image reste vide pour le logo, dessiné par `design/title_screen/generate_logo.py`. Tant que l'affiche n'existe pas, le jeu montre Olympe devant son bureau.

## Réglages

- **Prompts** : tout est dans `prompts.json`. La partie `styles` change le style de toutes les images d'un coup, et `characters` décrit les personnages. La commande `list` affiche les prompts complets.
- **Refaire une image** : ajoutez `--redo` à la commande `generate`, qui supprime d'abord les anciennes variantes, ou demandez plus de variantes avec `--variants 8`. Sans `--redo`, les variantes existantes sont conservées. Avec `--keep-chosen` en plus, les images dont vous avez choisi une variante ne sont pas touchées.
- **Expressions** : dans `characters`, chaque expression a un visage (`face`) et parfois une position de la tête (`pose`) ou un geste (`gesture`). Mettez les yeux fermés dans `pose` (« Her eyes are gently closed ») : l'intensité ne dose alors que le sourire. Pour un clin d'œil, gardez `strength` à 1. Décrivez le visage en quelques mots : plus il y a de détails, plus le modèle grimace. Pour comparer plusieurs descriptions, remplacez-la par une liste : la variante 1 utilise la première, la 2 la deuxième, etc. Le réglage `strength`, à ajouter à une expression ou en option de la commande (`--strength 0.5`), dose l'intensité entre 0 (visage neutre) et 1. Il ne change ni la pose ni le geste. Avec plusieurs valeurs (`--strength 0.4 0.6 0.8 1`), la planche les compare : une variante par valeur, dans l'ordre. Le jeu utilise l'expression la plus proche quand une image manque.
- **Style des décors** : tous les décors et les arènes viennent de Z-Image, avec la même description de style, « lisse » (`background` et `arena` dans `styles`). Les décors choisis avant gardent celle du bureau d'Olympe (`"style": "background_office"`). Ne la modifiez pas à la légère : changer quelques mots change tout le style. Décrivez plutôt mieux chaque lieu, avec un élément proche au premier plan, des matières et une lumière précise. Évitez les foules, toujours mal dessinées. FLUX.2 klein a été comparé et donne des lieux trop pâles. Le style lisse transforme les extérieurs en maquettes : ils comparent donc deux autres styles (`styles`), « semi-réaliste » et « grandeur nature ». Évitez aussi les miroirs, aux reflets toujours faux.
- **Homogénéisation** : cette section donne le même rendu à tous les décors choisis, en gardant leur composition. Elle compare l'image originale et la version homogénéisée : textures lissées, ombres bleutées comme dans le bureau, puis img2img léger avec Z-Image. Cette dernière est choisie d'office, il suffit de changer les exceptions. Les deux cantines très sombres ont en plus une version « couleurs », sans Z-Image. Une dernière étape, sans IA, rend de la profondeur et de la netteté (`output/finished`). `corrections` retire au passage de faux mots ou des personnes, pour une variante précise. Les images proches d'une photo sont dans `strong`, les autres dans `light` (`harmonization` dans `prompts.json`). Le bureau, le couloir, les médailles, le bureau d'Hector et le dîner de gala servent de modèles et ne changent pas. La version choisie remplace l'originale dans le jeu, les images animées et l'export. Il faut `pip install numpy`.
- **Zoom sur un décor** : les images de type `zoom` agrandissent une partie d'un décor choisi, sans la redessiner, pour garder exactement son style. Le script trouve lui-même l'objet noir, comme le téléphone. S'il se trompe, « Centrer à la main » permet de cliquer dessus. Les variantes ont des largeurs différentes (`widths`). Ne demandez pas au modèle d'ajouter un objet à un décor : il repeint toute la pièce. Mettez-le dès le départ dans le prompt du décor.
- **Partir d'une autre expression** : `based_on` donne les expressions à modifier, et `edit` décrit seulement ce qui change. `embarrassed_clay` part ainsi d'`embarrassed`, avec l'argile de `happy_clay`.
- **Portraits du générique** : ils partent de l'expression `happy` choisie, pour que tout le monde sourie. Choisissez-la avant de les générer.
- **Refaire un visage de zéro** : ne partez pas de la description seule, qui donne un dessin animé. Mettez `"is_new_character": true` avec le portrait d'un autre personnage, pour son style. `original` peut aussi être une liste de portraits : la variante 1 utilise le premier, la 2 le deuxième, etc. C'est le cas d'Olympe, à partir de Daphnée et d'Ariane.
- **Corriger une référence** : `changes` ajoute une consigne au prompt de la référence, par exemple pour l'âge.
- **Fond entre les mèches** : le détourage laisse parfois du fond gris entre les cheveux longs. L'installation le retire pour les personnages qui ont `hair_bottom` dans `prompts.json` : c'est la limite basse des cheveux, pour ne pas toucher aux vêtements clairs.
- **Cadrage des expressions** : le modèle recule souvent un peu quand les bras sont visibles. Le script compare chaque expression à sa référence, puis remet la tête à la même place et à la même taille.
- **Nouveau personnage** : sans portrait de départ, mettez `"is_new_character": true` dans `original` et indiquez le portrait dont il doit reprendre le style.
- **Vitesse** : les variantes d'une même image sont calculées en un seul lot (`--batch 4` par défaut), et les expressions en 768 x 768. Pour aller encore plus vite pendant les essais, demandez une seule variante avec `--variants 1`.
- **Mémoire insuffisante** : essayez `--batch 2` ou `--batch 1`, surtout pour les décors.
- **Utilisation à la main** : les fichiers de `workflows/` peuvent être glissés dans la fenêtre de ComfyUI.

| Type d'image | Taille générée | Taille dans le jeu |
| --- | --- | --- |
| Décors | 864 x 1536 | 1080 x 1920 |
| Arènes des épreuves | 1344 x 768 | 1080 x 617, en bandeau |
| Références et expression neutre | 1024 x 1024 | 640 x 640, transparent |
| Autres expressions | 768 x 768 | 640 x 640, transparent |

## À vérifier ensuite

- Relisez chaque image, surtout les mains, les textes et la cohérence d'un même visage.
- `licenses/credits.json` cite les auteurs des anciennes images : retirez ceux dont les images sont remplacées.
- `loading.png` et `lupa_logo.png` sont le logo du studio et ne sont pas régénérés.
