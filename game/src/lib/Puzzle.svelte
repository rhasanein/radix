<!-- A few words with their meanings, a question, and the answers to pick from.
     `onanswer` gets every choice, right or wrong. -->
<script lang="ts">
  import { check, shuffled, type Kind, type Stop } from "./experiment.ts";
  import Word from "./Word.svelte";

  type Props = {
    stop: Stop;
    questions: Record<Kind, string>;
    solved: boolean;
    onanswer: (choice: string, right: boolean) => void;
  };
  let { stop, questions, solved, onanswer }: Props = $props();

  const puzzle = $derived(stop.puzzle);
  const options = $derived(shuffled(puzzle.options));
  const [before, after] = $derived(questions[puzzle.kind].split("{}"));
  let wrong: string[] = $state([]);

  function choose(option: string) {
    const right = check(puzzle, option);
    if (!right) wrong.push(option);
    onanswer(option, right);
  }
</script>

<section class={["relay", { done: solved }]}>
  <h2>{stop.heading}</h2>
  <dl>
    {#each puzzle.clues as clue}
      <dt><Word text={clue.say} marks={stop.marks} /></dt>
      <dd>{clue.means}</dd>
    {/each}
  </dl>
  <p class="question">
    {before}{#if puzzle.kind === "read"}<b><Word text={puzzle.ask} marks={stop.marks} /></b
      >{:else}{puzzle.ask}{/if}{after}
  </p>
  <div class="options">
    {#each options as option (option)}
      <button
        dir="auto"
        class={{ wrong: wrong.includes(option), right: solved && check(puzzle, option) }}
        disabled={solved || wrong.includes(option)}
        onclick={() => choose(option)}>{option}</button
      >
    {/each}
  </div>
  <p class="hint" role="status" hidden={solved || wrong.length === 0 || !puzzle.hint}>{puzzle.hint}</p>
</section>

<style>
  .relay {
    background: white;
    color: black;
    border: 3px solid white;
    outline: 3px solid black;
    outline-offset: -6px;
    padding: 18px 24px;
    animation: arrive 0.6s ease-out;
  }

  .done {
    background: #ddd;
  }

  h2 {
    font-family: "Lalezar", "Baloo Bhaijaan 2", sans-serif;
    font-weight: normal;
    margin: 0 0 8px;
    font-size: 22px;
  }

  dl {
    display: grid;
    grid-template-columns: max-content 1fr;
    gap: 2px 14px;
    margin: 0 0 12px;
  }

  dt {
    font-weight: bold;
    letter-spacing: 1px;
  }

  dd {
    margin: 0;
  }

  .question {
    font-size: 22px;
    margin: 8px 0 12px;
  }

  .options {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
  }

  .options .wrong {
    text-decoration: line-through;
    opacity: 0.4;
    cursor: default;
  }

  .options .right {
    background: black;
    color: white;
    cursor: default;
  }

  .hint {
    margin: 12px 0 0;
    font-size: 19px;
  }
</style>
