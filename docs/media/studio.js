"use strict";

const el = id => document.getElementById(id);
function select(button) {
  for (const other of button.parentElement.querySelectorAll("button")) {
    other.setAttribute("aria-pressed", String(other === button));
  }
}

const descriptions = {race: "01 / Race day", studio: "02 / Studio", track: "03 / Trackside"};
for (const button of document.querySelectorAll("[data-look]")) {
  button.addEventListener("click", () => {
    const id = button.dataset.look;
    const file = "media/" + id + ".jpg";
    select(button);
    el("art").src = file;
    el("art").alt = descriptions[id] + ". Six Repdeck screenshots showing work, rest, interval settings, presets, controls and the weekly chart.";
    el("legend").textContent = descriptions[id];
    el("full").href = file;
  });
}

for (const button of document.querySelectorAll("[data-close]")) {
  button.addEventListener("click", () => button.closest("dialog").close());
}
el("compare").addEventListener("click", () => el("gallery").showModal());
const movie = el("movie"), player = el("playback");
function startReplay() {
  if (!movie.open) return;
  player.currentTime = 0;
  player.play().catch(() => {}); // Manual controls remain available if autoplay is blocked.
}
function replayFailed() {
  el("video-note").textContent = "This browser could not play the sample. Use the Repdeck demo instructions to reproduce it locally.";
}
el("open").addEventListener("click", () => {
  movie.showModal();
  if (player.src) return startReplay();
  if (el("replay-script")) return;
  const script = document.createElement("script");
  script.id = "replay-script";
  script.src = "media/replay.js";
  script.onload = startReplay;
  script.onerror = () => {
    script.remove();
    replayFailed();
  };
  document.head.append(script);
});
player.addEventListener("error", replayFailed);
movie.addEventListener("close", () => player.pause());

function update() {
  const name = el("name").value, sub = el("sub").value, keys = el("terms").value;
  el("shown-name").textContent = name || "App name";
  el("shown-sub").textContent = sub || "Subtitle";
  const counts = [["nc", [...name].length, 30], ["sc", [...sub].length, 30], ["kc", new TextEncoder().encode(keys).length, 100]];
  const warnings = [];
  for (const [id, count, limit] of counts) {
    const bad = count > limit || (id === "nc" && count < 2);
    el(id).textContent = count + " / " + limit + (id === "kc" ? " bytes" : "");
    el(id).classList.toggle("warn", bad);
    if (bad) warnings.push(id === "nc" ? "Use 2–30 characters for the name." : id === "sc" ? "Shorten the subtitle." : "Trim the keyword list.");
  }
  if (/,\s|\s,/.test(keys)) warnings.push("Remove spaces next to commas.");
  el("message").textContent = warnings.join(" ") || "The example checks field lengths and comma spacing.";
}
document.querySelectorAll(".lab input,.lab textarea").forEach(field => field.addEventListener("input", update));
update();

const cmd = el("cmd"), copyButton = el("copy");
const prefix = cmd.textContent.split("\n").slice(0,3).join("\n");
const tips = {
  claude: el("next").textContent,
  codex: "In your app directory, start Codex and type $aso-studio.",
  cli: "Use campaign --help for the three design directions or init to create a private working folder."
};
let reset;
for (const button of document.querySelectorAll("[data-target]")) {
  button.addEventListener("click", () => {
    select(button);
    const target = button.dataset.target;
    cmd.textContent = prefix + "\npython3 ASO-Studio.py " + (target === "cli" ? "--help" : "install --target " + target);
    el("next").textContent = tips[target];
    copyButton.textContent = "Copy";
  });
}
copyButton.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(cmd.textContent);
    copyButton.textContent = "Copied";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(cmd);
    const selection = getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    copyButton.textContent = "Selected";
  }
  clearTimeout(reset);
  reset = setTimeout(() => copyButton.textContent = "Copy", 2000);
});
