<!-- A word, with a mark under each letter if its language has them.
     <bdi> lets a word written right to left sit in a line that isn't. -->
<script lang="ts">
  import type { MarksOf } from "./marks.ts";

  let { text, marks }: { text: string; marks?: MarksOf } = $props();

  const words = $derived(
    text.split(" ").map((word) => ({ letters: [...word], under: marks ? marks(word) : [] })),
  );
</script>

<bdi
  >{#if marks}{#each words as { letters, under }, i}{i > 0 ? " " : ""}<span class="marked" title={under.join("")}
        >{#each letters as letter, j}<span class="letter">{letter}<i>{under[j] || "\u00a0"}</i></span>{/each}</span
      >{/each}{:else}{text}{/if}</bdi
>

<style>
  /* moving (/) or still (o), under its letter */
  .marked {
    display: inline-flex;
    gap: 1px;
  }

  .letter {
    display: inline-flex;
    flex-direction: column;
    align-items: center;
    line-height: 1.1;
  }

  i {
    font-style: normal;
    font-size: 0.75em;
    color: #555;
  }
</style>
