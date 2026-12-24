/* tonematch — local web interface (F0007). No dependencies or build.
   Entry point: starts each view and shows the one in the address bar. */
import { $ } from "./js/dom.js";
import { initIterations, renderIterations } from "./js/iterations.js";
import { initLive, renderLive, stop } from "./js/live.js";
import { initPractice, leavePractice } from "./js/practice/view.js";
import { initReport } from "./js/report.js";
import { initList, renderList } from "./js/sheets/list.js";
import { hideSheet, initSheet, showSheet } from "./js/sheets/view.js";
import { refreshSongs } from "./js/songs.js";
import { initUpload } from "./js/upload.js";

// Each view is <section id="view-NAME"> in index.html; onShow runs every time it appears
// and onHide every time another one replaces it. What follows the name in the address, as in
// #ficha/loser, reaches onShow. `section` is the data-tab of the link marked in the top bar; the
// views of "comparar" are also its steps.
const VIEWS = {
  subir: { section: "comparar", init: initUpload, onShow: refreshSongs },
  informe: { section: "comparar", init: initReport },
  iteraciones: { section: "comparar", init: initIterations, onShow: renderIterations },
  vivo: { section: "vivo", init: initLive, onShow: renderLive, onHide: stop },
  canciones: { section: "canciones", init: initList, onShow: renderList },
  ficha: { section: "canciones", init: initSheet, onShow: showSheet, onHide: hideSheet },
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

function decoded(part) {
  try { return decodeURIComponent(part); } catch { return part; } // a % written by hand
}

function route() {
  const [tab, ...rest] = location.hash.slice(1).split("/").map(decoded);
  const view = Object.hasOwn(VIEWS, tab) ? tab : DEFAULT_VIEW;
  for (const name of Object.keys(VIEWS)) $(`#view-${name}`).hidden = name !== view;
  const { section } = VIEWS[view];
  mark(".tabs a", $(`.tabs a[data-tab="${section}"]`), "page");
  mark(".subnav a", $(`.subnav a[href="#${view}"]`), "step");
  $(".subnav").hidden = section !== "comparar";
  if (current && current !== view) VIEWS[current].onHide?.();
  current = view;
  VIEWS[view].onShow?.(...rest);
  window.scrollTo(0, 0);
}

for (const { init } of Object.values(VIEWS)) init();
window.addEventListener("hashchange", route);
route();
