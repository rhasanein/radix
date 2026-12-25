<!-- After the last stop of an experiment that keeps answers. They stay on this
     computer until the player downloads them. -->
<script lang="ts">
  import { csv } from "./experiment.ts";
  import type { Progress } from "./progress.svelte.ts";

  let { progress }: { progress: Progress } = $props();

  function download() {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([csv(progress.answers)], { type: "text/csv" }));
    link.download = `${progress.key.replaceAll(":", "-")}.csv`;
    link.click();
    URL.revokeObjectURL(link.href);
  }
</script>

<section class="answers">
  <p>that was the last one, thank you. your answers were not sent anywhere.</p>
  <button onclick={download}>download your answers</button>
</section>

<style>
  .answers {
    background: white;
    color: black;
    border: 3px solid white;
    outline: 3px solid black;
    outline-offset: -6px;
    padding: 18px 24px;
    animation: arrive 0.6s ease-out;
  }

  p {
    font-size: 22px;
    margin: 8px 0 12px;
  }
</style>
