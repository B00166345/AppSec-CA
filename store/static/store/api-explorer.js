const explorer = document.querySelector("[data-api-explorer]");

if (explorer && window.fetch) {
  explorer.hidden = false;
  const form = explorer.querySelector("[data-api-query]");
  const status = explorer.querySelector("[data-api-status]");
  const output = explorer.querySelector("[data-api-output]");
  const button = form.querySelector("button");
  const copy = explorer.querySelector("[data-api-copy]");
  const historyPanel = explorer.querySelector("[data-api-history]");
  const historyList = historyPanel.querySelector("ul");
  const apiRoot = new URL(document.querySelector(".api-hero a").href);
  const recent = [];

  function configureURL() {
    const chosen = form.elements.custom.value.trim() || form.elements.resource.value;
    const endpoint = new URL(chosen, apiRoot);
    if (endpoint.origin !== apiRoot.origin || !endpoint.pathname.startsWith(apiRoot.pathname)
        || !/^[-/a-z0-9_]*$/i.test(endpoint.pathname.slice(apiRoot.pathname.length))) {
      throw new Error("Use an endpoint within " + apiRoot.pathname + ".");
    }
    for (const [key, value] of new URLSearchParams(form.elements.params.value)) {
      endpoint.searchParams.set(key, value);
    }
    return endpoint;
  }

  function record(endpoint) {
    const path = endpoint.pathname + endpoint.search;
    const existing = recent.indexOf(path);
    if (existing >= 0) recent.splice(existing, 1);
    recent.unshift(path);
    recent.splice(5);
    historyList.replaceChildren(...recent.map((item) => {
      const entry = document.createElement("li");
      const control = document.createElement("button");
      control.type = "button";
      control.textContent = item;
      control.addEventListener("click", () => {
        form.elements.custom.value = item;
        form.elements.params.value = "";
        form.requestSubmit();
      });
      entry.append(control);
      return entry;
    }));
    historyPanel.hidden = false;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.disabled) return;
    let endpoint;
    try {
      endpoint = configureURL();
    } catch (error) {
      status.textContent = error.message;
      output.hidden = true;
      copy.hidden = true;
      return;
    }
    button.disabled = true;
    output.hidden = true;
    copy.hidden = true;
    status.textContent = "Loading response…";

    try {
      const response = await fetch(endpoint, {
        headers: { Accept: "application/json" }, redirect: "error",
      });
      status.textContent = "HTTP " + response.status + " · " + endpoint.pathname;
      if (!response.headers.get("content-type")?.includes("application/json")) {
        output.textContent = "This endpoint did not return JSON.";
      } else {
        output.textContent = JSON.stringify(await response.json(), null, 2);
        copy.hidden = !navigator.clipboard;
      }
      output.hidden = false;
      record(endpoint);
    } catch {
      status.textContent = "Could not load this endpoint. Check the path and include the trailing slash.";
    } finally {
      button.disabled = false;
    }
  });

  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(output.textContent);
      status.textContent = "JSON copied.";
    } catch {
      status.textContent = "Could not copy automatically. Select the response to copy it.";
    }
  });
}
