<!-- /                                          the story
     /?experiment=<name>                        experiments/<name>.json
     /?experiment=<name>&language=<name>        the same one, on another language

     VITE_SAVE_TO is the results server, given when the page is built or run. The
     published page is built without it, so it sends nothing. -->
<script lang="ts">
  import { page } from "$app/state";
  import Game from "../lib/Game.svelte";

  const asked = (what: string) => page.url.searchParams.get(what) ?? undefined;
  let title = $state("");
</script>

<svelte:head>
  <title>{title ? `radix · ${title}` : "radix"}</title>
</svelte:head>

<Game
  experiment={asked("experiment")}
  language={asked("language")}
  saveTo={import.meta.env.VITE_SAVE_TO || undefined}
  ontitle={(loaded) => (title = loaded)}
/>
