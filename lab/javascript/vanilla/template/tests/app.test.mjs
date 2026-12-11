import assert from "node:assert/strict";
import test from "node:test";
import { decodeProjectTokenPayload, renderAbsencesHtml } from "../server.mjs";

test("decodeProjectTokenPayload decodes valid JWT payload", () => {
  const payload = Buffer.from(JSON.stringify({ login: "jdupont", id: 42 })).toString("base64url");
  const decoded = decodeProjectTokenPayload(`hdr.${payload}.sig`);
  assert.equal(decoded?.id, 42);
});

test("renderAbsencesHtml renders escaped list", () => {
  const html = renderAbsencesHtml([{ code_module: "INFO301", schedule: "2026-10-01" }], "jdupont");
  assert.match(html, /jdupont/);
  assert.match(html, /INFO301/);
});
