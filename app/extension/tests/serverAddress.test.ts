import assert from "node:assert/strict";
import { test } from "node:test";
import { normalizeServerAddress, toWsUrl, DEFAULT_SERVER_URL } from "../src/serverAddress.ts";

test("a bare host:port becomes an http URL", () => {
  assert.equal(normalizeServerAddress("localhost:8000"), "http://localhost:8000");
});

test("a full URL loses its trailing slash", () => {
  assert.equal(normalizeServerAddress("http://127.0.0.1:9000/"), "http://127.0.0.1:9000");
});

test("an https URL without a port is kept as it is", () => {
  assert.equal(normalizeServerAddress("https://x.y"), "https://x.y");
});

test("surrounding spaces are ignored", () => {
  assert.equal(normalizeServerAddress("  localhost:8000  "), "http://localhost:8000");
});

test("an empty address is invalid", () => {
  assert.equal(normalizeServerAddress(""), null);
  assert.equal(normalizeServerAddress("   "), null);
});

test("a scheme other than http or https is invalid", () => {
  assert.equal(normalizeServerAddress("ftp://x"), null);
});

test("text that is not an address is invalid", () => {
  assert.equal(normalizeServerAddress("not an address"), null);
});

test("the websocket URL follows the http scheme", () => {
  assert.equal(toWsUrl("https://x.y"), "wss://x.y");
  assert.equal(toWsUrl("http://localhost:8000"), "ws://localhost:8000");
});

test("the default server is the local Docker port", () => {
  assert.equal(DEFAULT_SERVER_URL, "http://localhost:8000");
});
