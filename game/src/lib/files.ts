// The files in languages/ and experiments/, built into the page. Each is its
// own chunk, fetched when it is played, so the game needs no server to ask.

import { parse, type Folder, type ReadFile } from "./experiment.ts";

type Files = Record<string, () => Promise<string>>;

const FILES: Record<Folder, Files> = {
  experiments: import.meta.glob("../../experiments/*.json", { query: "?raw", import: "default" }) as Files,
  languages: import.meta.glob("../../languages/*.json", { query: "?raw", import: "default" }) as Files,
};

export const readBuiltIn: ReadFile = async (folder, name) => {
  const file = `${folder}/${name}.json`;
  const read = FILES[folder][`../../${file}`];
  if (!read) throw new Error(`there is no ${file}`);
  return parse(file, await read());
};
