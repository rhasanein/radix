/**
 * node lisp/cli.ts examples/hit.lisp           print the JavaScript
 * node lisp/cli.ts --tree examples/hit.lisp    print the syntax tree instead
 * echo "(+ 1 2)" | node lisp/cli.ts            read the Lisp from a pipe
 */

import { readFileSync } from "node:fs";
import { parseArgs } from "node:util";
import { compile, LispError } from "./compile.ts";
import { read } from "./read.ts";

const { values, positionals } = parseArgs({
  options: { tree: { type: "boolean", default: false } },
  allowPositionals: true,
});
const [file] = positionals;

try {
  const lisp = readFileSync(file ?? 0, "utf8");
  console.log(values.tree ? JSON.stringify(read(lisp), null, 2) : compile(lisp));
} catch (error) {
  if (!(error instanceof LispError)) throw error;
  const place = error.at ? `:${error.at.line}:${error.at.column}` : "";
  console.error(`${file ?? "input"}${place}: ${error.message}`);
  process.exitCode = 1;
}
