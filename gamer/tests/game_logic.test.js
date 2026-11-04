// Tests of tools/game_logic.js (scoring, placement, shuffling), of the record behind the feedback
// control in tools/feedback.js, and of the answer keys the built games in games/ carry. Run from
// the repository root with: node --test
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const G = require("../tools/game_logic.js");
const F = require("../tools/feedback.js");

const ROOT = path.resolve(__dirname, "..");

// A small seeded generator, so shuffles are repeatable.
function seeded(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Every built game, as <project>/<name>.html under games/.
function gameFiles() {
  const dir = path.join(ROOT, "games");
  return fs.readdirSync(dir, { withFileTypes: true }).filter((d) => d.isDirectory())
    .flatMap((d) => fs.readdirSync(path.join(dir, d.name)).filter((f) => f.endsWith(".html"))
      .map((f) => d.name + "/" + f));
}

function games() {
  const dir = path.join(ROOT, "games");
  return gameFiles().map((f) => {
    const html = fs.readFileSync(path.join(dir, f), "utf8");
    const m = html.match(/<script type="application\/json" id="bank">([\s\S]*?)<\/script>/);
    assert.ok(m, `${f} has no embedded bank`);
    const meta = html.match(/<script type="application\/json" id="meta">([\s\S]*?)<\/script>/);
    assert.ok(meta, `${f} has no embedded meta`);
    return { file: f, bank: JSON.parse(m[1]), meta: JSON.parse(meta[1]) };
  });
}

// ---- shuffling --------------------------------------------------------------------------

test("shuffle returns a permutation and leaves its input alone", () => {
  const a = [1, 2, 3, 4, 5, 6, 7, 8];
  const b = G.shuffle(a, seeded(1));
  assert.deepEqual(a, [1, 2, 3, 4, 5, 6, 7, 8]);
  assert.deepEqual([...b].sort((x, y) => x - y), a);
});

test("shuffleUnsolved never returns the solved order", () => {
  const a = ["a", "b", "c"];
  for (let seed = 0; seed < 200; seed++) assert.notDeepEqual(G.shuffleUnsolved(a, seeded(seed)), a);
  // Even a generator that never moves anything gets an unsolved order.
  assert.notDeepEqual(G.shuffleUnsolved(a, () => 0.999), a);
});

// ---- ordering ---------------------------------------------------------------------------

test("orderingStart puts every step in the pool and none in a slot", () => {
  const s = G.orderingStart(["a", "b", "c"], seeded(3));
  assert.deepEqual([...s.pool].sort(), ["a", "b", "c"]);
  assert.deepEqual(s.slots, [null, null, null]);
  assert.equal(G.orderingComplete(s), false);
});

test("click-to-place fills the first empty slot, and a placed step returns to the pool", () => {
  let s = { pool: ["c", "a", "b"], slots: [null, null, null] };
  s = G.orderingPlace(s, "a", null);
  s = G.orderingPlace(s, "b", null);
  assert.deepEqual(s.slots, ["a", "b", null]);
  assert.deepEqual(s.pool, ["c"]);
  s = G.orderingReturn(s, "a");
  assert.deepEqual(s.slots, [null, "b", null]);
  assert.deepEqual(s.pool, ["c", "a"]);
  s = G.orderingPlace(s, "c", null);
  assert.deepEqual(s.slots, ["c", "b", null]);
});

test("dropping on an occupied slot swaps: occupant goes to the pool or to the old slot", () => {
  let s = { pool: ["c"], slots: ["a", "b", null] };
  const fromPool = G.orderingPlace(s, "c", 0);
  assert.deepEqual(fromPool.slots, ["c", "b", null]);
  assert.deepEqual(fromPool.pool, ["a"]);
  const between = G.orderingPlace(s, "b", 0);
  assert.deepEqual(between.slots, ["b", "a", null]);
  assert.deepEqual(between.pool, ["c"]);
  const toEmpty = G.orderingPlace(s, "a", 2);
  assert.deepEqual(toEmpty.slots, [null, "b", "a"]);
});

test("placing never loses or duplicates a step", () => {
  const ids = ["a", "b", "c", "d", "e"];
  const rand = seeded(9);
  let s = G.orderingStart(ids, rand);
  for (let i = 0; i < 500; i++) {
    const id = ids[Math.floor(rand() * ids.length)];
    const r = rand();
    if (r < 0.2) s = G.orderingReturn(s, id);
    else if (r < 0.4) s = G.orderingPlace(s, id, null);
    else s = G.orderingPlace(s, id, Math.floor(rand() * ids.length));
    const all = s.pool.concat(s.slots.filter((x) => x !== null)).sort();
    assert.deepEqual(all, ids);
  }
});

test("scoreOrdering marks each position and counts the right ones", () => {
  const sc = G.scoreOrdering(["a", "c", "b"], ["a", "b", "c"]);
  assert.deepEqual(sc.marks, [true, false, false]);
  assert.equal(sc.right, 1);
  assert.equal(sc.solved, false);
  assert.equal(G.scoreOrdering(["a", "b", "c"], ["a", "b", "c"]).solved, true);
});

// ---- drag-to-category and multiple choice ----------------------------------------------

test("scorePlacement judges a placement and names the right group", () => {
  const items = [{ id: "x", group: "a" }, { id: "y", group: "b" }];
  assert.deepEqual(G.scorePlacement(items, "x", "a"), { correct: true, correctGroup: "a" });
  assert.deepEqual(G.scorePlacement(items, "y", "a"), { correct: false, correctGroup: "b" });
  assert.throws(() => G.scorePlacement(items, "z", "a"));
});

test("checkChoice accepts only the one correct choice, and two correct choices throw", () => {
  const q = { id: "q", choices: [{ correct: false }, { correct: true }, { correct: false }] };
  assert.equal(G.correctChoice(q), 1);
  assert.deepEqual([0, 1, 2].map((i) => G.checkChoice(q, i)), [false, true, false]);
  assert.throws(() => G.correctChoice({ id: "q", choices: [{ correct: true }, { correct: true }] }));
  assert.throws(() => G.correctChoice({ id: "q", choices: [{ correct: false }] }));
});

test("summary gives the score as right of total with a percentage", () => {
  assert.deepEqual(G.summary(15, 20), { right: 15, total: 20, percent: 75, text: "15 of 20 (75%)" });
  assert.equal(G.summary(0, 0).percent, 0);
});

// ---- the feedback record ---------------------------------------------------------------

const META = { game: "pipeline_order", project: "brudno", bank: "bank/brudno/pipeline_order.yaml", built: "2026-10-08" };
const NOW = new Date("2026-10-09T14:12:00.123Z");

test("the feedback file has the agreed shape and lists only flagged questions", () => {
  let r = F.emptyRecord();
  r = F.setReason(r, "s07", "wrong answer", true);
  r = F.setComment(r, "s07", "  doublet removal comes before this ");
  r = F.setReason(r, "s11", "too hard", true);
  r = F.setReason(r, "s11", "ambiguous wording", true);
  r = F.setReason(r, "s02", "too easy", true);
  r = F.setReason(r, "s02", "too easy", false);  // unticked again: not in the file
  r = F.setOverall(r, "length", "about right");
  r = F.setOverall(r, "comment", "dragging felt good on the trackpad");
  assert.deepEqual(F.toFile(r, META, NOW), {
    game: "pipeline_order",
    project: "brudno",
    bank: "bank/brudno/pipeline_order.yaml",
    built: "2026-10-08",
    played_at: "2026-10-09T14:12:00Z",
    overall: { length: "about right", comment: "dragging felt good on the trackpad" },
    questions: [
      { id: "s07", reasons: ["wrong answer"], comment: "doublet removal comes before this" },
      // Reasons keep the fixed order, whatever order they were ticked in.
      { id: "s11", reasons: ["ambiguous wording", "too hard"], comment: "" }
    ]
  });
  assert.equal(F.flaggedCount(r), 2);
});

test("a record survives the round trip through localStorage text, and junk does not", () => {
  let r = F.setReason(F.emptyRecord(), "q1", "too easy", true);
  r = F.setOverall(r, "length", "too long");
  assert.deepEqual(F.parseRecord(JSON.stringify(r)), r);
  assert.deepEqual(F.parseRecord("{not json"), F.emptyRecord());
  assert.deepEqual(F.parseRecord(null), F.emptyRecord());
  const odd = JSON.stringify({ overall: { length: "forever" }, order: ["q1"],
    questions: { q1: { reasons: ["nonsense", "too hard"], comment: 5 } } });
  assert.deepEqual(F.parseRecord(odd).questions.q1, { reasons: ["too hard"], comment: "" });
  assert.equal(F.parseRecord(odd).overall.length, "");
});

test("the record is never changed in place, and unknown values throw", () => {
  const r = F.emptyRecord();
  F.setReason(r, "q1", "too easy", true);
  F.setOverall(r, "comment", "x");
  assert.deepEqual(r, F.emptyRecord());
  assert.throws(() => F.setReason(r, "q1", "boring", true));
  assert.throws(() => F.setOverall(r, "length", "forever"));
  assert.throws(() => F.setOverall(r, "colour", "red"));
});

test("the storage key and the file name name the project and the game", () => {
  assert.equal(F.gameName(META), "brudno/pipeline_order");
  assert.equal(F.storageKey(F.gameName(META)), "gamer-feedback:brudno/pipeline_order");
  assert.equal(F.fileName(META, NOW), "brudno_pipeline_order_feedback_20261009_141200.json");
  assert.deepEqual(F.REASONS, ["wrong answer", "ambiguous wording", "too easy", "too hard", "awkward interaction"]);
  assert.deepEqual(F.LENGTHS, ["too short", "about right", "too long"]);
});

// ---- the answer keys of the built games ------------------------------------------------

test("there are six built games, two per form, each naming itself and its bank", () => {
  const gs = games();
  assert.deepEqual(gs.map((g) => g.bank.form).sort(),
    ["categorize", "categorize", "mcq", "mcq", "ordering", "ordering"]);
  for (const { file, meta } of gs) {
    assert.equal(meta.project + "/" + meta.game + ".html", file);
    assert.equal(meta.bank, "bank/" + meta.project + "/" + meta.game + ".yaml");
    assert.match(meta.built, /^\d{4}-\d{2}-\d{2}$/);
  }
});

test("each game's answer key gives a full score and a wrong answer does not", () => {
  for (const { file, bank } of games()) {
    if (bank.form === "ordering") {
      const ids = bank.steps.map((s) => s.id);
      assert.equal(G.scoreOrdering(ids, ids).solved, true, file);
      const swapped = ids.slice();
      [swapped[0], swapped[1]] = [swapped[1], swapped[0]];
      assert.equal(G.scoreOrdering(swapped, ids).solved, false, file);
      // Playing the click path in key order solves it.
      let s = G.orderingStart(ids, seeded(5));
      for (const id of ids) s = G.orderingPlace(s, id, null);
      assert.equal(G.scoreOrdering(s.slots, ids).solved, true, file);
    } else if (bank.form === "categorize") {
      const groups = new Set(bank.groups.map((g) => g.id));
      for (const it of bank.items) {
        assert.ok(groups.has(it.group), `${file}: ${it.id}`);
        for (const g of groups) {
          assert.equal(G.scorePlacement(bank.items, it.id, g).correct, g === it.group, `${file}: ${it.id}`);
        }
      }
    } else if (bank.form === "mcq") {
      for (const q of bank.questions) {
        const k = G.correctChoice(q);
        q.choices.forEach((_, i) => assert.equal(G.checkChoice(q, i), i === k, `${file}: ${q.id}`));
      }
    } else {
      assert.fail(`${file}: unknown form ${bank.form}`);
    }
  }
});

test("every inline script in each built game compiles", () => {
  const vm = require("node:vm");
  const dir = path.join(ROOT, "games");
  for (const f of gameFiles()) {
    const html = fs.readFileSync(path.join(dir, f), "utf8");
    const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
    assert.ok(scripts.length >= 3, f);
    scripts.forEach((src, i) => assert.doesNotThrow(() => new vm.Script(src), `${f} script ${i + 1}`));
  }
});
