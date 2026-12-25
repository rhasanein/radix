import type { Answer } from "./progress.svelte.ts";

/**
 * Sends a finished game to the results server (api/games.py). Resolves once the
 * server says it is stored, and throws otherwise. The id makes it safe to send
 * the same game again when no answer came back.
 */
export async function send(
  server: string,
  id: string,
  answers: Answer[],
  request: typeof fetch = fetch,
): Promise<void> {
  const response = await request(`${server}/games`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id, answers }),
    signal: AbortSignal.timeout(10_000),
  });
  // fetch only fails by itself when nothing answers; "no" is an answer too
  if (!response.ok) throw new Error(`the server answered ${response.status}`);
}
