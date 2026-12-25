import assert from "node:assert/strict";
import { test } from "node:test";
import type { Answer } from "../src/lib/progress.svelte.ts";
import { send } from "../src/lib/send.ts";

const answers = [{ stop: "one", chose: "gok-ti", right: true }] as Answer[];

test("a game is posted whole, under its id", async () => {
  const seen: unknown[] = [];
  await send("http://here", "id-1", answers, async (url, init) => {
    seen.push(url, init?.method, JSON.parse(String(init?.body)));
    return new Response("{}");
  });
  assert.deepEqual(seen, ["http://here/games", "POST", { id: "id-1", answers }]);
});

test("a server that refuses is not taken for one that saved", async () => {
  const refuse = async () => new Response("{}", { status: 403 });
  await assert.rejects(send("http://here", "id-1", answers, refuse), /answered 403/);
});
