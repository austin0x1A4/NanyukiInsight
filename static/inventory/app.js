(() => {
  const state = {
    q: "",
    category: "",
    inStock: false,
    lowStock: false,
    outOfStock: false,
    ordering: "name",
    products: [],
    suggestItems: [],
    suggestIndex: -1,
    modal: null, // { mode: "sell"|"restock", product }
  };

  const els = {
    searchInput: document.getElementById("searchInput"),
    clearSearchBtn: document.getElementById("clearSearchBtn"),
    suggestDropdown: document.getElementById("suggestDropdown"),
    categoryChips: document.getElementById("categoryChips"),
    filterInStock: document.getElementById("filterInStock"),
    filterLowStock: document.getElementById("filterLowStock"),
    filterOutOfStock: document.getElementById("filterOutOfStock"),
    sortSelect: document.getElementById("sortSelect"),
    productGrid: document.getElementById("productGrid"),
    emptyState: document.getElementById("emptyState"),
    resultsTitle: document.getElementById("resultsTitle"),
    resultsCount: document.getElementById("resultsCount"),
    resetFiltersBtn: document.getElementById("resetFiltersBtn"),
    kpiTotalProducts: document.getElementById("kpiTotalProducts"),
    kpiLowStock: document.getElementById("kpiLowStock"),
    kpiOutOfStock: document.getElementById("kpiOutOfStock"),
    kpiTodayRevenue: document.getElementById("kpiTodayRevenue"),
    kpiTodayProfit: document.getElementById("kpiTodayProfit"),
    toggleLogsBtn: document.getElementById("toggleLogsBtn"),
    closeLogsBtn: document.getElementById("closeLogsBtn"),
    openScanBtn: document.getElementById("openScanBtn"),
    scanModal: document.getElementById("scanModal"),
    closeScanBtn: document.getElementById("closeScanBtn"),
    cancelScanBtn: document.getElementById("cancelScanBtn"),
    scanFileInput: document.getElementById("scanFileInput"),
    scanModeSelect: document.getElementById("scanModeSelect"),
    analyzeScanBtn: document.getElementById("analyzeScanBtn"),
    scanPreviewWrap: document.getElementById("scanPreviewWrap"),
    scanPreviewImg: document.getElementById("scanPreviewImg"),
    scanStatus: document.getElementById("scanStatus"),
    scanResultsWrap: document.getElementById("scanResultsWrap"),
    scanResultsBody: document.getElementById("scanResultsBody"),
    confirmScanBtn: document.getElementById("confirmScanBtn"),
    tabScanAI: document.getElementById("tabScanAI"),
    tabUnlabelled: document.getElementById("tabUnlabelled"),
    panelScanAI: document.getElementById("panelScanAI"),
    panelUnlabelled: document.getElementById("panelUnlabelled"),
    looseRestockForm: document.getElementById("looseRestockForm"),
    looseProductSelect: document.getElementById("looseProductSelect"),
    modeDirectBtn: document.getElementById("modeDirectBtn"),
    modeBreakBulkBtn: document.getElementById("modeBreakBulkBtn"),
    directFields: document.getElementById("directFields"),
    breakBulkFields: document.getElementById("breakBulkFields"),
    looseQtyInput: document.getElementById("looseQtyInput"),
    loosePresets: document.getElementById("loosePresets"),
    bulkPackCount: document.getElementById("bulkPackCount"),
    bulkPackSize: document.getElementById("bulkPackSize"),
    bulkTotalCost: document.getElementById("bulkTotalCost"),
    bulkPreview: document.getElementById("bulkPreview"),
    cancelLooseBtn: document.getElementById("cancelLooseBtn"),
    submitLooseBtn: document.getElementById("submitLooseBtn"),
    logsDrawer: document.getElementById("logsDrawer"),
    logsList: document.getElementById("logsList"),
    drawerBackdrop: document.getElementById("drawerBackdrop"),
    actionModal: document.getElementById("actionModal"),
    modalTitle: document.getElementById("modalTitle"),
    modalProductInfo: document.getElementById("modalProductInfo"),
    modalQtyLabel: document.getElementById("modalQtyLabel"),
    modalQtyInput: document.getElementById("modalQtyInput"),
    modalQuickQty: document.getElementById("modalQuickQty"),
    modalPriceField: document.getElementById("modalPriceField"),
    modalPriceInput: document.getElementById("modalPriceInput"),
    modalNoteInput: document.getElementById("modalNoteInput"),
    closeModalBtn: document.getElementById("closeModalBtn"),
    cancelModalBtn: document.getElementById("cancelModalBtn"),
    actionForm: document.getElementById("actionForm"),
    submitModalBtn: document.getElementById("submitModalBtn"),
    toast: document.getElementById("toast"),
  };

  function getCookie(name) {
    const match = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
    return match ? decodeURIComponent(match[2]) : "";
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtKES(value) {
    const num = Number(value || 0);
    return `KES ${num.toLocaleString("en-KE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function fmtQty(value) {
    const num = Number(value || 0);
    return Number.isInteger(num) ? String(num) : num.toFixed(3).replace(/\.?0+$/, "");
  }

  function showToast(msg, isError = false) {
    els.toast.textContent = msg;
    els.toast.classList.toggle("error", isError);
    els.toast.classList.remove("hidden");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => els.toast.classList.add("hidden"), 3000);
  }

  async function apiFetch(url, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (options.method && options.method !== "GET") {
      headers["X-CSRFToken"] = getCookie("csrftoken");
    }
    const res = await fetch(url, { ...options, headers });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || "Request failed. Please try again.");
    }
    return data;
  }

  const isStaff = Boolean(window.NGI_USER?.isStaff);

  async function loadSummary() {
    if (!isStaff || !els.kpiTotalProducts) return;
    try {
      const s = await apiFetch("/api/summary/");
      els.kpiTotalProducts.textContent = s.total_products;
      els.kpiLowStock.textContent = s.low_stock_count;
      els.kpiOutOfStock.textContent = s.out_of_stock_count;
      els.kpiTodayRevenue.textContent = fmtKES(s.today_revenue);
      els.kpiTodayProfit.textContent = fmtKES(s.today_profit);
    } catch (e) {
      console.error("Summary error:", e);
    }
  }

  async function loadCategories() {
    try {
      const cats = await apiFetch("/api/categories/");
      const html = [`<button class="chip active" data-category="">All Categories</button>`]
        .concat(
          cats.map(
            (c) => `<button class="chip" data-category="${escapeHtml(c.slug)}">${escapeHtml(c.name)}</button>`
          )
        )
        .join("");
      els.categoryChips.innerHTML = html;
    } catch (e) {
      console.error("Categories error:", e);
    }
  }

  async function loadProducts() {
    const params = new URLSearchParams();
    if (state.q) params.set("q", state.q);
    if (state.category) params.set("category", state.category);
    if (state.inStock) params.set("in_stock", "true");
    if (state.lowStock) params.set("low_stock", "true");
    if (state.outOfStock) params.set("out_of_stock", "true");
    if (state.ordering) params.set("ordering", state.ordering);

    try {
      const data = await apiFetch(`/api/products/?${params.toString()}`);
      state.products = data.results || data;
      renderProducts(state.products, data.count ?? state.products.length);
    } catch (e) {
      showToast(e.message, true);
    }
  }

  function statusLabel(status) {
    if (status === "in_stock") return "In Stock";
    if (status === "low_stock") return "Low Stock";
    return "Out of Stock";
  }

  function renderProducts(products, totalCount) {
    els.resultsTitle.textContent = state.q ? `Search results for "${state.q}"` : "All Inventory Items";
    els.resultsCount.textContent = `${totalCount} item${totalCount === 1 ? "" : "s"}`;

    if (!products.length) {
      els.productGrid.innerHTML = "";
      els.emptyState.classList.remove("hidden");
      return;
    }
    els.emptyState.classList.add("hidden");

    els.productGrid.innerHTML = products
      .map((p) => {
        const profit = Number(p.profit_per_unit);
        const profitClass = profit >= 0 ? "profit-pos" : "profit-neg";
        const out = Number(p.quantity) <= 0;
        const fracButtons = p.allow_fractional
          ? `
            <button class="btn btn-frac" data-quick-sell="${p.id}" data-qty="0.25" ${Number(p.quantity) < 0.25 ? "disabled" : ""}>-0.25</button>
            <button class="btn btn-frac" data-quick-sell="${p.id}" data-qty="0.5" ${Number(p.quantity) < 0.5 ? "disabled" : ""}>-0.5</button>
          `
          : "";
        return `
          <article class="product-card">
            <div class="card-top">
              <div>
                <div class="card-category">${escapeHtml(p.category_name)}</div>
                <h3 class="card-title">${escapeHtml(p.display_name)}</h3>
              </div>
              <span class="badge badge-${p.stock_status}">${statusLabel(p.stock_status)}</span>
            </div>

            <div class="price-row">
              ${isStaff ? `<div class="price-cell"><span>Buy</span><strong>${fmtKES(p.buying_price)}</strong></div>` : ""}
              <div class="price-cell">
                <span>${isStaff ? "Sell" : "Price"}</span>
                <strong>${fmtKES(p.selling_price)}</strong>
              </div>
              ${isStaff ? `<div class="price-cell"><span>Profit</span><strong class="${profitClass}">${fmtKES(p.profit_per_unit)} (${p.profit_margin_pct}%)</strong></div>` : ""}
            </div>

            <div class="stock-row">
              <span class="stock-qty">${fmtQty(p.quantity)} ${escapeHtml(p.unit)} left</span>
              ${p.allow_fractional ? `<span class="loose-tag">Loose / Fractional</span>` : ""}
            </div>

            ${isStaff ? `<div class="card-actions">
              <button class="btn btn-sell" data-quick-sell="${p.id}" data-qty="1" ${Number(p.quantity) < 1 ? "disabled" : ""}>-1 Sale</button>
              ${fracButtons}
              <button class="btn btn-restock" data-open-sell="${p.id}" ${out ? "disabled" : ""}>Custom</button>
              <button class="btn btn-restock" data-open-restock="${p.id}">+ Restock</button>
            </div>` : ""}
          </article>
        `;
      })
      .join("");
  }

  async function loadSuggestions(query) {
    if (!query) {
      els.suggestDropdown.classList.add("hidden");
      state.suggestItems = [];
      return;
    }
    try {
      const items = await apiFetch(`/api/products/suggest/?q=${encodeURIComponent(query)}`);
      state.suggestItems = items;
      state.suggestIndex = -1;
      if (!items.length) {
        els.suggestDropdown.innerHTML = `<div class="suggest-item"><span class="suggest-meta">No matches found for "${escapeHtml(query)}"</span></div>`;
        els.suggestDropdown.classList.remove("hidden");
        return;
      }
      els.suggestDropdown.innerHTML = items
        .map(
          (item, i) => `
            <div class="suggest-item" data-suggest-idx="${i}" role="option">
              <div class="suggest-main">
                <div class="suggest-name">${escapeHtml(item.display_name)}</div>
                <div class="suggest-meta">${escapeHtml(item.category_name)} &middot; ${fmtQty(item.quantity)} ${escapeHtml(item.unit)} in stock</div>
              </div>
              <div class="suggest-actions">
                <span class="suggest-price">${fmtKES(item.selling_price)}</span>
                ${isStaff ? `<button class="btn btn-sell" type="button" data-quick-sell="${item.id}" data-qty="1" ${Number(item.quantity) < 1 ? "disabled" : ""}>-1</button>` : ""}
              </div>
            </div>
          `
        )
        .join("");
      els.suggestDropdown.classList.remove("hidden");
    } catch (e) {
      console.error("Suggest error:", e);
    }
  }

  async function performQuickSale(productId, qty) {
    try {
      const res = await apiFetch(`/api/products/${productId}/sell/`, {
        method: "POST",
        body: JSON.stringify({ quantity: qty }),
      });
      showToast(`Sold ${qty} ${res.product.unit} of ${res.product.display_name} (${fmtKES(res.sale_total)})`);
      await Promise.all([loadProducts(), loadSummary()]);
      if (state.q) loadSuggestions(state.q);
    } catch (e) {
      showToast(e.message, true);
    }
  }

  function openModal(mode, product) {
    state.modal = { mode, product };
    const isSell = mode === "sell";
    els.modalTitle.textContent = isSell ? "Record Custom Sale" : "Restock Product";
    els.modalProductInfo.textContent = `${product.display_name} — Current stock: ${fmtQty(product.quantity)} ${product.unit} · Sell price: ${fmtKES(product.selling_price)}`;
    els.modalQtyLabel.textContent = isSell
      ? `Quantity to sell (${product.unit})`
      : `Quantity received (${product.unit})`;
    els.modalQtyInput.step = product.allow_fractional ? "0.001" : "1";
    els.modalQtyInput.min = product.allow_fractional ? "0.001" : "1";
    els.modalQtyInput.value = isSell ? (product.allow_fractional ? "0.5" : "1") : "10";
    els.modalPriceField.classList.toggle("hidden", isSell);
    els.modalPriceInput.value = "";
    els.modalNoteInput.value = "";
    els.submitModalBtn.textContent = isSell ? "Record Sale" : "Add Stock";

    const presets = isSell
      ? product.allow_fractional
        ? [0.25, 0.5, 1, 2]
        : [1, 2, 3, 5]
      : [5, 10, 20, 50];
    els.modalQuickQty.innerHTML = presets
      .map((val) => `<button type="button" class="chip" data-preset-qty="${val}">${val} ${escapeHtml(product.unit)}</button>`)
      .join("");

    els.actionModal.classList.remove("hidden");
    els.modalQtyInput.focus();
  }

  function closeModal() {
    els.actionModal.classList.add("hidden");
    state.modal = null;
  }

  async function loadLogs() {
    try {
      const data = await apiFetch("/api/stock-logs/");
      const logs = data.results || data;
      if (!logs.length) {
        els.logsList.innerHTML = `<p class="muted">No stock activity recorded yet.</p>`;
        return;
      }
      els.logsList.innerHTML = logs
        .map((l) => {
          const chg = Number(l.change_amount);
          const sign = chg > 0 ? "+" : "";
          const cls = chg > 0 ? "chg-pos" : "chg-neg";
          const dt = new Date(l.created_at).toLocaleString("en-KE");
          return `
            <div class="log-item">
              <div class="log-top">
                <span>${escapeHtml(l.product_name)}</span>
                <span class="${cls}">${sign}${fmtQty(l.change_amount)} ${escapeHtml(l.product_unit)}</span>
              </div>
              <div class="log-meta">${escapeHtml(l.reason_display)}${l.unit_price ? ` · ${fmtKES(l.unit_price)}` : ""} · ${dt}</div>
              ${l.note ? `<div class="log-meta">${escapeHtml(l.note)}</div>` : ""}
            </div>
          `;
        })
        .join("");
    } catch (e) {
      els.logsList.innerHTML = `<p class="muted">Failed to load activity log.</p>`;
    }
  }

  function debounce(fn, delay) {
    let t;
    return (...args) => {
      clearTimeout(t);
      t = setTimeout(() => fn(...args), delay);
    };
  }

  const handleSearch = debounce((val) => {
    state.q = val.trim();
    els.clearSearchBtn.classList.toggle("hidden", !state.q);
    loadSuggestions(state.q);
    loadProducts();
  }, 180);

  // Event Listeners
  els.searchInput.addEventListener("input", (e) => handleSearch(e.target.value));
  els.searchInput.addEventListener("keydown", (e) => {
    if (els.suggestDropdown.classList.contains("hidden") || !state.suggestItems.length) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      state.suggestIndex = (state.suggestIndex + 1) % state.suggestItems.length;
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      state.suggestIndex = (state.suggestIndex - 1 + state.suggestItems.length) % state.suggestItems.length;
    } else if (e.key === "Enter" && state.suggestIndex >= 0) {
      e.preventDefault();
      const item = state.suggestItems[state.suggestIndex];
      els.searchInput.value = item.name;
      state.q = item.name;
      els.suggestDropdown.classList.add("hidden");
      loadProducts();
      return;
    } else if (e.key === "Escape") {
      els.suggestDropdown.classList.add("hidden");
      return;
    } else {
      return;
    }
    els.suggestDropdown.querySelectorAll(".suggest-item").forEach((el, idx) => {
      el.classList.toggle("active", idx === state.suggestIndex);
    });
  });

  els.clearSearchBtn.addEventListener("click", () => {
    els.searchInput.value = "";
    state.q = "";
    els.clearSearchBtn.classList.add("hidden");
    els.suggestDropdown.classList.add("hidden");
    loadProducts();
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-wrap")) {
      els.suggestDropdown.classList.add("hidden");
    }
  });

  els.suggestDropdown.addEventListener("click", (e) => {
    const sellBtn = e.target.closest("[data-quick-sell]");
    if (sellBtn) {
      e.stopPropagation();
      performQuickSale(sellBtn.dataset.quickSell, sellBtn.dataset.qty);
      return;
    }
    const row = e.target.closest("[data-suggest-idx]");
    if (row) {
      const item = state.suggestItems[Number(row.dataset.suggestIdx)];
      els.searchInput.value = item.name;
      state.q = item.name;
      els.clearSearchBtn.classList.remove("hidden");
      els.suggestDropdown.classList.add("hidden");
      loadProducts();
    }
  });

  els.categoryChips.addEventListener("click", (e) => {
    const chip = e.target.closest("[data-category]");
    if (!chip) return;
    state.category = chip.dataset.category;
    els.categoryChips.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    chip.classList.add("active");
    loadProducts();
  });

  function toggleStatusFilter(key, btn) {
    state[key] = !state[key];
    btn.classList.toggle("active", state[key]);
    loadProducts();
  }
  els.filterInStock.addEventListener("click", () => toggleStatusFilter("inStock", els.filterInStock));
  els.filterLowStock.addEventListener("click", () => toggleStatusFilter("lowStock", els.filterLowStock));
  els.filterOutOfStock.addEventListener("click", () => toggleStatusFilter("outOfStock", els.filterOutOfStock));

  els.sortSelect.addEventListener("change", (e) => {
    state.ordering = e.target.value;
    loadProducts();
  });

  els.resetFiltersBtn.addEventListener("click", () => {
    state.q = "";
    state.category = "";
    state.inStock = false;
    state.lowStock = false;
    state.outOfStock = false;
    els.searchInput.value = "";
    els.clearSearchBtn.classList.add("hidden");
    els.filterInStock.classList.remove("active");
    els.filterLowStock.classList.remove("active");
    els.filterOutOfStock.classList.remove("active");
    els.categoryChips.querySelectorAll(".chip").forEach((c, i) => c.classList.toggle("active", i === 0));
    loadProducts();
  });

  els.productGrid.addEventListener("click", (e) => {
    const sellBtn = e.target.closest("[data-quick-sell]");
    if (sellBtn) {
      performQuickSale(sellBtn.dataset.quickSell, sellBtn.dataset.qty);
      return;
    }
    const openSell = e.target.closest("[data-open-sell]");
    if (openSell) {
      const p = state.products.find((x) => String(x.id) === openSell.dataset.openSell);
      if (p) openModal("sell", p);
      return;
    }
    const openRestock = e.target.closest("[data-open-restock]");
    if (openRestock) {
      const p = state.products.find((x) => String(x.id) === openRestock.dataset.openRestock);
      if (p) openModal("restock", p);
    }
  });

  els.modalQuickQty.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-preset-qty]");
    if (btn) els.modalQtyInput.value = btn.dataset.presetQty;
  });

  els.closeModalBtn.addEventListener("click", closeModal);
  els.cancelModalBtn.addEventListener("click", closeModal);

  els.actionForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.modal) return;
    const { mode, product } = state.modal;
    const qty = els.modalQtyInput.value;
    const note = els.modalNoteInput.value.trim();

    try {
      if (mode === "sell") {
        const res = await apiFetch(`/api/products/${product.id}/sell/`, {
          method: "POST",
          body: JSON.stringify({ quantity: qty, note }),
        });
        showToast(`Sold ${qty} ${product.unit} of ${product.display_name} (${fmtKES(res.sale_total)})`);
      } else {
        const payload = { quantity: qty, note };
        if (els.modalPriceInput.value !== "") {
          payload.buying_price = els.modalPriceInput.value;
        }
        await apiFetch(`/api/products/${product.id}/restock/`, {
          method: "POST",
          body: JSON.stringify(payload),
        });
        showToast(`Restocked +${qty} ${product.unit} of ${product.display_name}`);
      }
      closeModal();
      await Promise.all([loadProducts(), loadSummary()]);
    } catch (err) {
      showToast(err.message, true);
    }
  });

  function openLogs() {
    loadLogs();
    els.logsDrawer.classList.remove("hidden");
    els.drawerBackdrop.classList.remove("hidden");
  }
  function closeLogs() {
    els.logsDrawer.classList.add("hidden");
    els.drawerBackdrop.classList.add("hidden");
  }
  if (els.toggleLogsBtn) {
    els.toggleLogsBtn.addEventListener("click", openLogs);
  }
  els.closeLogsBtn.addEventListener("click", closeLogs);
  els.drawerBackdrop.addEventListener("click", closeLogs);

  // Scan Stock (Gemini Vision)
  function openScanModal() {
    els.scanModal.classList.remove("hidden");
  }
  function closeScanModal() {
    els.scanModal.classList.add("hidden");
  }
  if (els.openScanBtn) {
    els.openScanBtn.addEventListener("click", openScanModal);
  }
  els.closeScanBtn.addEventListener("click", closeScanModal);
  els.cancelScanBtn.addEventListener("click", closeScanModal);
  if (els.cancelLooseBtn) {
    els.cancelLooseBtn.addEventListener("click", closeScanModal);
  }

  // Tabs inside Scan modal
  let looseMode = "direct"; // "direct" | "bulk"
  let looseProducts = [];

  async function loadLooseProducts() {
    try {
      const data = await apiFetch("/api/products/?allow_fractional=true");
      looseProducts = data.results || data;
      if (!looseProducts.length) {
        els.looseProductSelect.innerHTML = `<option value="">No loose/fractional products yet</option>`;
        return;
      }
      els.looseProductSelect.innerHTML = looseProducts
        .map(
          (p) => `<option value="${p.id}" data-unit="${escapeHtml(p.unit)}">${escapeHtml(p.display_name)} (${fmtQty(p.quantity)} ${escapeHtml(p.unit)} left)</option>`
        )
        .join("");
      updateBulkPreview();
    } catch (e) {
      els.looseProductSelect.innerHTML = `<option value="">Failed to load loose items</option>`;
    }
  }

  function switchScanTab(tab) {
    const isAI = tab === "ai";
    els.tabScanAI.classList.toggle("active", isAI);
    els.tabScanAI.setAttribute("aria-selected", String(isAI));
    els.tabUnlabelled.classList.toggle("active", !isAI);
    els.tabUnlabelled.setAttribute("aria-selected", String(!isAI));
    els.panelScanAI.classList.toggle("hidden", !isAI);
    els.panelUnlabelled.classList.toggle("hidden", isAI);
    if (!isAI && !looseProducts.length) {
      loadLooseProducts();
    }
  }

  function updateBulkPreview() {
    const selected = looseProducts.find((p) => String(p.id) === els.looseProductSelect.value);
    const unit = selected ? selected.unit : "units";
    if (looseMode === "direct") {
      const qty = Number(els.looseQtyInput.value || 0);
      if (qty > 0) {
        els.bulkPreview.textContent = `Will add +${fmtQty(qty)} ${unit} to ${selected ? selected.display_name : "selected item"}.`;
        els.bulkPreview.classList.remove("hidden");
      } else {
        els.bulkPreview.classList.add("hidden");
      }
      return;
    }
    const packs = Number(els.bulkPackCount.value || 0);
    const size = Number(els.bulkPackSize.value || 0);
    const totalQty = packs * size;
    const totalCost = Number(els.bulkTotalCost.value || 0);
    if (totalQty > 0) {
      let msg = `Will add +${fmtQty(totalQty)} ${unit} (${packs} × ${fmtQty(size)} ${unit})`;
      if (totalCost > 0 && window.NGI_USER?.isSuperuser) {
        msg += ` · New buy price: ${fmtKES(totalCost / totalQty)}/${unit}`;
      }
      els.bulkPreview.textContent = msg;
      els.bulkPreview.classList.remove("hidden");
    } else {
      els.bulkPreview.classList.add("hidden");
    }
  }

  els.tabScanAI.addEventListener("click", () => switchScanTab("ai"));
  els.tabUnlabelled.addEventListener("click", () => switchScanTab("loose"));

  els.modeDirectBtn.addEventListener("click", () => {
    looseMode = "direct";
    els.modeDirectBtn.classList.add("active");
    els.modeBreakBulkBtn.classList.remove("active");
    els.directFields.classList.remove("hidden");
    els.breakBulkFields.classList.add("hidden");
    updateBulkPreview();
  });

  els.modeBreakBulkBtn.addEventListener("click", () => {
    looseMode = "bulk";
    els.modeBreakBulkBtn.classList.add("active");
    els.modeDirectBtn.classList.remove("active");
    els.directFields.classList.add("hidden");
    els.breakBulkFields.classList.remove("hidden");
    updateBulkPreview();
  });

  els.loosePresets.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-loose-qty]");
    if (btn) {
      els.looseQtyInput.value = btn.dataset.looseQty;
      updateBulkPreview();
    }
  });

  [els.looseProductSelect, els.looseQtyInput, els.bulkPackCount, els.bulkPackSize, els.bulkTotalCost].forEach(
    (el) => el.addEventListener("input", updateBulkPreview)
  );

  els.looseRestockForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const productId = els.looseProductSelect.value;
    if (!productId) {
      showToast("Please select a loose/unlabelled product.", true);
      return;
    }

    let qty = 0;
    let note = "Unlabelled / loose stock restock";
    const payload = {};

    if (looseMode === "direct") {
      qty = Number(els.looseQtyInput.value || 0);
    } else {
      const packs = Number(els.bulkPackCount.value || 0);
      const size = Number(els.bulkPackSize.value || 0);
      qty = packs * size;
      note = `Break bulk: ${packs} × ${size} pack`;
      const totalCost = Number(els.bulkTotalCost.value || 0);
      if (totalCost > 0 && qty > 0 && window.NGI_USER?.isSuperuser) {
        payload.buying_price = (totalCost / qty).toFixed(2);
      }
    }

    if (qty <= 0) {
      showToast("Quantity must be greater than zero.", true);
      return;
    }
    payload.quantity = String(qty);
    payload.note = note;

    els.submitLooseBtn.disabled = true;
    try {
      const res = await apiFetch(`/api/products/${productId}/restock/`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      showToast(`Added +${fmtQty(qty)} ${res.product.unit} to ${res.product.display_name}`);
      looseProducts = [];
      closeScanModal();
      await Promise.all([loadProducts(), loadSummary()]);
    } catch (err) {
      showToast(err.message, true);
    } finally {
      els.submitLooseBtn.disabled = false;
    }
  });

  // Auto-open Scan modal if navigated from Django Admin (?scan=1)
  if (window.NGI_USER?.isStaff && new URLSearchParams(window.location.search).get("scan") === "1") {
    openScanModal();
  }

  els.scanFileInput.addEventListener("change", () => {
    const file = els.scanFileInput.files[0];
    if (!file) {
      els.scanPreviewWrap.classList.add("hidden");
      return;
    }
    const reader = new FileReader();
    reader.onload = (ev) => {
      els.scanPreviewImg.src = ev.target.result;
      els.scanPreviewWrap.classList.remove("hidden");
    };
    reader.readAsDataURL(file);
  });

  els.analyzeScanBtn.addEventListener("click", async () => {
    const file = els.scanFileInput.files[0];
    if (!file) {
      showToast("Please select or capture an image first.", true);
      return;
    }
    els.analyzeScanBtn.disabled = true;
    els.scanStatus.textContent = "Analyzing image with Gemini Vision AI...";
    els.scanStatus.classList.remove("hidden");
    els.scanResultsWrap.classList.add("hidden");
    els.confirmScanBtn.classList.add("hidden");

    const formData = new FormData();
    formData.append("image", file);
    formData.append("mode", els.scanModeSelect.value);

    try {
      const res = await fetch("/api/products/scan-extract/", {
        method: "POST",
        headers: { "X-CSRFToken": getCookie("csrftoken") },
        body: formData,
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        if (res.status === 403 || res.status === 401) {
          throw new Error("Admin login required. Sign in at /admin/ first.");
        }
        throw new Error(data.detail || "Scan failed. Please try again.");
      }

      const items = data.items || [];
      if (!items.length) {
        els.scanStatus.textContent = "No readable products found in this image.";
        return;
      }

      els.scanStatus.textContent = `Detected ${items.length} item(s) (${data.source_type === "delivery_note" ? "Delivery Note" : "Product Label"}). Review and confirm below:`;

      const optionsHtml = [`<option value="">-- Select Product --</option>`]
        .concat(
          state.products.map(
            (p) => `<option value="${p.id}">${escapeHtml(p.display_name)} (${fmtQty(p.quantity)} ${escapeHtml(p.unit)})</option>`
          )
        )
        .join("");

      els.scanResultsBody.innerHTML = items
        .map((it, idx) => {
          const conf = Number(it.confidence || 0);
          const confCls = conf >= 80 ? "badge-in_stock" : conf >= 50 ? "badge-low_stock" : "badge-out_of_stock";
          const checked = it.matched_product_id && conf >= 50 ? "checked" : "";
          const selectedOpts = optionsHtml.replace(
            `value="${it.matched_product_id}"`,
            `value="${it.matched_product_id}" selected`
          );
          return `
            <tr data-scan-row="${idx}">
              <td><input type="checkbox" class="scan-chk" ${checked} /></td>
              <td>
                <strong>${escapeHtml(it.brand ? it.brand + " " : "")}${escapeHtml(it.raw_name)}</strong>
                ${it.size_label ? `<div class="muted">${escapeHtml(it.size_label)}</div>` : ""}
              </td>
              <td><select class="scan-product-select">${selectedOpts}</select></td>
              <td><span class="badge ${confCls}">${conf}%</span></td>
              <td><input type="number" class="scan-qty-input" min="0.001" step="0.001" value="${escapeHtml(it.quantity)}" /></td>
              <td><input type="number" class="scan-price-input" min="0" step="0.01" placeholder="${window.NGI_USER?.isSuperuser ? "Keep" : "Superuser only"}" value="${window.NGI_USER?.isSuperuser ? escapeHtml(it.unit_price || "") : ""}" ${window.NGI_USER?.isSuperuser ? "" : "disabled"} /></td>
            </tr>
          `;
        })
        .join("");

      els.scanResultsWrap.classList.remove("hidden");
      els.confirmScanBtn.classList.remove("hidden");
    } catch (err) {
      els.scanStatus.textContent = err.message;
      showToast(err.message, true);
    } finally {
      els.analyzeScanBtn.disabled = false;
    }
  });

  els.confirmScanBtn.addEventListener("click", async () => {
    const rows = Array.from(els.scanResultsBody.querySelectorAll("tr"));
    const payloadItems = [];
    for (const row of rows) {
      if (!row.querySelector(".scan-chk").checked) continue;
      const productId = row.querySelector(".scan-product-select").value;
      const qty = row.querySelector(".scan-qty-input").value;
      const price = row.querySelector(".scan-price-input").value;
      if (!productId || !qty || Number(qty) <= 0) continue;
      payloadItems.push({
        product_id: Number(productId),
        quantity: qty,
        buying_price: price || null,
        note: "Added via Gemini Vision stock scan",
      });
    }

    if (!payloadItems.length) {
      showToast("Select at least one matched product with a valid quantity.", true);
      return;
    }

    els.confirmScanBtn.disabled = true;
    try {
      const res = await apiFetch("/api/products/scan-confirm/", {
        method: "POST",
        body: JSON.stringify({ items: payloadItems }),
      });
      showToast(`Added stock for ${res.updated_count} product(s)!`);
      closeScanModal();
      await Promise.all([loadProducts(), loadSummary()]);
    } catch (err) {
      showToast(err.message, true);
    } finally {
      els.confirmScanBtn.disabled = false;
    }
  });

  // Init
  loadCategories();
  loadSummary();
  loadProducts();
})();
