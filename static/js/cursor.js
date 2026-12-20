(() => {
  const desktop = window.matchMedia("(pointer: fine) and (min-width: 1024px)");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const ring = document.getElementById("pen-ring"),
    nib = document.getElementById("pen-nib"),
    root = document.documentElement;
  let x = 0,
    y = 0,
    rx = 0,
    ry = 0,
    frame = 0,
    visible = false;
  function follow() {
    rx += (x - rx) * 0.15;
    ry += (y - ry) * 0.15;
    ring.style.setProperty("--x", rx - 16 + "px");
    ring.style.setProperty("--y", ry - 16 + "px");
    frame = Math.abs(x - rx) + Math.abs(y - ry) > 0.08 ? requestAnimationFrame(follow) : 0;
  }
  function hide() {
    visible = false;
    root.classList.remove("pen-cursor-active");
    cancelAnimationFrame(frame);
    frame = 0;
  }
  function move(e) {
    if (e.pointerType === "touch" || !desktop.matches || reduce.matches) {
      hide();
      return;
    }
    x = e.clientX;
    y = e.clientY;
    if (!visible) {
      visible = true;
      rx = x;
      ry = y;
      root.classList.add("pen-cursor-active");
    }
    nib.style.setProperty("--x", x + "px");
    nib.style.setProperty("--y", y + "px");
    ring.classList.toggle(
      "hovering",
      !!e.target.closest("a,button,input,textarea,select,label,[role=button]"),
    );
    if (!frame) frame = requestAnimationFrame(follow);
  }
  function configure() {
    hide();
    document.removeEventListener("pointermove", move);
    if (desktop.matches && !reduce.matches && !matchMedia("(pointer: coarse)").matches)
      document.addEventListener("pointermove", move, { passive: true });
  }
  desktop.addEventListener("change", configure);
  reduce.addEventListener("change", configure);
  document.addEventListener("pointerleave", hide);
  window.addEventListener("blur", hide);
  configure();
})();
