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
    if (output.language !== language || typeof output.code !== "string" || !output.code.trim()) {
      status("error", t.error502, performance.now() - start);
      return;
    }
    // Model output is untrusted. Keep it as plain text, including HTML and Markdown.
    code.textContent = output.code;
    $("#file").textContent = t.files[language];
    status("success", "", performance.now() - start);
  } catch {
    const cancelled = active.signal.aborted;
    status(cancelled ? "cancelled" : "error", cancelled ? t.cancelled : t.errorGeneric, performance.now() - start);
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

function forgetOriginal() {
  originalCode = "";
  restore.hidden = true;
}

restore.onclick = () => {
  solution.value = originalCode;
  forgetOriginal();
  clearReport();
  solution.focus();
};

function clearReport() {
  outcome.textContent = "";
  delete outcome.dataset.status;
  report.textContent = "";
  report.hidden = true;
  $("#instructions").textContent = t.instructions[checkLanguage.value];
}

checkForm.oninput = event => {
  if (event.target === solution || event.target === checkLanguage) forgetOriginal();
  clearReport();
};
checkLanguage.onchange = clearReport;
$("#sample").onclick = () => {
  if ((solution.value || tests.value) && !confirm(t.replaceSample)) return;
  const sample = t.samples[checkLanguage.value];
  solution.value = sample.code;
  tests.value = sample.tests;
  repairTask.value = "";
  forgetOriginal();
  clearReport();
};

$("#useResult").onclick = () => {
  if (solution.value && solution.value !== code.textContent && !confirm(t.replaceDraft)) return;
  checkLanguage.value = lastRequest.language;
  solution.value = code.textContent;
  repairTask.value = lastRequest.task.slice(0, repairTask.maxLength);
  forgetOriginal();
  clearReport();
  $("#checks").open = true;
  tests.focus({preventScroll: true});
  $("#checks").scrollIntoView({block: "start"});
};

function showRepair(result, original) {
  const reasons = {
    passed: result.repairs ? t.repairPassed : t.initialPass,
    timeout: t.repairTimeout,
    limit: t.repairLimit,
    unchanged: t.repairRepeat,
  };
  if (!Object.hasOwn(reasons, result.reason) || !result.runs?.length || !result.code) {
    outcome.textContent = t.checkGeneric;
    return;
  }
  if (result.code !== original) {
    originalCode = original;
    solution.value = result.code;
    restore.hidden = false;
  }
  outcome.dataset.status = result.status;
  outcome.textContent = reasons[result.reason];
  const reports = result.runs.map((attempt, index) => {
    const title = [t.attempt, index + 1, "·", t[attempt.status], "·",
      attempt.duration_ms, t.milliseconds].join(" ");
    return [title, attempt.output].filter(Boolean).join("\n");
  });
  report.textContent = [t.repairCount + " " + result.repairs, ...reports].join("\n\n");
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
    outcome.textContent = t.check422;
    return;
  }
  const controls = [run, repair, repairTask, restore, solution, tests, checkLanguage, $("#sample"), $("#useResult")];
  for (const control of controls) control.disabled = true;
  if (repairing) repair.textContent = t.repairing;
  else run.textContent = t.running;
  try {
    const response = await fetch(repairing ? "/repair" : "/test", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(body),
      redirect: "error",
    });
    if (!response.ok) {
      outcome.textContent = t[(repairing ? "repair" : "check") + response.status] || t.checkGeneric;
      return;
    }
    const result = await response.json();
    if (repairing) {
      showRepair(result, body.code);
      return;
    }
    if (!["passed", "failed", "timeout"].includes(result.status)) {
      outcome.textContent = t.check503;
      return;
    }
    outcome.dataset.status = result.status;
    outcome.textContent = [t[result.status], "·", result.duration_ms, t.milliseconds].join(" ");
    report.textContent = result.output;
    report.hidden = !result.output;
  } catch {
    outcome.textContent = t.checkGeneric;
  } finally {
    for (const control of controls) control.disabled = false;
    run.textContent = t.run;
    repair.textContent = t.repair;
    if (!dialog.open) outcome.scrollIntoView({block: "nearest"});
  }
};

clearReport();
status("idle", t.empty);
updateInput();
document.body.hidden = false;
