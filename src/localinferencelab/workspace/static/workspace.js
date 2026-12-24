(() => {
  const themes = [...document.querySelectorAll("[data-theme-choice]")];
  const apply = (theme) => {
    document.documentElement.dataset.theme = theme;
    for (const button of themes) button.setAttribute("aria-pressed", String(button.dataset.themeChoice === theme));
  };
  let preference;
  try { preference = localStorage.getItem("lilab-theme"); } catch { /* Storage is optional. */ }
  apply(["light", "dark"].includes(preference) ? preference : matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  for (const button of themes) button.addEventListener("click", () => {
    apply(button.dataset.themeChoice);
    try { localStorage.setItem("lilab-theme", button.dataset.themeChoice); } catch { /* Apply for this view. */ }
  });

  const lab = document.querySelector("[data-lab-form]");
  if (lab) {
    const plan = () => {
      const preset = lab.querySelector("input[name=preset]:checked");
      const count = Number(preset.dataset.prompts) || 0;
      const repeats = lab.elements.repeats.valueAsNumber;
      lab.querySelector("[data-custom-field]").hidden = preset.value !== "custom";
      const cold = lab.elements.cold_start.checked ? count : 0;
      const totals = { prompts: count, warmups: count, measured: count * repeats, cold, total: count * (1 + repeats) + cold };
      for (const key of Object.keys(totals)) {
        lab.querySelector("[data-plan-" + key + "]").textContent = count && Number.isFinite(totals[key]) ? totals[key] : "—";
      }
    };
    lab.addEventListener("input", plan);
    plan();
  }

  const job = document.querySelector("[data-job-url]");
  if (job) {
    const status = job.querySelector("[data-job-count]");
    const progress = job.querySelector("[data-job-progress]");
    const poll = async () => {
      try {
        const response = await fetch(job.dataset.jobUrl);
        if (response.status === 404) { location.reload(); return; }
        if (!response.ok) throw new Error("Status unavailable");
        const update = await response.json();
        if (update.finished) { location.reload(); return; }
        const text = update.saved + " of " + update.total + " trials saved." + (update.cancel_requested ? " Cancellation requested." : "");
        if (status.textContent !== text) status.textContent = text;
        progress.value = update.saved;
      } catch {
        status.textContent = "Status temporarily unavailable. Retrying.";
      }
      setTimeout(poll, 1500);
    };
    setTimeout(poll, 1500);
  }
  const download = document.querySelector("[data-download-url]");
  if (download) {
    const stage = download.querySelector("[data-download-stage]");
    const count = download.querySelector("[data-download-count]");
    const progress = download.querySelector("[data-download-progress]");
    const pollDownload = async () => {
      try {
        const response = await fetch(download.dataset.downloadUrl);
        if (!response.ok) throw new Error("Status unavailable");
        const update = await response.json();
        if (update.state !== "running") { location.reload(); return; }
        if (update.completed > 0) progress.value = update.completed;
        stage.textContent = update.stage;
        const text = update.cancel_requested ? "Cancellation requested." :
          Math.round(update.completed / 1048576) + " MiB observed of " +
          Math.round(update.total / 1048576) + " MiB reviewed.";
        if (count.textContent !== text) count.textContent = text;
      } catch {
        count.textContent = "Download status temporarily unavailable. Retrying.";
      }
      setTimeout(pollDownload, 1500);
    };
    setTimeout(pollDownload, 1500);
  }
})();
