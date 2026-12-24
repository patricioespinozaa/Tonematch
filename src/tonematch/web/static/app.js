/* tonematch — local web interface (F0007). No dependencies or build.
   Entry point: starts each view and shows the one in the address bar. */
import { $ } from "./js/dom.js";
import { initIterations, renderIterations } from "./js/iterations.js";
import { initLive, renderLive, stop } from "./js/live.js";
import { initPractice, leavePractice } from "./js/practice/view.js";
import { initReport } from "./js/report.js";
import { initUpload } from "./js/upload.js";

// Each view is <section id="view-NAME"> in index.html; onShow runs every time it appears
// and onHide every time another one replaces it. `section` is the data-tab of the link marked
// in the top bar; the views of "comparar" are also its steps.
const VIEWS = {
  subir: { section: "comparar", init: initUpload },
  informe: { section: "comparar", init: initReport },
  iteraciones: { section: "comparar", init: initIterations, onShow: renderIterations },
  vivo: { section: "vivo", init: initLive, onShow: renderLive, onHide: stop },
  practicar: { section: "practicar", init: initPractice, onHide: leavePractice },
};
const DEFAULT_VIEW = "subir";
let current = null;

function mark(links, chosen, value) {
  for (const a of document.querySelectorAll(links)) {
    if (a === chosen) a.setAttribute("aria-current", value);
    else a.removeAttribute("aria-current");
  }
}

function route() {
  const tab = location.hash.slice(1);
  const view = Object.hasOwn(VIEWS, tab) ? tab : DEFAULT_VIEW;
  for (const name of Object.keys(VIEWS)) $(`#view-${name}`).hidden = name !== view;
  const { section } = VIEWS[view];
  mark(".tabs a", $(`.tabs a[data-tab="${section}"]`), "page");
  mark(".subnav a", $(`.subnav a[href="#${view}"]`), "step");
  $(".subnav").hidden = section !== "comparar";
  if (current && current !== view) VIEWS[current].onHide?.();
  current = view;
  VIEWS[view].onShow?.();
  window.scrollTo(0, 0);
}

for (const { init } of Object.values(VIEWS)) init();
window.addEventListener("hashchange", route);
route();
