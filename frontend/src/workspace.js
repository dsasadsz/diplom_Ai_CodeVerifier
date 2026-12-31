import {highlight, editorHighlight} from "./highlight.js";

const $ = selector => document.querySelector(selector);
const all = selector => document.querySelectorAll(selector);
const locale = await fetch(new URL("./locales/ru.json", import.meta.url));
const t = await locale.json();
document.title = t.title;
for (const el of all("[data-t]")) el.textContent = t[el.dataset.t];
for (const el of all("[data-label]")) {
  el.setAttribute("aria-label", t[el.dataset.label]);
  if (el.tagName === "BUTTON") el.title = t[el.dataset.label];
}

const task = $("#task");
const form = $("#request");
const languages = all("[data-lang]");
const message = $("#message");
const code = $("#source code");
const copy = $("#copy");
const examples = $(".examples");
const dialog = $("dialog");
let language = "python";
let active = null;
let lastRequest = null;
let copyTimer;

function setLayout() {
  const dense = new URL(location.href).searchParams.get("variant") === "a";
  document.body.classList.toggle("dense", dense);
  for (const link of all("nav a")) {
    if ((link.id === "variantA") === dense) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (dense) form.after(examples);
  else $(".actions").before(examples);
}

for (const link of all("nav a")) {
  link.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (link.href !== location.href) history.pushState(null, "", link.href);
    setLayout();
  });
}
window.addEventListener("popstate", setLayout);
setLayout();

for (const step of t.helpSteps) {
  const item = document.createElement("li");
  item.textContent = step;
  $("dialog ol").append(item);
}
$("#help").onclick = () => dialog.showModal();
$("#close").onclick = () => dialog.close();
dialog.onclick = event => {
  if (event.target === dialog && !dialog.matches(":hover")) dialog.close();
};

task.placeholder = t.placeholder;
$("#shortcut").textContent = /Mac/.test(navigator.platform) ? t.macShortcut : t.shortcut;
function updateInput() {
  $("#clear").hidden = !task.value || !!active;
  $("#validation").hidden = true;
  task.removeAttribute("aria-invalid");
  $("#langInfo").textContent = t[lastRequest?.language ?? language];
  if (lastRequest) {
    const changed = task.value.trim() !== lastRequest.task || language !== lastRequest.language;
    $("#result span").textContent = changed ? t.previous : t.result;
  }
}

task.oninput = updateInput;
$("#clear").onclick = () => {
  task.value = "";
  updateInput();
  task.focus();
};
for (const button of languages) {
  button.onclick = () => {
    language = button.dataset.lang;
    for (const option of languages) option.setAttribute("aria-pressed", option === button);
    updateInput();
  };
}

for (const example of t.exampleList) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = example.name;
  button.title = example.text;
  button.onclick = () => {
    task.value = example.text;
    updateInput();
    task.focus();
  };
  $("#choices").append(button);
}

function status(state, description, elapsed) {
  $(".output").dataset.state = state;
  $("#state").textContent = t[state];
  $("#time").textContent = elapsed === undefined ? t.none :
    (elapsed / 1000).toLocaleString("ru-RU", {maximumFractionDigits: 1}) + " " + t.seconds;
  message.textContent = description;
  message.hidden = !description;
  const ready = state === "success";
  for (const el of all("#file, #copy, #source, .notice")) el.hidden = !ready;
  if (!ready) code.textContent = "";
  clearTimeout(copyTimer);
  $("#copy span").textContent = t.copy;
}

function busy(loading) {
  task.readOnly = loading;
  for (const button of all("[data-lang], #choices button, #generate")) button.disabled = loading;
  $("#generate span").textContent = loading ? t.generating : t.generate;
  $("#cancel").hidden = !loading;
  $("#shortcut").hidden = loading;
  form.setAttribute("aria-busy", loading);
  updateInput();
}

$("#cancel").onclick = () => active?.abort();
task.onkeydown = event => {
  if (!event.isComposing && (event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    form.requestSubmit();
  }
};
form.onsubmit = async event => {
  event.preventDefault();
  if (active) return;
  if (!task.value.trim()) {
    $("#validation").textContent = t.validation;
    $("#validation").hidden = false;
    task.setAttribute("aria-invalid", "true");
    task.focus();
    return;
  }
  lastRequest = {language, task: task.value.trim()};
  active = new AbortController();
  busy(true);
  status("pending", t.busy);
  const start = performance.now();
  try {
    const response = await fetch("/generate", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(lastRequest),
      signal: active.signal,
      redirect: "error",
    });
    if (!response.ok) {
      status("error", t["error" + response.status] || t.errorGeneric, performance.now() - start);
      return;
    }
    const output = await response.json();
    if (!output || output.language !== language || typeof output.code !== "string" || !output.code.trim()) {
      status("error", t.invalidResponse, performance.now() - start);
      return;
    }
    // Source is displayed as inert text nodes with lexical highlighting.
    highlight(code, output.code, language);
    $("#file").textContent = t.files[language];
    status("success", "", performance.now() - start);
  } catch (error) {
    const cancelled = active.signal.aborted;
    status(cancelled ? "cancelled" : "error", cancelled ? t.cancelled : error instanceof SyntaxError ? t.invalidResponse : t.errorGeneric, performance.now() - start);
  } finally {
    active = null;
    busy(false);
    const output = $(".output");
    if (!dialog.open && output.getBoundingClientRect().top > window.innerHeight - 160) {
      output.scrollIntoView({block: "start"});
    }
  }
};

copy.onclick = async () => {
  const value = code.textContent;
  try {
    await navigator.clipboard.writeText(value);
    if (value !== code.textContent) return;
    $("#copy span").textContent = t.copied;
    clearTimeout(copyTimer);
    copyTimer = setTimeout(() => { $("#copy span").textContent = t.copy; }, 1800);
  } catch {
    message.textContent = t.manualCopy;
    message.hidden = false;
  }
};

const checkForm = $("#checkForm");
const checkLanguage = $("#checkLanguage");
const solution = $("#solution");
const tests = $("#tests");
const outcome = $("#outcome");
const report = $("#report");
const run = $("#run");
const repair = $("#repair");
const repairTask = $("#repairTask");
const restore = $("#restore");
let originalCode = "";
const refreshEditors = [solution, tests].map(editor => editorHighlight(editor, () => checkLanguage.value));
function updateEditors() {
  for (const refresh of refreshEditors) refresh();
}

function forgetOriginal() {
  originalCode = "";
  restore.hidden = true;
}

restore.onclick = () => {
  solution.value = originalCode;
  updateEditors();
  forgetOriginal();
  clearReport();
  solution.focus();
};

function clearReport() {
  outcome.textContent = "";
  outcome.hidden = true;
  delete outcome.dataset.status;
  report.textContent = "";
  report.hidden = true;
  $("#instructions").textContent = t.instructions[checkLanguage.value];
}

checkForm.oninput = event => {
  if (event.target === solution || event.target === checkLanguage) forgetOriginal();
  clearReport();
};
checkLanguage.onchange = () => {
  forgetOriginal();
  updateEditors();
  clearReport();
};
$("#sample").onclick = () => {
  if ((solution.value || tests.value) && !confirm(t.replaceSample)) return;
  const sample = t.samples[checkLanguage.value];
  solution.value = sample.code;
  tests.value = sample.tests;
  updateEditors();
  repairTask.value = "";
  forgetOriginal();
  clearReport();
};

$("#useResult").onclick = () => {
  if (solution.value && solution.value !== code.textContent && !confirm(t.replaceDraft)) return;
  checkLanguage.value = lastRequest.language;
  solution.value = code.textContent;
  updateEditors();
  repairTask.value = lastRequest.task.slice(0, repairTask.maxLength);
  forgetOriginal();
  clearReport();
  $("#checks").open = true;
  tests.focus({preventScroll: true});
  $("#checks").scrollIntoView({block: "start"});
};

function showOutcome(state, description = "") {
  outcome.dataset.status = state;
  const heading = document.createElement("strong");
  heading.textContent = t[state];
  outcome.replaceChildren(heading);
  if (description) {
    const detail = document.createElement("span");
    detail.textContent = description;
    outcome.append(detail);
  }
  outcome.hidden = false;
}

function validRun(result) {
  return result && ["passed", "failed", "timeout"].includes(result.status) &&
    typeof result.output === "string" && Number.isSafeInteger(result.duration_ms) &&
    result.duration_ms >= 0;
}

function validRepair(result, original) {
  if (!result || !["passed", "timeout", "limit", "unchanged"].includes(result.reason) ||
      typeof result.code !== "string" || !result.code.trim() ||
      result.code.length > 65536 || result.code.includes("\0") ||
      !Array.isArray(result.runs) || result.runs.length < 1 || result.runs.length > 3 ||
      !result.runs.every(validRun) || !Number.isInteger(result.repairs) ||
      result.repairs < 0 || result.repairs > 2) return false;
  // The first run tests the submitted source. Further runs require a new candidate.
  if (result.runs.length === 1 ? result.code !== original : result.code.trim() === original.trim()) return false;
  const last = result.runs.at(-1).status;
  const expected = result.reason === "passed" ? "passed" : result.reason === "timeout" ? "timeout" : "failed";
  return result.status === (expected === "passed" ? "passed" : "failed") && last === expected &&
    result.runs.slice(0, -1).every(attempt => attempt.status === "failed") &&
    result.repairs === result.runs.length - 1 + Number(result.reason === "unchanged");
}

function runReport(attempt, index) {
  const article = document.createElement("section");
  article.className = "run-report";
  const heading = document.createElement("h3");
  const badge = document.createElement("span");
  badge.className = "run-status";
  badge.dataset.status = attempt.status;
  badge.textContent = t[attempt.status];
  heading.append(t.attempt + " " + index, badge, attempt.duration_ms + " " + t.milliseconds);
  const output = document.createElement("pre");
  output.tabIndex = 0;
  output.textContent = attempt.output || t.noOutput;
  article.append(heading, output);
  return article;
}

function showRepair(result, original) {
  if (!validRepair(result, original)) {
    showOutcome("error", t.invalidResponse);
    return;
  }
  const reasons = {
    passed: result.repairs ? t.repairPassed : t.initialPass,
    timeout: t.repairTimeout,
    limit: t.repairLimit,
    unchanged: t.repairRepeat,
  };
  if (result.code !== original) {
    originalCode = original;
    solution.value = result.code;
    updateEditors();
    restore.hidden = false;
  }
  showOutcome(result.status, reasons[result.reason]);
  const count = document.createElement("p");
  count.textContent = t.repairCount + ": " + result.repairs;
  report.append(count, ...result.runs.map((attempt, index) => runReport(attempt, index + 1)));
  report.hidden = false;
}

checkForm.onsubmit = async event => {
  event.preventDefault();
  if (run.disabled) return;
  const repairing = event.submitter === repair;
  clearReport();
  const body = {language: checkLanguage.value, code: solution.value, tests: tests.value};
  if (repairing) body.task = repairTask.value;
  if (![body.code, body.tests].every(value => value.trim() && value.length <= 65536)) {
    showOutcome("error", t.check422);
    (!body.code.trim() || body.code.length > 65536 ? solution : tests).focus();
    return;
  }
  const controls = [run, repair, repairTask, restore, solution, tests, checkLanguage, $("#sample"), $("#useResult")];
  for (const control of controls) control.disabled = true;
  if (repairing) repair.textContent = t.repairing;
  else run.textContent = t.running;
  checkForm.setAttribute("aria-busy", "true");
  showOutcome("pending", repairing ? t.repairing : t.running);
  try {
    const response = await fetch(repairing ? "/repair" : "/test", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(body),
      redirect: "error",
    });
    if (!response.ok) {
      showOutcome("error", t[(repairing ? "repair" : "check") + response.status] || t.checkGeneric);
      return;
    }
    const result = await response.json();
    if (repairing) {
      showRepair(result, body.code);
      return;
    }
    if (!validRun(result)) {
      showOutcome("error", t.invalidResponse);
      return;
    }
    showOutcome(result.status, result.duration_ms + " " + t.milliseconds);
    report.append(runReport(result, 1));
    report.hidden = false;
  } catch (error) {
    showOutcome("error", error instanceof SyntaxError ? t.invalidResponse : t.checkGeneric);
  } finally {
    for (const control of controls) control.disabled = false;
    run.textContent = t.run;
    repair.textContent = t.repair;
    checkForm.setAttribute("aria-busy", "false");
    if (!dialog.open && $("#checks").open) outcome.scrollIntoView({block: "nearest"});
  }
};

clearReport();
status("idle", t.empty);
updateInput();
document.body.hidden = false;
