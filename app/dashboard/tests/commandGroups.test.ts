import { test } from "node:test";
import assert from "node:assert/strict";
import { groups } from "../src/components/landing/commandGroups.ts";

test("keeps each flag with its value so a line never breaks between them", () => {
  assert.deepEqual(
    groups("docker run -d --name leeview -p 127.0.0.1:8000:8000 -v leeview-data:/data --restart unless-stopped ghcr.io/devams23/leeview"),
    ["docker", "run", "-d", "--name leeview", "-p 127.0.0.1:8000:8000", "-v leeview-data:/data", "--restart unless-stopped", "ghcr.io/devams23/leeview"]
  );
});

test("a flag before another flag stands alone", () => {
  assert.deepEqual(groups("rm -f -r dir"), ["rm", "-f", "-r dir"]);
});

test("plain words stay separate", () => {
  assert.deepEqual(groups("docker ps"), ["docker", "ps"]);
  assert.deepEqual(groups("chrome://extensions"), ["chrome://extensions"]);
});

test("joined back with spaces the groups give the line again", () => {
  const line = "docker rm -f leeview";
  assert.equal(groups(line).join(" "), line);
});
