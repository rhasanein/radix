<!-- The whole game, to put in any Svelte page:

       <Game />                                                  the story
       <Game experiment="new-forms" />                           experiments/new-forms.json
       <Game experiment="new-forms" language="fusional-1" />     the same one, on another language

     It needs no server, and leaves the rest of the page alone. With `saveTo` it
     offers to send the answers of an experiment that keeps them; use that only
     for a study whose ethics board has approved it. -->
<script lang="ts">
  import Answers from "./Answers.svelte";
  import { chain, load, type ReadFile } from "./experiment.ts";
  import { readBuiltIn } from "./files.ts";
  import { Progress } from "./progress.svelte.ts";
  import Stop from "./Stop.svelte";
  import Strip from "./Strip.svelte";

  type Props = {
    /** A file in experiments/, without .json. */
    experiment?: string;
    /** A file in languages/, to play it on another language than its own. */
    language?: string;
    /** Where the files come from; the ones in this folder unless you say. */
    read?: ReadFile;
    /** The address of a results server (api/), like http://localhost:8000. */
    saveTo?: string;
    /** Told the experiment's title once it is loaded, for the browser's tab. */
    ontitle?: (title: string) => void;
  };
  let { experiment = "gammo", language, read = readBuiltIn, saveTo, ontitle }: Props = $props();

  const loading = $derived(
    load(read, experiment, language).then((game) => ({ ...game, first: chain(game.stops) })),
  );
  const progress = $derived(
    new Progress(["radix-game", experiment, language].filter(Boolean).join(":")),
  );
  $effect(() => {
    loading.then((game) => ontitle?.(game.title)).catch(() => {}); // shown on the page below
  });

  // a new number draws the stops from the beginning
  let round = $state(0);

  function restart() {
    progress.restart();
    round += 1;
    root.scrollIntoView({ behavior: "smooth" });
  }
  let root: HTMLElement;
</script>

<!-- its text is in English and reads left to right, on an Arabic page too -->
<div class="radix" lang="en" dir="ltr" bind:this={root}>
  <svg width="0" height="0" aria-hidden="true">
    <defs>
      <!-- makes clean SVG lines wobble like pen ink -->
      <filter id="ink">
        <feTurbulence type="fractalNoise" baseFrequency="0.03" numOctaves="2" seed="4" />
        <feDisplacementMap in="SourceGraphic" scale="2.5" />
      </filter>
    </defs>
  </svg>

  {#await loading then game}
    <header>
      <h1>
        {game.title}
        {#if game.title_in_arabic}<span lang="ar">{game.title_in_arabic}</span>{/if}
      </h1>
      <p>{game.intro}</p>
    </header>

    <main>
      {#key round}
        {#if game.first}
          <Stop stop={game.first} keep={game.answers ? experiment : undefined} questions={game.questions} {progress}>
            {#snippet ending()}
              {#if game.ending.length > 0}<Strip panels={game.ending} />{/if}
              {#if game.answers}<Answers {progress} {saveTo} />{/if}
            {/snippet}
          </Stop>
        {/if}
      {/key}
    </main>

    <footer>
      <button onclick={restart}>start over</button>
      <p>{game.footer}</p>
    </footer>
  {:catch error}
    <header>
      <h1>radix</h1>
      <p>this one can't be played yet:</p>
    </header>
    <main>
      <ul class="problems">
        {#each error.message.split("\n") as problem}<li>{problem}</li>{/each}
      </ul>
    </main>
  {/await}
</div>

<style>
  /* ink on a black page: white panels with heavy borders, read top to bottom */
  .radix {
    background: black;
    color: white;
    font-family: "Baloo Bhaijaan 2", sans-serif;
    font-size: 18px;
    line-height: normal;
    padding: 32px 16px 64px;
  }

  header,
  main,
  footer {
    max-width: 920px;
    margin: 0 auto;
  }

  /* white ruqaa letters with a dark rim, a grey extrusion and a long drop shadow */
  h1 {
    font-family: "Aref Ruqaa", "Lalezar", serif;
    font-size: 72px;
    font-weight: 700;
    letter-spacing: 2px;
    margin: 0;
    -webkit-text-stroke: 1.5px #222;
    paint-order: stroke fill;
    text-shadow:
      -1px 1px 0 #d0d0d0,
      -2px 2px 0 #b8b8b8,
      -3px 3px 0 #a0a0a0,
      -4px 4px 0 #888,
      -5px 5px 0 #707070,
      -6px 6px 0 #505050,
      -10px 12px 6px rgba(0, 0, 0, 0.9),
      -14px 18px 18px rgba(255, 255, 255, 0.12);
  }

  h1 span {
    font-size: 1.25em;
    margin-left: 0.15em;
  }

  header p,
  footer p {
    color: #aaa;
    max-width: 600px;
  }

  .radix :global(button) {
    font: inherit;
    background: white;
    color: black;
    border: 2px solid black;
    padding: 6px 14px;
    cursor: pointer;
  }

  .radix :global(button:hover:not(:disabled)) {
    background: black;
    color: white;
  }

  .problems {
    font-size: 20px;
    line-height: 1.6;
  }

  footer {
    margin-top: 48px;
  }

  .radix footer button {
    background: black;
    color: #aaa;
    border-color: #555;
  }

  @keyframes -global-arrive {
    from {
      opacity: 0;
      transform: translateY(12px);
    }
    to {
      opacity: 1;
      transform: none;
    }
  }

  @media (max-width: 640px) {
    h1 {
      font-size: 44px;
    }
  }
</style>
