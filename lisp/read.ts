import { readFileSync } from "node:fs";
import peggy from "peggy";
import type { Place, Statement } from "./tree.ts";

/** A problem in the Lisp, and where it is. */
export class LispError extends Error {
  readonly at: Place | null;

  constructor(message: string, at: Place | null) {
    super(message);
    this.name = "LispError";
    this.at = at;
  }
}

const grammar = readFileSync(new URL("grammar.peggy", import.meta.url), "utf8");
const parser = peggy.generate(grammar);

/** Lisp text in, its syntax tree out. */
export function read(lisp: string): Statement[] {
  try {
    return parser.parse(lisp);
  } catch (error) {
    if (error instanceof parser.SyntaxError) {
      const { line, column } = error.location.start;
      throw new LispError(explain(error), { line, column });
    }
    // reading a form calls the parser again for every form inside it
    if (error instanceof RangeError) throw new LispError("the forms are nested too deep", null);
    throw error;
  }
}

type SyntaxError = InstanceType<typeof parser.SyntaxError>;

/** Peggy's own message lists everything that could have come next, spaces too. */
function explain(error: SyntaxError): string {
  if (!error.expected) return error.message;
  // only the rules given a name in the grammar say something a reader can use
  let wanted = error.expected.flatMap((e) => (e.type === "other" ? e.description : []));
  wanted = [...new Set(wanted)].filter((w) => w !== "a space");
  if (VALUE.every((w) => wanted.includes(w)))
    wanted = ["a value", ...wanted.filter((w) => !VALUE.includes(w))];
  const found = error.found === null ? "the text ended" : `found "${error.found}"`;
  return wanted.length > 0 ? `expected ${wanted.join(" or ")}, but ${found}` : `unexpected ${found}`;
}

const VALUE = ["a number", "a string", "true or false", "a name", '"("'];
