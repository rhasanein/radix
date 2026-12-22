// Sends a finished session to the results server (api/main.py).

// Where the published page sends answers. Empty means nowhere: saving is paused
// until Stanford's IRB says whether the study needs its approval, and the page
// offers a download instead. The server is still up, and when saving comes back
// its address goes here:
// https://radix-production-18f2d2aa.up.railway.app
const LIVE_API = "";
const LOCAL_API = "http://localhost:8000";

function apiFor(hostname) {
  return ["localhost", "127.0.0.1"].includes(hostname) ? LOCAL_API : LIVE_API;
}

// Resolves once the server says the session is stored, and throws otherwise.
// fetch only fails by itself when no answer comes back; a server that answers
// "no" (422, 500) still counts as an answer, so the status is checked here.
async function save(api, submission, send = fetch) {
  const response = await send(`${api}/results`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(submission),
    signal: AbortSignal.timeout(10_000),
  });
  if (!response.ok) throw new Error(`the server answered ${response.status}`);
  return response.json();
}

if (typeof module !== "undefined") {
  module.exports = { LIVE_API, LOCAL_API, apiFor, save };
}
