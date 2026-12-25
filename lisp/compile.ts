import { generate } from "./generate.ts";
import { LispError, read } from "./read.ts";

export { LispError };

/** Lisp in, JavaScript out. */
export function compile(lisp: string): string {
  const tree = read(lisp);
  try {
    return generate(tree);
  } catch (error) {
    // the generator goes as deep as the tree, so it can run out of stack too
    if (error instanceof RangeError) throw new LispError("the forms are nested too deep", null);
    throw error;
  }
}
