// Writes an experiment as a quiz file Fuiz can import (create, then upload):
//
//     node to-fuiz.ts new-forms > new-forms.toml
//     node to-fuiz.ts new-forms fusional-1 > new-forms.toml

import { stringify } from "smol-toml";
import { open } from "./disk.ts";
import { load } from "./src/lib/experiment.ts";
import { toFuiz } from "./src/lib/fuiz.ts";

const [experiment, language] = process.argv.slice(2);
try {
  if (!experiment) throw new Error("which experiment? node to-fuiz.ts <experiment> [language]");
  process.stdout.write(stringify(toFuiz(await load(open, experiment, language))));
} catch (error) {
  console.error((error as Error).message);
  process.exitCode = 1;
}
