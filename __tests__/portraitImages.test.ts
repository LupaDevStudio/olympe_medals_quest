/** Queue of the portraits converted into images. */
import { getPortraitKey, PortraitRequest, PAUSE_MOVING, PAUSE_STOPPED, PORTRAITS } from '../src/portraits/images';

const createRequest = (id: string): PortraitRequest => ({
  key: getPortraitKey(id, 20, 'normal'), id, gender: 'female', age: 20, mood: 'normal' });

test('the portraits are converted one after the other, only once', () => {
  const [first, second] = [createRequest('a'), createRequest('b')];
  const listener = jest.fn();
  const unsubscribe = PORTRAITS.subscribe(listener);
  PORTRAITS.request([first, second, first]);
  expect(listener).toHaveBeenCalledTimes(1);
  expect(PORTRAITS.getNext()).toBe(first);
  // An answer coming too late is ignored
  PORTRAITS.finish(second.key, 'image');
  expect(PORTRAITS.getNext()).toBe(first);
  PORTRAITS.finish(first.key, 'image');
  expect(PORTRAITS.get(first.key)).toBe('image');
  expect(PORTRAITS.getNext()).toBe(second);
  PORTRAITS.request([first]);
  // The next ones are not blocked by a failure
  PORTRAITS.finish(second.key, null);
  expect(PORTRAITS.getNext()).toBeNull();
  expect(PORTRAITS.get(second.key)).toBeUndefined();
  unsubscribe();
});

test('nothing is converted while a list is moving', () => {
  PORTRAITS.pause(PAUSE_MOVING);
  expect(PORTRAITS.getPause()).toBeGreaterThan(1000);
  PORTRAITS.pause(PAUSE_STOPPED);
  expect(PORTRAITS.getPause()).toBeLessThan(1000);
});
