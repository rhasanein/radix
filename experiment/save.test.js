// node --test experiment/*.test.js

const test = require("node:test");
const assert = require("node:assert/strict");

const { LIVE_API, LOCAL_API, apiFor, save } = require("./save.js");

const submission = { id: "3f0c1f0e-6a53-4a4e-9a0b-0d7f5a1c2b3d", rows: [] };

function server(status, body) {
  const requests = [];
  const send = async (url, options) => {
    requests.push({ url, ...options });
    return new Response(JSON.stringify(body), { status });
  };
  return { send, requests };
}

test("a visitor is never pointed at their own computer", () => {
  assert.equal(apiFor("rhasanein.github.io"), LIVE_API);
  // empty while saving is paused. otherwise https, because browsers refuse to
  // post from the https page to anything else, and no slash at the end, which
  // would ask for //results
  assert.match(LIVE_API, /^$|^https:\/\/[^/]+$/);
  assert.equal(apiFor("localhost"), LOCAL_API);
});

test("a stored session resolves with the server's answer", async () => {
  const { send, requests } = server(200, { saved: 4 });
  assert.deepEqual(await save("https://api.test", submission, send), { saved: 4 });
  assert.equal(requests[0].url, "https://api.test/results");
  assert.deepEqual(JSON.parse(requests[0].body), submission);
});

for (const status of [409, 422, 500]) {
  test(`a ${status} is a failure, not a save`, async () => {
    const { send } = server(status, { detail: "invalid row" });
    await assert.rejects(save("https://api.test", submission, send), new RegExp(status));
  });
}

test("no answer at all is a failure", async () => {
  const send = async () => {
    throw new TypeError("fetch failed");
  };
  await assert.rejects(save("https://api.test", submission, send), /fetch failed/);
});
