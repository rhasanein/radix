// How far a player has got, and the answers so far if the experiment keeps
// them. It is saved in the browser. A browser can refuse storage (private
// windows, blocked cookies) or hold something else; the game then starts from
// the beginning and still plays, it just won't remember.

import type { Kind } from "./experiment.ts";

/** One try at one puzzle. */
export type Answer = {
  experiment: string;
  language: string;
  stop: string;
  kind: Kind;
  ask: string;
  answer: string;
  chose: string;
  right: boolean;
  try: number;
  ms: number;
};

export class Progress {
  readonly key: string;
  /** How many stops are solved. */
  solved = $state(0);
  answers: Answer[] = $state([]);

  constructor(key: string) {
    this.key = key;
    try {
      const { solved, answers } = JSON.parse(localStorage.getItem(key) ?? "");
      if (Number.isInteger(solved) && solved >= 0 && Array.isArray(answers)) {
        this.solved = solved;
        this.answers = answers;
      }
    } catch {
      // nothing saved, or nothing we can read
    }
  }

  save() {
    const { solved, answers } = this;
    try {
      localStorage.setItem(this.key, JSON.stringify({ solved, answers }));
    } catch {
      // nothing to do: this visit goes on without a save
    }
  }

  restart() {
    this.solved = 0;
    this.answers = [];
    this.save();
  }
}
