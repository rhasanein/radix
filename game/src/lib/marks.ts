// Marks a language can have drawn under its letters, by the name a language
// file uses in "marks". Each is a function from a word to one mark per letter.

import { marks as khalil } from "./gammo.ts";

export type MarksOf = (word: string) => string[];

export const MARKS: Record<string, MarksOf> = { khalil };
