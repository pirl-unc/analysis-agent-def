// feedback.js -- the flag control on every question and the end-of-game feedback panel.
//
// The pure part (the record, the reasons, the file it becomes) has no DOM and is tested under
// Node by tests/game_logic.test.js. The page part keeps the record in localStorage under a key
// naming the game, so closing the page mid-play loses nothing, and lets the user take it out
// two ways: a JSON file to save and the same JSON to copy (GAM-F06 to GAM-F08). Nothing is
// ever sent anywhere by the page.
(function (root) {
  "use strict";

  var REASONS = ["wrong answer", "ambiguous wording", "too easy", "too hard", "awkward interaction"];
  var LENGTHS = ["too short", "about right", "too long"];

  // A game's name is unique only within its project, so the key and the file name carry both.
  function gameName(meta) {
    return meta.project ? meta.project + "/" + meta.game : meta.game;
  }

  function storageKey(name) {
    return "gamer-feedback:" + name;
  }

  function emptyRecord() {
    return { overall: { length: "", comment: "" }, questions: {}, order: [] };
  }

  // Accept whatever localStorage held; anything malformed becomes an empty record.
  function parseRecord(text) {
    var rec = emptyRecord();
    if (!text) return rec;
    var raw;
    try { raw = JSON.parse(text); } catch (e) { return rec; }
    if (!raw || typeof raw !== "object") return rec;
    if (raw.overall && typeof raw.overall === "object") {
      if (LENGTHS.indexOf(raw.overall.length) !== -1) rec.overall.length = raw.overall.length;
      if (typeof raw.overall.comment === "string") rec.overall.comment = raw.overall.comment;
    }
    var order = Array.isArray(raw.order) ? raw.order : [];
    order.forEach(function (id) {
      var q = raw.questions && raw.questions[id];
      if (typeof id !== "string" || !q || rec.questions[id]) return;
      var reasons = Array.isArray(q.reasons) ? q.reasons.filter(function (r) { return REASONS.indexOf(r) !== -1; }) : [];
      rec.questions[id] = { reasons: REASONS.filter(function (r) { return reasons.indexOf(r) !== -1; }),
                            comment: typeof q.comment === "string" ? q.comment : "" };
      rec.order.push(id);
    });
    return rec;
  }

  function copyRecord(rec) {
    return parseRecord(JSON.stringify(rec));
  }

  function question(rec, id) {
    return rec.questions[id] || { reasons: [], comment: "" };
  }

  function withQuestion(rec, id, q) {
    var out = copyRecord(rec);
    if (!out.questions[id]) out.order.push(id);
    out.questions[id] = q;
    return out;
  }

  // Reasons are kept in the fixed order of REASONS, whatever order they were ticked in.
  function setReason(rec, id, reason, on) {
    if (REASONS.indexOf(reason) === -1) throw new Error("unknown reason " + reason);
    var q = question(rec, id);
    var has = q.reasons.indexOf(reason) !== -1;
    var reasons = REASONS.filter(function (r) { return r === reason ? on : q.reasons.indexOf(r) !== -1; });
    if (has === !!on) return rec;
    return withQuestion(rec, id, { reasons: reasons, comment: q.comment });
  }

  function setComment(rec, id, text) {
    var q = question(rec, id);
    return withQuestion(rec, id, { reasons: q.reasons.slice(), comment: String(text) });
  }

  function setOverall(rec, field, value) {
    if (field === "length" && value !== "" && LENGTHS.indexOf(value) === -1) throw new Error("unknown length " + value);
    if (field !== "length" && field !== "comment") throw new Error("unknown field " + field);
    var out = copyRecord(rec);
    out.overall[field] = String(value);
    return out;
  }

  function flaggedCount(rec) {
    return rec.order.filter(function (id) {
      var q = rec.questions[id];
      return q.reasons.length > 0 || q.comment.trim() !== "";
    }).length;
  }

  // The feedback file: one play, in the shape tools/feedback.py reads. A question appears only
  // when it carries a reason or a comment.
  function toFile(rec, meta, now) {
    var questions = [];
    rec.order.forEach(function (id) {
      var q = rec.questions[id];
      var comment = q.comment.trim();
      if (q.reasons.length === 0 && comment === "") return;
      questions.push({ id: id, reasons: q.reasons.slice(), comment: comment });
    });
    return {
      game: meta.game,
      project: meta.project,
      bank: meta.bank,
      built: meta.built,
      played_at: (now || new Date()).toISOString().replace(/\.\d{3}Z$/, "Z"),
      overall: { length: rec.overall.length, comment: rec.overall.comment.trim() },
      questions: questions
    };
  }

  function fileName(meta, now) {
    var stamp = (now || new Date()).toISOString().slice(0, 19).replace(/[-:]/g, "").replace("T", "_");
    return gameName(meta).replace("/", "_") + "_feedback_" + stamp + ".json";
  }

  // ---- the page -----------------------------------------------------------------------------

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }

  // init(meta) reads the stored record and returns the page API: control(id) for one question,
  // panel(container) for the end-of-game controls and the two ways out.
  function init(meta) {
    var key = storageKey(gameName(meta));
    var stored = true;
    var rec;
    try { rec = parseRecord(root.localStorage.getItem(key)); } catch (e) { stored = false; rec = emptyRecord(); }
    var listeners = [];

    function save() {
      if (stored) {
        try { root.localStorage.setItem(key, JSON.stringify(rec)); } catch (e) { stored = false; }
      }
      listeners.forEach(function (f) { f(); });
    }

    // One question's flag control: closed until opened, and marked when it holds a flag.
    function control(id) {
      var box = el("details", "flag");
      var sum = el("summary", "flag-summary");
      box.appendChild(sum);
      function label() {
        var q = question(rec, id);
        var n = q.reasons.length + (q.comment.trim() ? 1 : 0);
        sum.textContent = n ? "Flagged: " + (q.reasons.join(", ") || "comment") : "Flag this question";
        box.classList.toggle("flagged", n > 0);
      }
      var q0 = question(rec, id);
      var reasons = el("div", "flag-reasons");
      REASONS.forEach(function (r) {
        var lab = el("label", "flag-reason");
        var cb = document.createElement("input");
        cb.type = "checkbox";
        cb.checked = q0.reasons.indexOf(r) !== -1;
        cb.addEventListener("change", function () { rec = setReason(rec, id, r, cb.checked); save(); label(); });
        lab.appendChild(cb);
        lab.appendChild(document.createTextNode(" " + r));
        reasons.appendChild(lab);
      });
      box.appendChild(reasons);
      var c = document.createElement("input");
      c.type = "text";
      c.className = "flag-comment";
      c.placeholder = "Optional comment";
      c.value = q0.comment;
      c.addEventListener("input", function () { rec = setComment(rec, id, c.value); save(); label(); });
      box.appendChild(c);
      // Pressing inside the control must never start a drag or place a card around it.
      ["pointerdown", "click"].forEach(function (t) { box.addEventListener(t, function (e) { e.stopPropagation(); }); });
      label();
      return box;
    }

    function panel(container) {
      container.innerHTML = "";
      container.appendChild(el("h2", null, "How did this game play?"));
      var lengths = el("div", "flag-reasons");
      LENGTHS.forEach(function (v) {
        var lab = el("label", "flag-reason");
        var rb = document.createElement("input");
        rb.type = "radio";
        rb.name = "fb-length";
        rb.checked = rec.overall.length === v;
        rb.addEventListener("change", function () { if (rb.checked) { rec = setOverall(rec, "length", v); save(); } });
        lab.appendChild(rb);
        lab.appendChild(document.createTextNode(" " + v));
        lengths.appendChild(lab);
      });
      container.appendChild(lengths);
      var c = document.createElement("input");
      c.type = "text";
      c.className = "flag-comment";
      c.placeholder = "Optional comment on the game as a whole";
      c.value = rec.overall.comment;
      c.addEventListener("input", function () { rec = setOverall(rec, "comment", c.value); save(); });
      container.appendChild(c);

      var count = el("p", "hint");
      function showCount() {
        var n = flaggedCount(rec);
        count.textContent = (n === 1 ? "1 question flagged" : n + " questions flagged") +
          (stored ? ", kept in this browser until you save or copy it." :
            ". This browser will not keep it, so save or copy it before closing the page.");
      }
      listeners.push(showCount);
      showCount();
      container.appendChild(count);

      var row = el("div", "row");
      var saveBtn = el("button", "btn", "Save feedback file");
      saveBtn.type = "button";
      var copyBtn = el("button", "btn", "Copy feedback");
      copyBtn.type = "button";
      var clearBtn = el("button", "btn secondary", "Start a new feedback file");
      clearBtn.type = "button";
      row.appendChild(saveBtn);
      row.appendChild(copyBtn);
      row.appendChild(clearBtn);
      container.appendChild(row);
      var status = el("p", "hint");
      container.appendChild(status);
      var area = document.createElement("textarea");
      area.className = "fb-text";
      area.readOnly = true;
      area.hidden = true;
      container.appendChild(area);
      container.appendChild(el("p", "hint",
        "Put the saved file in feedback/incoming/ in the gamer_agent repository, or paste the " +
        "copied text to the Meta-Agent, which files it there."));

      saveBtn.addEventListener("click", function () {
        var now = new Date();
        var blob = new Blob([JSON.stringify(toFile(rec, meta, now), null, 2) + "\n"], { type: "application/json" });
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = fileName(meta, now);
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
        status.textContent = "Saved as " + a.download + " in your browser's download folder.";
      });

      copyBtn.addEventListener("click", function () {
        var text = JSON.stringify(toFile(rec, meta), null, 2);
        function fallback() {
          area.value = text;
          area.hidden = false;
          area.focus();
          area.select();
          status.textContent = "The browser did not allow copying, so the text is below: select it and copy it.";
        }
        try {
          if (!navigator.clipboard || !navigator.clipboard.writeText) { fallback(); return; }
          navigator.clipboard.writeText(text).then(function () {
            area.hidden = true;
            status.textContent = "Copied.";
          }, fallback);
        } catch (e) { fallback(); }
      });

      clearBtn.addEventListener("click", function () {
        if (!root.confirm("Clear every flag and comment for this game? Save or copy them first if you want them.")) return;
        rec = emptyRecord();
        save();
        root.location.reload();
      });
    }

    return { control: control, panel: panel };
  }

  var api = {
    REASONS: REASONS,
    LENGTHS: LENGTHS,
    gameName: gameName,
    storageKey: storageKey,
    emptyRecord: emptyRecord,
    parseRecord: parseRecord,
    setReason: setReason,
    setComment: setComment,
    setOverall: setOverall,
    flaggedCount: flaggedCount,
    toFile: toFile,
    fileName: fileName,
    init: init
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Feedback = api;
})(this);
