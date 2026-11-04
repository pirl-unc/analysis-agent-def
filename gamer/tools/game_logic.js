// game_logic.js -- the rules of the three drill forms, with no DOM in them.
//
// The build script inlines this file into every game, where it sets window.GameLogic; under
// Node it is a CommonJS module, so tests/game_logic.test.js checks the same code the user plays.
(function (root) {
  "use strict";

  // Fisher-Yates on a copy. `rand` returns a number in [0, 1); tests pass a seeded one.
  function shuffle(items, rand) {
    rand = rand || Math.random;
    var a = items.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(rand() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  // A shuffle that never hands an ordering drill back already solved.
  function shuffleUnsolved(items, rand) {
    if (items.length < 2) return items.slice();
    for (var tries = 0; tries < 50; tries++) {
      var a = shuffle(items, rand);
      for (var i = 0; i < a.length; i++) if (a[i] !== items[i]) return a;
    }
    var r = items.slice(1); r.push(items[0]);
    return r;
  }

  // ---- ordering ---------------------------------------------------------------------------
  // State: { pool: [id, ...], slots: [id or null, ...] }. Every function returns a new state.

  function orderingStart(ids, rand) {
    var slots = [];
    for (var i = 0; i < ids.length; i++) slots.push(null);
    return { pool: shuffleUnsolved(ids, rand), slots: slots };
  }

  // Put `id` into slot `target`, or into the first empty slot when `target` is null. An
  // occupant of the target goes where `id` came from: back to the pool, or into its old slot.
  function orderingPlace(state, id, target) {
    var pool = state.pool.slice();
    var slots = state.slots.slice();
    var from = slots.indexOf(id);
    if (target === null || target === undefined) {
      if (from !== -1) return state;
      target = slots.indexOf(null);
      if (target === -1) return state;
    }
    if (target < 0 || target >= slots.length) return state;
    if (from === target) return state;
    var occupant = slots[target];
    if (from === -1) {
      var p = pool.indexOf(id);
      if (p === -1) return state;
      pool.splice(p, 1);
      if (occupant !== null) pool.splice(p, 0, occupant);
    } else {
      slots[from] = occupant;
    }
    slots[target] = id;
    return { pool: pool, slots: slots };
  }

  function orderingReturn(state, id) {
    var from = state.slots.indexOf(id);
    if (from === -1) return state;
    var slots = state.slots.slice();
    slots[from] = null;
    return { pool: state.pool.concat([id]), slots: slots };
  }

  function orderingComplete(state) {
    return state.slots.indexOf(null) === -1;
  }

  // One mark per position, so the user sees which steps sit where they belong.
  function scoreOrdering(slots, correct) {
    var marks = [];
    var right = 0;
    for (var i = 0; i < correct.length; i++) {
      var ok = slots[i] === correct[i];
      marks.push(ok);
      if (ok) right++;
    }
    return { marks: marks, right: right, total: correct.length, solved: right === correct.length };
  }

  // ---- drag-to-category -------------------------------------------------------------------

  function scorePlacement(items, itemId, groupId) {
    for (var i = 0; i < items.length; i++) {
      if (items[i].id === itemId) {
        return { correct: items[i].group === groupId, correctGroup: items[i].group };
      }
    }
    throw new Error("unknown item " + itemId);
  }

  // ---- multiple choice --------------------------------------------------------------------

  function correctChoice(question) {
    var found = -1;
    for (var i = 0; i < question.choices.length; i++) {
      if (question.choices[i].correct === true) {
        if (found !== -1) throw new Error("question " + question.id + " has two correct choices");
        found = i;
      }
    }
    if (found === -1) throw new Error("question " + question.id + " has no correct choice");
    return found;
  }

  function checkChoice(question, index) {
    return index === correctChoice(question);
  }

  // ---- score ------------------------------------------------------------------------------

  function summary(right, total) {
    var percent = total === 0 ? 0 : Math.round((100 * right) / total);
    return { right: right, total: total, percent: percent, text: right + " of " + total + " (" + percent + "%)" };
  }

  var api = {
    shuffle: shuffle,
    shuffleUnsolved: shuffleUnsolved,
    orderingStart: orderingStart,
    orderingPlace: orderingPlace,
    orderingReturn: orderingReturn,
    orderingComplete: orderingComplete,
    scoreOrdering: scoreOrdering,
    scorePlacement: scorePlacement,
    correctChoice: correctChoice,
    checkChoice: checkChoice,
    summary: summary
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.GameLogic = api;
})(this);
