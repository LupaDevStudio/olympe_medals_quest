/**
 * File with all the data of the user.
 *
 * It has the same name and the same content as in the first version of the game, whose saves are
 * thus kept on the phones when the application is updated.
 */
import {
  copyFile, DocumentDirectoryPath, exists, moveFile, readFile, unlink, writeFile,
} from '@dr.pogodin/react-native-fs';

import type { Data } from '../engine/types';

const PATH = `${DocumentDirectoryPath}/data.json`;
/** Copy of the last readable data. */
const PATH_BACKUP = `${DocumentDirectoryPath}/data_backup.json`;
const PATH_TEMPORARY = `${DocumentDirectoryPath}/data_new.json`;

async function readData(path: string): Promise<Data | null> {
  try {
    return await exists(path) ? JSON.parse(await readFile(path, 'utf8')) : null;
  } catch {
    // The file has been damaged
    return null;
  }
}

/** Returns `null` the first time that the application is opened. */
export async function readSaves(): Promise<Data | null> {
  const data = await readData(PATH);
  if (data !== null) {
    copyFile(PATH, PATH_BACKUP).catch(() => {});
    return data;
  }
  // The application may have been closed while the file was being replaced
  return await readData(PATH_TEMPORARY) ?? readData(PATH_BACKUP);
}

/** The previous file is only replaced once the new one is complete. */
async function replaceFile(content: string): Promise<void> {
  await writeFile(PATH_TEMPORARY, content, 'utf8');
  if (await exists(PATH)) {
    await unlink(PATH);
  }
  await moveFile(PATH_TEMPORARY, PATH);
}

let waitingContent: string | null = null;
let isWriting = false;

/** Write the last data, the ones asked during the writing being grouped. */
export async function writeSaves(data: Data): Promise<void> {
  waitingContent = JSON.stringify(data);
  if (isWriting) {
    return;
  }
  isWriting = true;
  while (waitingContent !== null) {
    const content: string = waitingContent;
    waitingContent = null;
    await replaceFile(content).catch(() => {});
  }
  isWriting = false;
}
