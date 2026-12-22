const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const elements = new Map();
const window = {};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, "..", "departures-gtfs2.js"), "utf8"), {
  HTMLElement: class {}, customElements: { get: n => elements.get(n), define: (n,v) => elements.set(n,v) }, window
});
const card = Object.create(elements.get("departures-gtfs2").prototype);
const planned = Date.parse("2026-12-22T13:00:00Z");
const config = { connections_attribute: "next_departures_lines", train: "route", limit: 30 };

function render(delay, source = "direct") {
  const realtime = source === "none" ? "-" : new Date(planned + delay * 1000).toISOString();
  const item = { departure_datetime: new Date(planned).toISOString(), departure_realtime_datetime: realtime,
    delay_realtime: source === "none" ? "-" : delay, realtime_source: source, route: "X", headsign: "Test" };
  const result = card.getDepartures({ test: { attributes: { next_departures_lines: [item] } } }, ["test"], config)[0];
  return { result, html: card.renderRow(result, config, planned - 300000) };
}
for (const seconds of [-30, -1, 0, 1, 30]) {
  const { result, html } = render(seconds);
  assert.equal(result.delaySeconds, seconds);
  assert.equal(result.time, planned + seconds * 1000);
  assert.match(html, /title="Pünktlich"/);
  assert.doesNotMatch(html, /has-delay/);
}
assert.match(render(-31).html, /title="Verfrüht"/);
assert.match(render(31).html, /title="Verspätet"/);
assert.match(render(30, "estimated").html, /Geschätzt: Pünktlich/);
assert.match(render(30, "estimated").html, /≈ /);
assert.match(render(0, "none").html, /Keine Echtzeitdaten/);
assert.doesNotMatch(render(0, "none").html, /Pünktlich/);
console.log("OK: punctuality tolerance, raw seconds, unknown data, estimated prediction");
