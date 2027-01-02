const { getDefaultConfig, mergeConfig } = require('@react-native/metro-config');

const defaultConfig = getDefaultConfig(__dirname);

/** @type {import('@react-native/metro-config').MetroConfig} */
module.exports = mergeConfig(defaultConfig, {
  // Format of the generated musics, which can be looped without any silence
  resolver: { assetExts: [...defaultConfig.resolver.assetExts, 'ogg'] },
});
