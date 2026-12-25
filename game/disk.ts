// Reads the files in languages/ and experiments/ from disk, for the commands
// and the tests. The page has them built in (src/lib/files.ts).

import { readdirSync, readFileSync } from "node:fs";
import { basename } from "node:path";
import { parse, type Folder, type ReadFile } from "./src/lib/experiment.ts";

export const names = (folder: Folder): string[] =>
  readdirSync(new URL(folder, import.meta.url)).map((file) => basename(file, ".json"));

export const open: ReadFile = async (folder, name) => {
  const file = `${folder}/${name}.json`;
  let text;
  try {
    text = readFileSync(new URL(file, import.meta.url), "utf8");
  } catch {
    throw new Error(`there is no ${file}`);
  }
  return parse(file, text);
};
