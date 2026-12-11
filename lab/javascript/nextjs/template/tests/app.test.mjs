import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

test("template contains app/page.tsx and learnagement.toml", () => {
  assert.equal(fs.existsSync("app/page.tsx"), true);
  assert.equal(fs.existsSync("learnagement.toml"), true);
});
