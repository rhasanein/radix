<!-- /                                          the story
     /?experiment=<name>                        experiments/<name>.json
     /?experiment=<name>&language=<name>        the same one, on another language -->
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
  ontitle={(loaded) => (title = loaded)}
/>
