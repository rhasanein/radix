<!-- One stop: its strip and its puzzle. Once solved, it draws the stop after
     it, so the page grows one stop at a time, and the last one draws `ending`. -->
<script lang="ts">
  import { tick, type Snippet } from "svelte";
  import type { Kind, Linked, Stop } from "./experiment.ts";
  import type { Progress } from "./progress.svelte.ts";
  import Puzzle from "./Puzzle.svelte";
  import NextStop from "./Stop.svelte";
  import Strip from "./Strip.svelte";

  type Props = {
    stop: Linked<Stop>;
    index?: number;
    /** The experiment's name, if its answers are kept. */
    keep?: string;
    questions: Record<Kind, string>;
    progress: Progress;
    ending: Snippet;
  };
  let { stop, index = 0, keep, questions, progress, ending }: Props = $props();

  const solved = $derived(index < progress.solved);
  const shownAt = performance.now();
  let place: HTMLElement;

  async function answered(chose: string, right: boolean) {
    if (keep) {
      const { kind, ask, answer } = stop.puzzle;
      // tries made before the page was reloaded still count
      const before = progress.answers.filter((past) => past.stop === stop.name).length;
      progress.answers.push({
        experiment: keep,
        language: stop.language,
        stop: stop.name,
        kind,
        ask,
        answer,
        chose,
        right,
        try: before + 1,
        ms: Math.round(performance.now() - shownAt),
      });
    }
    if (right) progress.solved = index + 1;
    progress.save();
    if (!right) return;
    await tick();
    place.nextElementSibling?.scrollIntoView({ behavior: "smooth", block: "start" });
  }
</script>

{#if stop.strip.length > 0}<Strip panels={stop.strip} />{/if}
<div bind:this={place}><Puzzle {stop} {questions} {solved} onanswer={answered} /></div>

{#if solved && stop.next}
  <NextStop stop={stop.next} index={index + 1} {keep} {questions} {progress} {ending} />
{:else if solved}
  {@render ending()}
{/if}
