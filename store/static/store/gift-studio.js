(() => {
  const bundle = document.querySelector("[data-gift-bundle]");
  if (bundle) {
    const controls = [...bundle.querySelectorAll("input[name='items']")];
    const budgetInput = bundle.elements.budget;
    const items = bundle.querySelector("[data-bundle-items]");
    const empty = bundle.querySelector("[data-bundle-empty]");
    const total = bundle.querySelector("[data-bundle-total]");
    const mobileTotal = bundle.querySelector("[data-mobile-bundle-total]");
    const budgetStatus = bundle.querySelector("[data-bundle-budget]");
    const feedback = bundle.querySelector("[data-bundle-feedback]");
    const save = bundle.querySelector("[data-save-bundle]");
    const load = bundle.querySelector("[data-load-bundle]");
    const copy = bundle.querySelector("[data-copy-bundle]");
    const limit = Number(bundle.dataset.limit);
    const storageKey = "mango.giftStudio.bundle.v1";
    const money = new Intl.NumberFormat("en-IE", { style: "currency", currency: "EUR" });

    function selected() {
      return controls.filter((control) => control.checked);
    }

    function planURL(ids, budget) {
      const url = new URL(location.pathname, location.href);
      for (const id of ids) url.searchParams.append("items", id);
      if (budget) url.searchParams.set("budget", budget);
      return url;
    }

    function render() {
      const picks = selected();
      const cost = picks.reduce((sum, control) => sum + Number(control.dataset.price), 0);
      total.textContent = money.format(cost / 100);
      mobileTotal.textContent = total.textContent;
      empty.hidden = picks.length > 0;
      items.replaceChildren(...picks.map((control) => {
        const row = document.createElement("li");
        const name = document.createElement("span");
        const price = document.createElement("strong");
        name.textContent = control.dataset.name;
        price.textContent = money.format(Number(control.dataset.price) / 100);
        row.append(name, price);
        return row;
      }));
      const amount = budgetInput.value.trim();
      const budget = amount && budgetInput.checkValidity() ? Math.round(Number(amount) * 100) : null;
      const left = budget === null ? null : budget - cost;
      budgetStatus.dataset.over = String(left !== null && left < 0);
      budgetStatus.textContent = left === null ? "Add a budget to see how much you have left."
        : left < 0 ? "Over budget by " + money.format(Math.abs(left) / 100)
        : money.format(left / 100) + " left in budget";
    }

    bundle.addEventListener("change", (event) => {
      if (event.target.name === "items") {
        if (selected().length > limit) {
          event.target.checked = false;
          feedback.textContent = "Choose up to " + limit + " products. Deselect one to add another.";
        } else {
          feedback.textContent = "";
        }
      }
      render();
    });
    budgetInput.addEventListener("input", render);

    try {
      load.hidden = !localStorage.getItem(storageKey);
      save.hidden = false;
    } catch {}
    save.addEventListener("click", () => {
      try {
        localStorage.setItem(storageKey, JSON.stringify({
          ids: selected().map((control) => control.value),
          budget: budgetInput.checkValidity() ? budgetInput.value : "",
        }));
        load.hidden = false;
        feedback.textContent = "Bundle saved in this browser.";
      } catch {
        feedback.textContent = "The browser could not save this bundle.";
      }
    });
    load.addEventListener("click", () => {
      try {
        const plan = JSON.parse(localStorage.getItem(storageKey));
        const ids = plan.ids.filter((value) => typeof value === "string" && /^\d{1,18}$/.test(value));
        location.assign(planURL(ids.slice(0, limit), typeof plan.budget === "string" ? plan.budget : ""));
      } catch {
        feedback.textContent = "No saved bundle could be loaded.";
      }
    });
    if (navigator.clipboard) {
      copy.hidden = false;
      copy.addEventListener("click", async () => {
        const url = planURL(selected().map((control) => control.value), budgetInput.checkValidity() ? budgetInput.value : "");
        try {
          await navigator.clipboard.writeText(url.href);
          feedback.textContent = "Plan link copied.";
        } catch {
          feedback.textContent = "Use Update plan, then copy the address from your browser.";
        }
      });
    }
    render();
  }

  const note = document.querySelector("[data-gift-note]");
  if (note) {
    const stage = document.querySelector("[data-note-stage]");
    const headline = stage.querySelector("[data-note-headline]");
    const recipient = stage.querySelector("[data-note-to]");
    const message = stage.querySelector("[data-note-message]");
    const sender = stage.querySelector("[data-note-from]");
    const print = note.querySelector("[data-print-note]");
    const copy = note.querySelector("[data-copy-note]");
    const feedback = note.querySelector("[data-note-feedback]");
    const designs = new Map([...document.querySelectorAll("[data-theme-key]")].map(
      (design) => [design.dataset.themeKey, design.dataset.headline],
    ));

    function preview() {
      const theme = note.elements.theme.value;
      stage.dataset.theme = designs.has(theme) ? theme : "birthday";
      headline.textContent = designs.get(theme) || designs.get("birthday");
      recipient.textContent = note.elements.recipient.value.trim();
      message.textContent = note.elements.message.value.trim();
      const from = note.elements.sender.value.trim();
      sender.textContent = from ? "From " + from : "";
    }

    note.addEventListener("input", preview);
    note.addEventListener("change", preview);
    note.querySelector("[data-preview-note]").hidden = true;
    if (typeof window.print === "function") {
      print.hidden = false;
      print.addEventListener("click", () => window.print());
    }
    if (navigator.clipboard) {
      copy.hidden = false;
      copy.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText([recipient, headline, message, sender]
            .map((part) => part.textContent).filter(Boolean).join("\n\n"));
          feedback.textContent = "Note copied.";
        } catch {
          feedback.textContent = "Select the preview text to copy it.";
        }
      });
    }
    preview();
  }
})();
