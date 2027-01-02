module.exports = {
  root: true,
  extends: '@react-native',
  rules: {
    // The sizes depend on the ones of the screen
    'react-native/no-inline-styles': 'off',
    'react/no-unstable-nested-components': ['warn', { allowAsProps: true }],
  },
};
