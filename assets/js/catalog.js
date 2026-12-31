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
    const photoOnlyCheck = document.getElementById('catalog-photo-only');
    const photoOnlyWrap = document.getElementById('catalog-photo-only-wrap');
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

    // Build reusable SKU photo lightbox modal
    const lightbox = document.createElement('div');
    lightbox.className = 'sku-lightbox';
    lightbox.setAttribute('role', 'dialog');
    lightbox.setAttribute('aria-modal', 'true');
    lightbox.setAttribute('aria-label', 'SKU Product Photo Preview');
    lightbox.innerHTML = `
      <div class="sku-lightbox-card">
        <button type="button" class="sku-lightbox-close" aria-label="Close photo preview">&times;</button>
        <div class="sku-lightbox-stage"><img id="lb-main-img" src="" alt="" /></div>
        <div class="sku-lightbox-thumbs" id="lb-thumbs"></div>
        <div class="sku-lightbox-body">
          <div class="sku-lightbox-meta">
            <h3 id="lb-title"></h3>
            <p class="sku-lightbox-oe" id="lb-oe"></p>
            <p id="lb-app"></p>
          </div>
          <button type="button" class="btn btn-primary btn-sm" id="lb-quote-btn">+ Add to Quote</button>
        </div>
      </div>
    `;
    document.body.appendChild(lightbox);

    const lbMainImg = lightbox.querySelector('#lb-main-img');
    const lbThumbs = lightbox.querySelector('#lb-thumbs');
    const lbTitle = lightbox.querySelector('#lb-title');
    const lbOe = lightbox.querySelector('#lb-oe');
    const lbApp = lightbox.querySelector('#lb-app');
    const lbQuoteBtn = lightbox.querySelector('#lb-quote-btn');
    let activeLightboxItem = null;

    function closeLightbox() {
      lightbox.classList.remove('open');
      activeLightboxItem = null;
    }

    function openLightbox(item) {
      if (!item || !item.img) return;
      activeLightboxItem = item;
      const gallery = Array.isArray(item.imgs) && item.imgs.length
        ? item.imgs
        : [{ src: item.img, alt: item.alt || `${item.mt} ${item.item}` }];

      lbMainImg.src = gallery[0].src;
      lbMainImg.alt = gallery[0].alt || item.alt || item.mt;
      lbTitle.textContent = `${item.mt} — ${item.item} (${item.desc})`;
      lbOe.textContent = `OE Reference: ${item.oe}`;
      lbApp.textContent = `Vehicle Fitment: ${item.app}`;

      if (gallery.length > 1) {
        lbThumbs.style.display = 'flex';
        lbThumbs.innerHTML = gallery
          .map(
            (g, i) => `
              <button type="button" class="${i === 0 ? 'active' : ''}" data-lb-idx="${i}" aria-label="View angle ${i + 1}">
                <img src="${esc(g.src)}" alt="${esc(g.alt)}" loading="lazy" />
              </button>
            `
          )
          .join('');
      } else {
        lbThumbs.style.display = 'none';
        lbThumbs.innerHTML = '';
      }

      const added = isInQuote(item.mt, item.oe);
      lbQuoteBtn.style.display = '';
      lbQuoteBtn.textContent = added ? 'In Quote ✓' : '+ Add to Quote';
      lightbox.classList.add('open');
    }

    function openStaticLightbox(imgUrl, title, caption) {
      activeLightboxItem = null;
      lbMainImg.src = imgUrl;
      lbMainImg.alt = title || 'Product Showcase';
      lbTitle.textContent = title || '';
      lbOe.textContent = '';
      lbApp.textContent = caption || '';
      lbThumbs.style.display = 'none';
      lbThumbs.innerHTML = '';
      lbQuoteBtn.style.display = 'none';
      lightbox.classList.add('open');
    }

    lightbox.addEventListener('click', (e) => {
      if (e.target === lightbox || e.target.closest('.sku-lightbox-close')) {
        closeLightbox();
        return;
      }
      const thumbBtn = e.target.closest('[data-lb-idx]');
      if (thumbBtn && activeLightboxItem) {
        const gallery = activeLightboxItem.imgs || [];
        const idx = parseInt(thumbBtn.dataset.lbIdx, 10);
        if (gallery[idx]) {
          lbMainImg.src = gallery[idx].src;
          lbMainImg.alt = gallery[idx].alt || activeLightboxItem.alt || '';
          lbThumbs.querySelectorAll('button').forEach((b) => b.classList.remove('active'));
          thumbBtn.classList.add('active');
        }
      }
    });

    lbQuoteBtn.addEventListener('click', () => {
      if (activeLightboxItem && window.MTQuote) {
        window.MTQuote.add(activeLightboxItem);
        lbQuoteBtn.textContent = 'In Quote ✓';
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && lightbox.classList.contains('open')) closeLightbox();
    });

    // Wire static SEO photo gallery cards & brand hero showcase (组合图) to open the same lightbox
    document.addEventListener('click', (e) => {
      const staticBtn = e.target.closest('[data-lightbox-static]');
      if (staticBtn) {
        openStaticLightbox(
          staticBtn.dataset.lightboxStatic,
          staticBtn.dataset.lightboxTitle,
          staticBtn.dataset.lightboxCaption
        );
        return;
      }
      if (e.target.closest('a')) return;
      const seoCard = e.target.closest('[data-seo-mt]');
      if (!seoCard) return;
      const mt = seoCard.dataset.seoMt;
      const item = allItems.find((x) => x.mt === mt && x.img);
      if (item) openLightbox(item);
    });

    // Check initial ?q= from URL
    const params = new URLSearchParams(window.location.search);
    if (params.get('q') && searchInput) {
      searchInput.value = params.get('q');
    }

    function normalizeForSearch(str) {
      return String(str || '').toLowerCase().replace(/[\s\-_/.,]+/g, '');
    }

    function isInQuote(rowOrMt, oeArg) {
      const list = window.MTQuote ? window.MTQuote.get() : [];
      if (rowOrMt && typeof rowOrMt === 'object') {
        const r = rowOrMt;
        return list.some(
          (x) =>
            (x.mt || '') === (r.mt || '') &&
            (x.oe || '') === (r.oe || '') &&
            (Boolean(r.mt || r.oe) ||
              ((x.item || '') === (r.item || '') &&
                (x.desc || '') === (r.desc || '') &&
                (x.app || '') === (r.app || '')))
        );
      }
      return list.some((x) => (x.mt || '') === (rowOrMt || '') && (x.oe || '') === (oeArg || ''));
    }

    function populateFilters() {
      const photoCount = allItems.filter((x) => Boolean(x.img)).length;
      if (photoOnlyWrap) {
        photoOnlyWrap.style.display = photoCount > 0 ? 'inline-flex' : 'none';
        const lbl = photoOnlyWrap.querySelector('[data-photo-count]');
        if (lbl) lbl.textContent = `Real Photos (${photoCount})`;
      }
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
      const onlyPhotos = Boolean(photoOnlyCheck?.checked);

      filtered = allItems.filter((row) => {
        if (onlyPhotos && !row.img) return false;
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

      // Float SKUs with verified factory photos to the top when browsing unfiltered
      if (!rawQ && !onlyPhotos) {
        filtered.sort((a, b) => (b.img ? 1 : 0) - (a.img ? 1 : 0));
      }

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
        const colSpan = isGlobal ? 8 : 7;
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
          const added = isInQuote(row);
          const absIdx = start + idx;
          const imgCount = Array.isArray(row.imgs) ? row.imgs.length : row.img ? 1 : 0;
          const photoHtml = row.img
            ? `<button type="button" class="sku-thumb-btn" data-view-idx="${absIdx}" aria-label="View factory photo for ${esc(row.mt || row.oe)}">
                 <img class="sku-thumb-img" src="${esc(row.img)}" alt="${esc(row.alt || row.mt || row.oe)}" width="74" height="56" loading="lazy" decoding="async" />
                 ${imgCount > 1 ? `<span class="sku-angle-badge">+${imgCount - 1}</span>` : ''}
               </button>`
            : `<span class="sku-thumb-empty">Factory<br/>on file</span>`;
          const hasMt = Boolean(String(row.mt || '').trim());
          const hasOe = Boolean(String(row.oe || '').trim());
          const oeLabel = hasOe ? row.oe : 'On request';
          const partUrl = row.part_url || '';
          const mtCellHtml = hasMt
            ? `<td class="code-cell">${partUrl ? `<a class="sku-part-link" href="${esc(partUrl)}">${esc(row.mt)}</a>` : esc(row.mt)}</td>`
            : `<td class="code-cell"><button type="button" class="mt-on-request-btn" data-add-idx="${absIdx}" title="Add ${esc(hasOe ? 'OE ' + row.oe : row.app + ' ' + row.item)} to your RFQ quote list">On request &ndash; send RFQ</button></td>`;
          const oeCellHtml = partUrl
            ? `<td class="oe-cell"><a class="sku-oe-link" href="${esc(partUrl)}">${esc(oeLabel)}</a></td>`
            : `<td class="oe-cell">${esc(oeLabel)}</td>`;
          const quoteLabel = added ? 'In Quote ✓' : hasMt ? '+ Quote' : '+ Add to RFQ';
          return `
            <tr>
              <td class="sku-photo-cell">${photoHtml}</td>
              ${mtCellHtml}
              ${oeCellHtml}
              ${isGlobal ? `<td><a href="/products/${esc(row.slug)}/" style="font-weight:600;">${esc(row.brand)}</a></td>` : ''}
              <td>${esc(row.item)}</td>
              <td>${esc(row.desc)}</td>
              <td>${esc(row.app)}</td>
              <td>
                <button type="button" class="add-quote-btn ${added ? 'added' : ''}" data-add-idx="${absIdx}">
                  ${quoteLabel}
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
        const vals = [r.mt || 'On request', r.oe, r.brand, r.item, r.desc, r.app].map(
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
      if (window.MTTrack) {
        window.MTTrack('csv_download', {
          brand: brandName,
          row_count: filtered.length,
        });
      }
    }

    tbody.addEventListener('click', (e) => {
      const viewBtn = e.target.closest('[data-view-idx]');
      if (viewBtn) {
        const item = filtered[parseInt(viewBtn.dataset.viewIdx, 10)];
        if (item) openLightbox(item);
        return;
      }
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

    let searchTrackTimer = null;
    if (searchInput) {
      searchInput.addEventListener('input', () => {
        applyFilters();
        clearTimeout(searchTrackTimer);
        const q = searchInput.value.trim();
        if (q.length >= 2 && window.MTTrack) {
          searchTrackTimer = setTimeout(() => {
            window.MTTrack('catalog_search', {
              search_term: q.slice(0, 80),
              brand: brandName,
              result_count: filtered.length,
            });
          }, 800);
        }
      });
    }
    if (typeSelect) typeSelect.addEventListener('change', applyFilters);
    if (brandSelect) brandSelect.addEventListener('change', applyFilters);
    if (photoOnlyCheck) photoOnlyCheck.addEventListener('change', applyFilters);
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

    let catalogLoaded = false;
    function loadCatalog() {
      if (catalogLoaded) return;
      catalogLoaded = true;
      fetch(src)
        .then((r) => r.json())
        .then((data) => {
          allItems = Array.isArray(data) ? data : [];
          populateFilters();
          applyFilters();
        })
        .catch(() => {
          tbody.innerHTML =
            '<tr><td colspan="8" style="text-align:center; padding:28px;">Unable to load catalog data. Please refresh or contact sarah@controlarmcn.com / sarah@zjmingtu.com.</td></tr>';
        });
    }

    document.addEventListener('click', (e) => {
      const brandBtn = e.target.closest('[data-filter-brand]');
      if (!brandBtn || !brandSelect) return;
      const targetBrand = brandBtn.dataset.filterBrand || '';
      if (!catalogLoaded) {
        loadCatalog();
      }
      const applyTarget = () => {
        brandSelect.value = targetBrand;
        if (searchInput) searchInput.value = '';
        applyFilters();
        mount.scrollIntoView({ behavior: 'smooth', block: 'start' });
      };
      if (allItems.length) {
        applyTarget();
      } else {
        setTimeout(applyTarget, 250);
      }
    });

    const isEager = mount.dataset.eager === 'true';
    if (isGlobal && !isEager && !params.get('q') && 'IntersectionObserver' in window) {
      const io = new IntersectionObserver(
        (entries) => {
          if (entries.some((e) => e.isIntersecting)) {
            io.disconnect();
            loadCatalog();
          }
        },
        { rootMargin: '400px 0px' }
      );
      io.observe(mount);
      if (searchInput) searchInput.addEventListener('focus', loadCatalog, { once: true });
    } else {
      loadCatalog();
    }
  });
})();
