module.exports = {
  preset: '@react-native/jest-preset',
  testMatch: ['**/__tests__/*.test.{ts,tsx}'],
  setupFiles: ['./__tests__/helpers/setup.js'],
  // The sounds are replaced by their path, like the images
  moduleNameMapper: { '\\.(wav|mp3)$': '<rootDir>/__tests__/helpers/sound.js' },
};
