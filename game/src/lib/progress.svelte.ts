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
  /** Names this game on the results server, if it is ever sent there. */
  id = "";
  sent = $state(false);

  constructor(key: string) {
    this.key = key;
    try {
      const { solved, answers, id, sent } = JSON.parse(localStorage.getItem(key) ?? "");
      if (Number.isInteger(solved) && solved >= 0 && Array.isArray(answers)) {
        this.solved = solved;
        this.answers = answers;
        this.id = typeof id === "string" ? id : "";
        this.sent = sent === true;
      }
    } catch {
      // nothing saved, or nothing we can read
    }
  }

  save() {
    const { solved, answers, id, sent } = this;
    try {
      localStorage.setItem(this.key, JSON.stringify({ solved, answers, id, sent }));
    } catch {
      // nothing to do: this visit goes on without a save
    }
  }

  restart() {
    this.solved = 0;
    this.answers = [];
    this.id = "";
    this.sent = false;
    this.save();
  }
}
