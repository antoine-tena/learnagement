import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

test("template contains App.tsx and learnagement.toml", () => {
  assert.equal(fs.existsSync("src/App.tsx"), true);
  assert.equal(fs.existsSync("learnagement.toml"), true);
});
