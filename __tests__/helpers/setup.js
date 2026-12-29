/* eslint-env jest */
/** Native modules, which do not exist during the tests. */

jest.mock('react-native-audio-api', () => {
  const React = require('react');
  const createNode = () => ({
    gain: { value: 1, setValueAtTime() {}, linearRampToValueAtTime() {} },
    connect() {}, start() {}, stop() {},
  });
  const createBuffer = () => ({
    duration: 1, length: 16000, sampleRate: 16000,
    getChannelData: () => new Float32Array(16000 * 6), copyToChannel() {},
  });
  class AudioContext {
    currentTime = 0;
    destination = {};
    createBufferSource = createNode;
    createGain = createNode;
    createBuffer = createBuffer;
    resume = () => Promise.resolve();
    suspend = () => Promise.resolve();
    decodeAudioData = () => Promise.resolve(createBuffer());
  }
  return {
    AudioContext,
    AudioManager: { setSystemOptions() {} },
    Audio: () => React.createElement('Audio'),
    decodeAudioData: () => Promise.resolve(createBuffer()),
  };
});

jest.mock('@dr.pogodin/react-native-fs', () => {
  const files = new Map();
  const read = path => {
    if (!files.has(path)) {
      throw new Error(`The file ${path} does not exist.`);
    }
    return files.get(path);
  };
  return {
    files,
    DocumentDirectoryPath: '/documents',
    exists: async path => files.has(path),
    readFile: async path => read(path),
    writeFile: async (path, content) => { files.set(path, content); },
    copyFile: async (from, to) => { files.set(to, read(from)); },
    moveFile: async (from, to) => { files.set(to, read(from)); files.delete(from); },
    unlink: async path => { files.delete(path); },
  };
});

jest.mock('react-native-in-app-review', () => ({
  __esModule: true,
  default: { isAvailable: () => true, RequestInAppReview: jest.fn(async () => true) },
}));

jest.mock('react-native-safe-area-context', () => ({
  SafeAreaProvider: ({ children }) => children,
  useSafeAreaFrame: () => ({ x: 0, y: 0, width: 384, height: 797 }),
  useSafeAreaInsets: () => ({ top: 24, bottom: 16, left: 0, right: 0 }),
}));

jest.mock('react-native/Libraries/Utilities/BackHandler', () => {
  const listeners = [];
  return {
    __esModule: true,
    default: {
      addEventListener: (_, listener) => {
        listeners.push(listener);
        return { remove: () => listeners.splice(listeners.indexOf(listener), 1) };
      },
      exitApp() {},
      /** Used by the tests. */
      mockPressBack: () => [...listeners].reverse().some(listener => listener()),
    },
  };
});

// The portraits are immediately converted into images
jest.mock('react-native-svg/lib/commonjs/fabric/NativeSvgViewModule', () => ({
  __esModule: true, default: { toDataURL: (_tag, _options, callback) => callback('image') },
}));
