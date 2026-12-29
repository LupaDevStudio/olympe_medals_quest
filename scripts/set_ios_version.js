/**
 * Copy the version of package.json in the iOS project, Android reading it directly.
 *
 * It is launched by `npm version 1.2.0 --no-git-tag-version`.
 */
const fs = require('fs');

const { version } = require('../package.json');

const PATH = 'ios/OlympesMedalsQuest.xcodeproj/project.pbxproj';
const [major, minor, patch] = version.split('.').map(Number);
const project = fs.readFileSync(PATH, 'utf8')
  .replace(/MARKETING_VERSION = [^;]+;/g, `MARKETING_VERSION = ${version};`)
  // This number must increase for each file sent to the App Store
  .replace(
    /CURRENT_PROJECT_VERSION = [^;]+;/g,
    `CURRENT_PROJECT_VERSION = ${major * 10000 + minor * 100 + patch};`);
fs.writeFileSync(PATH, project);
