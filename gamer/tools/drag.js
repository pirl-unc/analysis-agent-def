// drag.js -- dragging by pointer events, so a mouse, a pen and a touchscreen behave alike.
//
// makeDraggable(el, onDrop) lets the user pick `el` up and drop it on any element carrying a
// data-drop attribute; onDrop(dropElement) is called with that element. A press that does not
// move past THRESHOLD pixels is left alone, so the element's own click handler (the
// click-to-place path) still runs. A drag that ends outside every drop target changes nothing.
(function (root) {
  "use strict";
  var THRESHOLD = 6;

  function dropTargetAt(x, y) {
    var el = document.elementFromPoint(x, y);
    while (el && !(el.hasAttribute && el.hasAttribute("data-drop"))) el = el.parentElement;
    return el;
  }

  function makeDraggable(el, onDrop) {
    var start = null;
    var ghost = null;
    var hover = null;
    var dragged = false;

    function setHover(t) {
      if (hover === t) return;
      if (hover) hover.classList.remove("drop-hover");
      hover = t;
      if (hover) hover.classList.add("drop-hover");
    }

    function finish() {
      if (ghost && ghost.parentNode) ghost.parentNode.removeChild(ghost);
      ghost = null;
      setHover(null);
      el.classList.remove("dragging");
      start = null;
    }

    el.addEventListener("pointerdown", function (e) {
      if (e.button !== undefined && e.button !== 0) return;
      if (el.disabled) return;
      start = { x: e.clientX, y: e.clientY, id: e.pointerId };
      dragged = false;
    });

    el.addEventListener("pointermove", function (e) {
      if (!start || e.pointerId !== start.id) return;
      var dx = e.clientX - start.x, dy = e.clientY - start.y;
      if (!ghost) {
        if (Math.abs(dx) + Math.abs(dy) < THRESHOLD) return;
        try { el.setPointerCapture(e.pointerId); } catch (err) { /* capture is optional */ }
        var r = el.getBoundingClientRect();
        ghost = el.cloneNode(true);
        ghost.classList.add("ghost");
        ghost.removeAttribute("id");
        ghost.style.width = r.width + "px";
        ghost.style.left = r.left + "px";
        ghost.style.top = r.top + "px";
        ghost.dataset.offX = String(start.x - r.left);
        ghost.dataset.offY = String(start.y - r.top);
        document.body.appendChild(ghost);
        el.classList.add("dragging");
        dragged = true;
      }
      ghost.style.left = (e.clientX - Number(ghost.dataset.offX)) + "px";
      ghost.style.top = (e.clientY - Number(ghost.dataset.offY)) + "px";
      setHover(dropTargetAt(e.clientX, e.clientY));
      e.preventDefault();
    });

    el.addEventListener("pointerup", function (e) {
      if (!start || e.pointerId !== start.id) return;
      var target = ghost ? dropTargetAt(e.clientX, e.clientY) : null;
      var wasDrag = !!ghost;
      finish();
      if (wasDrag && target) onDrop(target);
    });

    el.addEventListener("pointercancel", finish);

    // A drag ends with a click event on the element; swallow it so it does not also place.
    el.addEventListener("click", function (e) {
      if (dragged) {
        dragged = false;
        e.stopImmediatePropagation();
        e.preventDefault();
      }
    }, true);
  }

  root.Drag = { makeDraggable: makeDraggable };
})(this);
