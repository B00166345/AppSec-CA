const searchForm = document.querySelector("#shop-search");
const catalog = document.querySelector("[data-catalog]");
const shopStatus = document.querySelector("[data-shop-status]");
const wishlistGrid = document.querySelector("[data-wishlist-grid]");
const savedGrid = document.querySelector("[data-saved-grid]");
let pendingWishlist = false;

function announce(message) {
  shopStatus.textContent = message;
}

if (catalog && searchForm && window.fetch && window.AbortController) {
  const searchInput = searchForm.elements.q;
  const status = catalog.querySelector("[data-catalog-status]");
  let currentRequest;
  let searchTimer;

  function catalogUrl() {
    const url = new URL(searchForm.action);
    const params = new URLSearchParams(new FormData(searchForm));
    for (const [name, value] of [...params]) {
      if (!value || (name === "sort" && value === "newest")) params.delete(name);
    }
    url.search = params.toString();
    return url;
  }

  function syncControls(url) {
    searchInput.value = url.searchParams.get("q") || "";
    searchForm.elements.category.value = url.searchParams.get("category") || "";
    searchForm.elements.sort.value = url.searchParams.get("sort") || "newest";
    if (!searchForm.elements.sort.value) searchForm.elements.sort.value = "newest";
    searchForm.elements.in_stock.checked = url.searchParams.get("in_stock") === "1";
    searchForm.elements.on_sale.checked = url.searchParams.get("on_sale") === "1";
    searchForm.elements.min_price.value = url.searchParams.get("min_price") || "";
    searchForm.elements.max_price.value = url.searchParams.get("max_price") || "";
  }

  async function loadCatalog(url, { historyMode = "push", focus = null, sync = true } = {}) {
    clearTimeout(searchTimer);
    currentRequest?.abort();
    const controller = new AbortController();
    currentRequest = controller;
    const results = catalog.querySelector("[data-catalog-results]");
    results.setAttribute("aria-busy", "true");
    try {
      const response = await fetch(url, {
        headers: { "X-Mango-Fragment": "catalog" },
        signal: controller.signal,
      });
      if (!response.ok) throw new Error("Catalog request failed");
      const markup = new DOMParser().parseFromString(await response.text(), "text/html");
      const next = markup.querySelector("[data-catalog-results]");
      if (!next) throw new Error("Catalog results missing");
      if (controller.signal.aborted) return;
      results.replaceWith(next);
      if (historyMode === "push" && url.href !== window.location.href) history.pushState(null, "", url);
      if (historyMode === "replace") history.replaceState(null, "", url);
      if (sync) syncControls(url);
      if (focus) {
        const target = focus === "category"
          ? next.querySelector('[aria-current="true"]')
          : document.querySelector("#catalog-title");
        if (target) {
          target.tabIndex = focus === "category" ? 0 : -1;
          target.focus({ preventScroll: true });
          if (focus !== "category") target.scrollIntoView({ block: "nearest" });
        }
      }
      const count = next.dataset.resultCount;
      status.textContent = count === "1" ? "1 product found." : count + " products found.";
    } catch (error) {
      if (error.name !== "AbortError") window.location.assign(url);
    } finally {
      if (currentRequest === controller) results.removeAttribute("aria-busy");
    }
  }

  searchForm.addEventListener("submit", (event) => {
    event.preventDefault();
    loadCatalog(catalogUrl());
  });
  searchInput.addEventListener("input", () => {
    currentRequest?.abort();
    clearTimeout(searchTimer);
    if (searchForm.checkValidity()) {
      searchTimer = setTimeout(() => loadCatalog(catalogUrl(), { historyMode: "replace", sync: false }), 250);
    }
  });
  catalog.addEventListener("change", (event) => {
    if (["sort", "in_stock", "on_sale", "min_price", "max_price"].includes(event.target.name)
        && searchForm.checkValidity()) {
      loadCatalog(catalogUrl());
    }
  });
  catalog.addEventListener("click", (event) => {
    const link = event.target.closest("[data-catalog-link]");
    if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const focus = link.closest(".chips") ? "category" : "results";
    const url = new URL(link.href);
    syncControls(url);
    loadCatalog(url, { focus, sync: false });
  });
  window.addEventListener("popstate", () => {
    const url = new URL(window.location.href);
    syncControls(url);
    loadCatalog(url, { historyMode: "none", sync: false });
  });
}

if (window.fetch) {
  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!form.matches("[data-wishlist-form]")) return;
    event.preventDefault();
    if (pendingWishlist) return;
    pendingWishlist = true;
    const button = form.querySelector("button");
    button.setAttribute("aria-disabled", "true");
    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { "X-Mango-Fragment": "wishlist" },
        body: new FormData(form),
      });
      if (!response.ok) throw new Error("Wishlist request failed");
      const result = await response.json();
      for (const matching of document.querySelectorAll("[data-wishlist-form]")) {
        if (matching.dataset.wishlistForm !== form.dataset.wishlistForm) continue;
        matching.elements.intent.value = result.saved ? "remove" : "save";
        matching.querySelector("button").setAttribute("aria-pressed", String(result.saved));
        matching.querySelector("[data-wishlist-label]").textContent = result.saved ? "Saved" : "Save to wishlist";
      }
      for (const badge of document.querySelectorAll("[data-wishlist-count]")) {
        badge.textContent = result.count;
        badge.hidden = result.count === 0;
      }

      const grid = wishlistGrid || savedGrid;
      const card = form.closest("[data-product-card]");
      if (grid && card?.parentElement === grid && !result.saved) {
        const next = card.nextElementSibling || card.previousElementSibling;
        card.remove();
        if (next) {
          next.querySelector("a").focus();
        } else if (wishlistGrid) {
          const empty = document.querySelector("[data-wishlist-empty]");
          empty.hidden = false;
          empty.querySelector("a").focus();
        } else {
          document.querySelector("[data-saved-section]").hidden = true;
          const title = document.querySelector("#main .page-title");
          title.tabIndex = -1;
          title.focus();
        }
      }
      announce(result.message);
    } catch {
      announce("Your wishlist could not be updated. Please try again.");
    } finally {
      button.removeAttribute("aria-disabled");
      pendingWishlist = false;
    }
  });
}

for (const button of document.querySelectorAll("[data-step]")) {
  button.hidden = false;
  button.addEventListener("click", () => {
    const input = button.form.elements.quantity;
    const value = input.valueAsNumber || Number(input.min);
    input.value = Math.max(Number(input.min), Math.min(Number(input.max), value + Number(button.dataset.step)));
    announce("Quantity set to " + input.value + ". Select Update to save.");
  });
}

const quickDialog = document.querySelector("[data-quick-dialog]");
if (quickDialog && typeof quickDialog.showModal === "function" && window.fetch && window.AbortController) {
  const panel = quickDialog.querySelector("[data-quick-content]");
  let quickRequest;
  let quickTrigger;

  quickDialog.addEventListener("close", () => {
    quickRequest?.abort();
    panel.removeAttribute("aria-busy");
    panel.replaceChildren();
    if (quickTrigger?.isConnected) quickTrigger.focus();
  });
  document.addEventListener("click", async (event) => {
    const link = event.target.closest("[data-quick-view]");
    if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    quickRequest?.abort();
    quickTrigger = link;
    const controller = new AbortController();
    quickRequest = controller;
    const url = new URL(link.dataset.quickView, window.location.href);
    url.searchParams.set("next", window.location.pathname + window.location.search);
    panel.setAttribute("aria-busy", "true");
    panel.textContent = "Loading product…";
    if (!quickDialog.open) quickDialog.showModal();
    try {
      const response = await fetch(url, { signal: controller.signal });
      if (!response.ok) throw new Error("Quick view request failed");
      const html = new DOMParser().parseFromString(await response.text(), "text/html");
      const product = html.querySelector("[data-quick-product]");
      if (!product) throw new Error("Quick view details missing");
      if (controller.signal.aborted || !quickDialog.open) return;
      panel.replaceChildren(product);
    } catch (error) {
      if (error.name !== "AbortError") window.location.assign(link.href);
    } finally {
      if (quickRequest === controller) panel.removeAttribute("aria-busy");
    }
  });
}

const printReceipt = document.querySelector("[data-print-receipt]");
if (printReceipt && typeof window.print === "function") {
  printReceipt.hidden = false;
  printReceipt.addEventListener("click", () => window.print());
}

const cartDialog = document.querySelector("[data-cart-dialog]");
if (cartDialog && cartDialog.showModal && window.fetch && window.AbortController) {
  const trigger = document.querySelector("[data-cart-preview]");
  const panel = cartDialog.querySelector("[data-cart-panel]");
  let previewRequest;
  trigger.hidden = false;
  trigger.addEventListener("click", async (event) => {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    previewRequest?.abort();
    const controller = new AbortController();
    previewRequest = controller;
    panel.textContent = "Loading your cart…";
    panel.setAttribute("aria-busy", "true");
    cartDialog.showModal();
    try {
      const response = await fetch(trigger.dataset.cartPreview, { signal: controller.signal, cache: "no-store" });
      if (!response.ok) throw new Error("Cart preview unavailable");
      const markup = new DOMParser().parseFromString(await response.text(), "text/html");
      const content = markup.querySelector("[data-cart-preview-content]");
      if (!content) throw new Error("Cart preview response missing");
      if (cartDialog.open && !controller.signal.aborted) panel.replaceChildren(content);
    } catch (error) {
      if (error.name !== "AbortError") window.location.assign(trigger.href);
    } finally {
      if (previewRequest === controller) panel.removeAttribute("aria-busy");
    }
  });
  cartDialog.addEventListener("close", () => {
    previewRequest?.abort();
    panel.replaceChildren();
    trigger.focus();
  });
}

if (window.fetch) {
  const toast = document.querySelector("[data-cart-toast]");
  const fullCart = document.querySelector("[data-cart-page]");
  let cartPending = false;
  let toastTimer;

  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (fullCart || !form.matches("[data-cart-add]")) return;
    event.preventDefault();
    if (cartPending) return;
    const button = form.querySelector("button");
    const activeDialog = form.closest("dialog");
    let inline = activeDialog ? form.querySelector("[data-cart-feedback]") : null;
    cartPending = true;
    button.setAttribute("aria-disabled", "true");
    let message;
    try {
      const response = await fetch(form.action, {
        method: "POST", headers: { "X-Mango-Fragment": "cart-add" }, body: new FormData(form),
      });
      if (!response.ok && response.status !== 409) throw new Error("Cart request failed");
      const result = await response.json();
      for (const badge of document.querySelectorAll("[data-cart-count]")) {
        badge.textContent = result.count;
        badge.hidden = result.count === 0;
      }
      message = result.message;
      if (response.ok && activeDialog?.open) {
        inline = null;
        activeDialog.close();
      }
    } catch {
      message = "The cart could not be updated. Please try again.";
    } finally {
      if (inline) {
        inline.textContent = message;
        inline.hidden = false;
      } else {
        toast.textContent = message;
        toast.hidden = false;
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => { toast.hidden = true; }, 4000);
      }
      announce(message);
      button.removeAttribute("aria-disabled");
      cartPending = false;
    }
  });

  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!form.matches("[data-helpful-form]")) return;
    event.preventDefault();
    if (form.dataset.pending) return;
    const button = form.querySelector("button");
    const count = form.querySelector("[data-helpful-count]");
    form.dataset.pending = "1";
    button.setAttribute("aria-disabled", "true");
    try {
      const response = await fetch(form.action, {
        method: "POST", headers: { "X-Mango-Fragment": "helpful" }, body: new FormData(form),
      });
      if (response.redirected) {
        window.location.assign(response.url);
        return;
      }
      if (!response.ok) throw new Error("Could not save your vote");
      const result = await response.json();
      count.textContent = result.count;
      form.elements.intent.value = result.marked ? "unmark" : "mark";
      button.setAttribute("aria-pressed", String(result.marked));
      announce(result.marked ? "Marked as helpful." : "Helpful vote removed.");
    } catch {
      announce("Your vote could not be saved. Please try again.");
    } finally {
      delete form.dataset.pending;
      button.removeAttribute("aria-disabled");
    }
  });
}

const compareToggle = document.querySelector("[data-compare-differences]");
if (compareToggle) {
  compareToggle.closest("[data-compare-controls]").hidden = false;
  const rows = [...document.querySelectorAll("[data-compare-row]")];
  const notice = document.querySelector("[data-compare-identical]");
  compareToggle.addEventListener("change", () => {
    for (const row of rows) {
      const values = [...row.querySelectorAll("td")].map((cell) => cell.textContent.replace(/\s+/g, " ").trim());
      row.hidden = compareToggle.checked && new Set(values).size === 1;
    }
    notice.hidden = !compareToggle.checked || rows.some((row) => !row.hidden);
  });
}

const progress = document.querySelector("[data-reading-progress]");
if (progress) {
  const article = document.querySelector("[data-reading-body]");
  let measuring = false;
  function updateProgress() {
    if (measuring) return;
    measuring = true;
    requestAnimationFrame(() => {
      const bounds = article.getBoundingClientRect();
      const visible = Math.min(bounds.height, Math.max(0, window.innerHeight - bounds.top));
      progress.value = bounds.height ? Math.round(100 * visible / bounds.height) : 0;
      measuring = false;
    });
  }
  progress.hidden = false;
  window.addEventListener("scroll", updateProgress, { passive: true });
  window.addEventListener("resize", updateProgress);
  updateProgress();
}

const shareCopy = document.querySelector("[data-copy-share]");
if (shareCopy && navigator.clipboard) {
  shareCopy.hidden = false;
  shareCopy.addEventListener("click", async () => {
    const shareLink = document.querySelector("[data-share-link]");
    try {
      await navigator.clipboard.writeText(shareLink.href);
      shareCopy.textContent = "Link copied";
      announce("Shopping list link copied.");
    } catch {
      announce("Could not copy automatically. Open the shared view to copy its address.");
    }
  });
}

const surprise = document.querySelector("[data-surprise-product]");
if (surprise) {
  const products = [...document.querySelectorAll("[data-discover-pool] [data-destination]")];
  let previous = -1;
  surprise.addEventListener("click", (event) => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const choices = products.filter((item, index) => index !== previous || products.length === 1);
    const next = choices[Math.floor(Math.random() * choices.length)];
    if (!next) return;
    previous = products.indexOf(next);
    surprise.href = next.dataset.destination;
    surprise.dataset.quickView = next.dataset.quickUrl;
  });
}
