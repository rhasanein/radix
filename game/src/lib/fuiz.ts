// Turns an experiment into a quiz for Fuiz (https://fuiz.org), where a room of
// people answers the same puzzles live. Each puzzle becomes a multiple choice
// question with its clues above it. The comic doesn't go along.

import { shuffled, type Experiment, type Stop } from "./experiment.ts";

// What Fuiz takes, from its src/lib/limits.ts. Times are in ms, and only the
// ones its editor offers.
const MOST_OPTIONS = 8;
const LONGEST_TITLE = 500;
const TIME_TO_READ = 15_000;
const TIME_TO_ANSWER = 60_000;

export type FuizQuiz = {
  title: string;
  slides: {
    MultipleChoice: {
      title: string;
      introduce_question: number;
      time_limit: number;
      points_awarded: number;
      answers: { correct: boolean; content: { Text: string } }[];
    };
  }[];
};

export function toFuiz(experiment: Experiment, random?: () => number): FuizQuiz {
  return {
    title: experiment.title,
    slides: experiment.stops.map((stop) => {
      const title = titleOf(stop, experiment.questions[stop.puzzle.kind]);
      const { options, answer } = stop.puzzle;
      if (title.length > LONGEST_TITLE)
        throw new Error(`${stop.name}: fuiz takes up to ${LONGEST_TITLE} letters, and its clues and question are ${title.length}`);
      if (options.length > MOST_OPTIONS)
        throw new Error(`${stop.name}: fuiz takes up to ${MOST_OPTIONS} answers, and this has ${options.length}`);
      return {
        MultipleChoice: {
          title,
          introduce_question: TIME_TO_READ,
          time_limit: TIME_TO_ANSWER,
          points_awarded: 1000,
          // fuiz only shuffles if the host asks it to, and ours has the answer first
          answers: shuffled(options, random).map((option) => ({
            correct: option === answer,
            content: { Text: option },
          })),
        },
      };
    }),
  };
}

// "gok-ti: I walk · gok-be: I walked · how do you say “we walked”?"
function titleOf({ puzzle }: Stop, question: string): string {
  const clues = puzzle.clues.map(({ say, means }) => `${say}: ${means}`);
  return [...clues, question.replace("{}", () => puzzle.ask)].join(" · ");
}
