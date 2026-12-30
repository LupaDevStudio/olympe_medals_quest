# Olympe's Medals Quest

Mobile management game for Android and iPhone, made with React Native by LupaDevStudio.

You are Phil, a coach recruited by Olympe, the president of the island of Elysia. Train your athletes, promote the most absurd sports and win medals at the FIGHT, the great international competition organised every four years!

- Every quarter, choose three activities for each athlete: trainings, jobs, rest, interviews, competitions...
- Every four years, register your athletes to the FIGHT, study the rivals and choose the tactics of each round.
- Fulfil the missions of Olympe and the contracts of the sponsors, and take difficult decisions.
- Recruit athletes, lobby for new sports and expand your sports complex.
- Follow the story until one of the two endings, then continue as long as you want.

The game is available in French, English, German, Spanish, Italian and Brazilian Portuguese, with three levels of difficulty. It works without Internet.

The first version, made with Python and Kivy, is still in the branch `feature/version-1.0.9`.

## Installation

Node 22.11 or later is needed.

```bash
npm install
```

## Android

Java 17 and the Android SDK are needed. To launch the game on a phone connected to the computer, with the changes of the code displayed immediately:

```bash
npm start
```

```bash
npm run android
```

To create the file to install on a phone, in `android/app/build/outputs/apk/release`:

```bash
cd android && ./gradlew assembleRelease
```

To create the file to send to the Play Store, in `android/app/build/outputs/bundle/release`:

```bash
cd android && ./gradlew bundleRelease
```

Without any other configuration, these files are signed with a test key, which is refused by the Play Store. To use your own key, write these lines in `~/.gradle/gradle.properties`, outside of this repository:

```properties
OLYMPE_STORE_FILE=/path/to/the/key.keystore
OLYMPE_STORE_PASSWORD=...
OLYMPE_KEY_ALIAS=...
OLYMPE_KEY_PASSWORD=...
```

The game keeps the id of its first version, `lupadevstudio.com.olympes_medals_quest`. An update signed with the same key thus keeps the saves of the players.

## iPhone, from a Mac

1. Install Xcode from the App Store, and open it once.
2. Install the libraries. This must be done again after each change of the dependencies in `package.json`:

```bash
bundle install
```

```bash
cd ios && bundle exec pod install && cd ..
```

3. Open the project. It is always the file `.xcworkspace`, and not `.xcodeproj`:

```bash
open ios/OlympesMedalsQuest.xcworkspace
```

4. Click on the project, then on **Signing & Capabilities**, and choose your Apple team.
5. Connect the iPhone, choose it at the top of the window and click on ▶.

To measure the speed of the game, use the optimised version: **Product > Scheme > Edit Scheme > Run > Build Configuration > Release**.

To send the game to the App Store:

1. Choose **Any iOS Device** at the top of the window.
2. **Product > Archive**.
3. In the window which opens: **Distribute App > App Store Connect**.

There is no Swift code to write, and the declarations are already filled: `PrivacyInfo.xcprivacy` (no data are collected) and `Info.plist`.

## New version

The version is written in `package.json`. This command changes it for Android, for iOS and in the settings of the game:

```bash
npm version 1.2.0 --no-git-tag-version
```

## Checks

```bash
npm test
```

```bash
npm run lint
```

One of the tests plays nine years of the game and compares each quarter with the first version, made with Python. After a wanted change of the rules, update this reference with:

```bash
UPDATE_REFERENCE=1 npm test -- reference
```

## Organisation of the code

| Folder of `src` | Content |
| --- | --- |
| `engine` | Rules of the game, without any display. `constants.ts` contains the balancing |
| `i18n` | Texts, and formats of the numbers |
| `theme` | Colors, sizes and fonts. All the sizes are in units which depend on the screen |
| `components` | Buttons, cards, lists... used by the screens |
| `screens` | One file or one folder for each screen |
| `popups` | Messages, questions and other popups |
| `animations` | Calendar, and climb of the competitors |
| `guides` | Explanations displayed on the screens during the first years |
| `portraits` | Faces of the athletes, drawn from their id |
| `pictograms` | Animated drawings of the sports |
| `audio` | Effects, musics and voices |
| `storage` | File with the saves |
| `app` | Navigation, popups displayed, back button of the phone |
| `assets` | Lists of the files of `resources`, created by a script |

| File of `resources` | Content |
| --- | --- |
| `languages/<language>.json` | Texts of the interface: `(s)` or `(goal\|goals)` gives the plural of a word |
| `languages/dialogs_*.json` | Texts of the dialogs |
| `languages/characters_*.json` | Names and titles of the characters |
| `events.json` | Conditions and effects of the dialogs |
| `activities.json`, `rooms.json`, `sports_complex.json`, `sports.json` | Balancing |
| `dilemmas.json`, `sponsors.json`, `traits.json` | Decisions (their dialogs are named `dilemma_...`), sponsors and traits of the athletes |

The scenario is also in the Word document `Olympe_updated.docx`.

## Images, sounds and fonts

The scripts which create them are in `design`, with their own explanations. They need Python 3.10 or later:

```bash
pip install -r design/requirements.txt
```

After adding or removing a file in `resources`, update the lists of `src/assets`:

```bash
python scripts/generate_assets.py
```

After changing the logo, create the icons of the applications:

```bash
python scripts/generate_assets.py --icons
```

After changing a font in `react-native.config.js`:

```bash
npx react-native-asset
```
