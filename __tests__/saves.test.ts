/** File with the data of the user. */
import { readSaves, writeSaves } from '../src/storage/saves';

const { files } = require('@dr.pogodin/react-native-fs') as { files: Map<string, string> };
beforeEach(() => files.clear());

test('nothing to read the first time', async () => {
  expect(await readSaves()).toBeNull();
});

test('only the last data are written when there are several saves', async () => {
  await Promise.all([1, 2, 3].map(money => writeSaves({ money })));
  await new Promise<void>(resolve => { setTimeout(resolve, 10); });
  expect(await readSaves()).toEqual({ money: 3 });
});

test('a damaged file is replaced by the last readable one', async () => {
  await writeSaves({ money: 1 });
  await readSaves();
  for (const content of ['', '{"money": ']) {
    files.set('/documents/data.json', content);
    expect(await readSaves()).toEqual({ money: 1 });
  }
});
