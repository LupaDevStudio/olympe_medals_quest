# Prototype React Native

Prototype du jeu avec React Native, **sans Expo ni compilation en ligne**, pour Android et iPhone. Il contient trois écrans : le titre, la première scène de l'histoire et une équipe d'exemple. La version Kivy n'est pas modifiée : les textes et les images sont lus dans le même dossier `resources`.

## Préparation

Il faut Node 22.11 ou plus récent. Depuis ce dossier :

```bash
npm install
```

## iPhone, depuis un Mac

Il faut Xcode, installé depuis l'App Store et ouvert une première fois.

1. Installer les dépendances :

```bash
bundle install
```

```bash
cd ios && bundle exec pod install && cd ..
```

2. Ouvrir le projet. Toujours le fichier `.xcworkspace`, pas le `.xcodeproj` :

```bash
open ios/OlympesMedalsQuest.xcworkspace
```

3. Dans Xcode, choisir le projet, puis **Signing & Capabilities**, et sélectionner votre équipe Apple.
4. Brancher l'iPhone, le choisir en haut de la fenêtre et cliquer sur ▶.

Pour mesurer la fluidité, choisir la version optimisée : **Product > Scheme > Edit Scheme > Run > Build Configuration > Release**.

### Envoi sur l'App Store

1. Choisir **Any iOS Device** en haut de la fenêtre.
2. **Product > Archive**.
3. Dans la fenêtre qui s'ouvre : **Distribute App > App Store Connect**.

Aucun code Swift n'est à écrire. Ces déclarations sont déjà remplies :

- `ios/OlympesMedalsQuest/PrivacyInfo.xcprivacy` : données et fonctions utilisées ;
- `ios/OlympesMedalsQuest/Info.plist` : nom, orientation, polices et absence de chiffrement.

## Android

Avec Java 17 et le SDK Android :

```bash
cd android && ./gradlew assembleRelease
```

L'APK est créé dans `android/app/build/outputs/apk/release`. Il est signé avec la clé de test : il faudra votre propre clé pour le Play Store.

## Vérifications

```bash
npm test
```

```bash
npm run lint
```

## Ressources

La liste des images, l'équipe d'exemple et les icônes sont créées à partir du jeu Kivy, depuis le dossier principal :

```bash
python -m mobile.scripts.generate_assets
```

Après un changement de police dans `react-native.config.js` :

```bash
npx react-native-asset
```
