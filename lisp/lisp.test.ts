import assert from "node:assert/strict";
import { test } from "node:test";
import { read } from "./read.ts";

test("the tree keeps who does what by role", () => {
  assert.deepEqual(read("(hit :agent salma)"), [
    {
      type: "call",
      callee: { type: "name", name: "hit", at: { line: 1, column: 2 } },
      by: "role",
      roles: [
        { role: "agent", value: { type: "name", name: "salma", at: { line: 1, column: 13 } } },
      ],
      at: { line: 1, column: 1 },
    },
  ]);
});
