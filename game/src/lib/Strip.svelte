<!-- A row of the comic. -->
<script lang="ts">
  import type { Panel } from "./experiment.ts";
  import { scene } from "./scenes.ts";

  let { panels }: { panels: Panel[] } = $props();
</script>

<section class="strip">
  {#each panels as panel}
    <figure class="panel">
      <!-- the drawing is ours, from scenes.ts; the words from a file are never html -->
      {@html scene(panel.scene)}
      {#if panel.caption}<p class="caption">{panel.caption}</p>{/if}
      {#if panel.speech}<p class="speech">{panel.speech}</p>{/if}
    </figure>
  {/each}
</section>

<style>
  .strip {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin: 28px 0 10px;
    animation: arrive 0.6s ease-out;
  }

  .panel {
    position: relative;
    margin: 0;
    background: white;
    border: 3px solid white;
    outline: 3px solid black;
    outline-offset: -6px;
    color: black;
    aspect-ratio: 4 / 3;
    overflow: hidden;
  }

  .panel :global(svg) {
    display: block;
    width: 100%;
    height: 100%;
  }

  .caption {
    position: absolute;
    top: 8px;
    left: 8px;
    right: 30%;
    background: white;
    border: 2px solid black;
    padding: 4px 8px;
    line-height: 1.15;
    font-size: 15px;
  }

  .speech {
    position: absolute;
    bottom: 14px;
    right: 10px;
    max-width: 60%;
    background: white;
    border: 2px solid black;
    border-radius: 50%;
    padding: 10px 16px;
    font-family: "Lalezar", "Baloo Bhaijaan 2", sans-serif;
    font-size: 19px;
    text-align: center;
    letter-spacing: 1px;
  }

  @media (max-width: 640px) {
    .strip {
      grid-template-columns: 1fr;
    }
  }
</style>
