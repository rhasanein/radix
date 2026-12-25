<!-- After the last stop of an experiment that keeps answers. They stay on this
     computer until the player downloads them or, when the page names a server to
     save to, chooses to send them. -->
<script lang="ts">
  import { csv } from "./experiment.ts";
  import type { Progress } from "./progress.svelte.ts";
  import { send } from "./send.ts";

  let { progress, saveTo }: { progress: Progress; saveTo?: string } = $props();
  let sending = $state(false);
  let problem = $state("");

  async function sendThem(server: string) {
    sending = true;
    problem = "";
    // made up once and kept, so sending again after a lost reply stores one game
    progress.id ||= crypto.randomUUID();
    progress.save();
    try {
      await send(server, progress.id, progress.answers);
      progress.sent = true;
      progress.save();
    } catch (error) {
      problem = `they weren't saved: ${(error as Error).message}. you can try again.`;
    }
    sending = false;
  }

  function download() {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([csv(progress.answers)], { type: "text/csv" }));
    link.download = `${progress.key.replaceAll(":", "-")}.csv`;
    link.click();
    URL.revokeObjectURL(link.href);
  }
</script>

<section class="answers">
  {#if !saveTo}
    <p>that was the last one, thank you. your answers were not sent anywhere.</p>
  {:else if progress.sent}
    <p>your answers are saved, thank you.</p>
  {:else}
    <p>that was the last one, thank you. your answers are still only on this computer.</p>
    <button disabled={sending} onclick={() => sendThem(saveTo)}>send your answers</button>
  {/if}
  <button onclick={download}>download your answers</button>
  <p class="problem" role="alert">{problem}</p>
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

  .problem {
    font-size: 19px;
    margin: 12px 0 0;
  }

  .problem:empty {
    display: none;
  }
</style>
