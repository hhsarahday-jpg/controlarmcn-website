/* ==========================================================================
   Zhejiang MingTu Auto Parts — Interactive OE / MT Catalog Table Engine
   ========================================================================== */
(function () {
  'use strict';

  function esc(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  document.addEventListener('DOMContentLoaded', () => {
    const mount = document.getElementById('mt-catalog-app');
    if (!mount) return;

    const src = mount.dataset.src;
    const isGlobal = mount.dataset.global === 'true';
    const brandName = mount.dataset.brand || 'All Brands';

    const searchInput = document.getElementById('catalog-search');
    const typeSelect = document.getElementById('catalog-type-filter');
    const brandSelect = document.getElementById('catalog-brand-filter');
    const pageSizeSelect = document.getElementById('catalog-page-size');
    const tbody = document.getElementById('catalog-tbody');
    const countLabel = document.getElementById('catalog-count');
    const paginationInfo = document.getElementById('catalog-page-info');
    const prevBtn = document.getElementById('catalog-prev');
    const nextBtn = document.getElementById('catalog-next');
    const exportBtn = document.getElementById('catalog-export-csv');

    let allItems = [];
    let filtered = [];
    let currentPage = 1;
    let pageSize = parseInt(pageSizeSelect?.value || '25', 10);

    // Check initial ?q= from URL
    const params = new URLSearchParams(window.location.search);
    if (params.get('q') && searchInput) {
      searchInput.value = params.get('q');
    }

    function normalizeForSearch(str) {
      return String(str || '').toLowerCase().replace(/[\s\-_/.,]+/g, '');
    }

    function isInQuote(mt, oe) {
      const list = window.MTQuote ? window.MTQuote.get() : [];
      return list.some((x) => x.mt === mt && x.oe === oe);
    }

    function populateFilters() {
      if (typeSelect) {
        const types = Array.from(
          new Set(allItems.map((x) => (x.item || '').trim()).filter(Boolean))
        ).sort();
        types.forEach((t) => {
          const opt = document.createElement('option');
          opt.value = t;
          opt.textContent = t;
          typeSelect.appendChild(opt);
        });
      }
      if (brandSelect && isGlobal) {
        const brands = Array.from(
          new Set(allItems.map((x) => (x.brand || '').trim()).filter(Boolean))
        ).sort();
        brands.forEach((b) => {
          const opt = document.createElement('option');
          opt.value = b;
          opt.textContent = b;
          brandSelect.appendChild(opt);
        });
      }
    }

    function applyFilters() {
      const rawQ = (searchInput?.value || '').trim().toLowerCase();
      const compactQ = normalizeForSearch(rawQ);
      const selectedType = typeSelect?.value || '';
      const selectedBrand = brandSelect?.value || '';

      filtered = allItems.filter((row) => {
        if (selectedType && row.item !== selectedType) return false;
        if (selectedBrand && row.brand !== selectedBrand) return false;
        if (!rawQ) return true;
        const hay = `${row.mt} ${row.oe} ${row.item} ${row.desc} ${row.app} ${row.brand}`.toLowerCase();
        if (hay.includes(rawQ)) return true;
        if (compactQ.length >= 3 && normalizeForSearch(row.oe + ' ' + row.mt).includes(compactQ)) {
          return true;
        }
        return false;
      });

      currentPage = 1;
      render();
    }

    function render() {
      const total = filtered.length;
      const totalPages = Math.max(1, Math.ceil(total / pageSize));
      if (currentPage > totalPages) currentPage = totalPages;

      const start = (currentPage - 1) * pageSize;
      const slice = filtered.slice(start, start + pageSize);

      if (countLabel) {
        countLabel.textContent = `Showing ${total.toLocaleString()} of ${allItems.length.toLocaleString()} SKUs`;
      }
      if (paginationInfo) {
        paginationInfo.textContent = total
          ? `Page ${currentPage} of ${totalPages} (${start + 1}–${Math.min(start + pageSize, total)})`
          : 'No matching parts found';
      }
      if (prevBtn) prevBtn.disabled = currentPage <= 1;
      if (nextBtn) nextBtn.disabled = currentPage >= totalPages;

      if (!slice.length) {
        const colSpan = isGlobal ? 7 : 6;
        tbody.innerHTML = `
          <tr>
            <td colspan="${colSpan}" style="text-align:center; padding:36px 16px; color:#596373;">
              No parts matched your search in our online table. We carry <strong>7,000+ SKUs</strong> covering control arms, stabilizer links, ball joints, tie rod ends, and bushings, and develop custom parts from samples in 30–45 days —
              <a href="/contact-us-now/" style="font-weight:600;">send us your OE number directly</a>.
            </td>
          </tr>
        `;
        return;
      }

      tbody.innerHTML = slice
        .map((row, idx) => {
          const added = isInQuote(row.mt, row.oe);
          const absIdx = start + idx;
          return `
            <tr>
              <td class="code-cell">${esc(row.mt)}</td>
              <td class="oe-cell">${esc(row.oe)}</td>
              ${isGlobal ? `<td><a href="/products/${esc(row.slug)}/" style="font-weight:600;">${esc(row.brand)}</a></td>` : ''}
              <td>${esc(row.item)}</td>
              <td>${esc(row.desc)}</td>
              <td>${esc(row.app)}</td>
              <td>
                <button type="button" class="add-quote-btn ${added ? 'added' : ''}" data-add-idx="${absIdx}">
                  ${added ? 'In Quote ✓' : '+ Quote'}
                </button>
              </td>
            </tr>
          `;
        })
        .join('');
    }

    function downloadCsv() {
      const headers = ['MT NO.', 'OE NO.', 'Brand', 'Item Name', 'Position / Description', 'Vehicle Application'];
      const lines = [headers.join(',')];
      filtered.forEach((r) => {
        const vals = [r.mt, r.oe, r.brand, r.item, r.desc, r.app].map(
          (v) => '"' + String(v || '').replace(/"/g, '""') + '"'
        );
        lines.push(vals.join(','));
      });
      const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `mingtu-${brandName.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-catalog.csv`;
      a.click();
      URL.revokeObjectURL(url);
    }

    tbody.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-add-idx]');
      if (!btn || !window.MTQuote) return;
      const item = filtered[parseInt(btn.dataset.addIdx, 10)];
      if (item) {
        window.MTQuote.add(item);
        btn.classList.add('added');
        btn.textContent = 'In Quote ✓';
      }
    });

    window.addEventListener('mt:quote-updated', () => {
      if (allItems.length) render();
    });

    if (searchInput) searchInput.addEventListener('input', applyFilters);
    if (typeSelect) typeSelect.addEventListener('change', applyFilters);
    if (brandSelect) brandSelect.addEventListener('change', applyFilters);
    if (pageSizeSelect) {
      pageSizeSelect.addEventListener('change', () => {
        pageSize = parseInt(pageSizeSelect.value, 10) || 25;
        currentPage = 1;
        render();
      });
    }
    if (prevBtn) {
      prevBtn.addEventListener('click', () => {
        if (currentPage > 1) {
          currentPage--;
          render();
          mount.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener('click', () => {
        currentPage++;
        render();
        mount.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    }
    if (exportBtn) exportBtn.addEventListener('click', downloadCsv);

    fetch(src)
      .then((r) => r.json())
      .then((data) => {
        allItems = Array.isArray(data) ? data : [];
        populateFilters();
        applyFilters();
      })
      .catch(() => {
        tbody.innerHTML =
          '<tr><td colspan="7" style="text-align:center; padding:28px;">Unable to load catalog data. Please refresh or contact sarah@zjmingtu.com.</td></tr>';
      });
  });
})();
