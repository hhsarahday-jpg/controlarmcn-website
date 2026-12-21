/* ==========================================================================
   Zhejiang MingTu Auto Parts — Global UI & RFQ Quote Cart
   ========================================================================== */
(function () {
  'use strict';

  const STORAGE_KEY = 'mt_rfq_quote_list_v1';
  const EMAIL_TO = 'sarah@zjmingtu.com';
  const WHATSAPP_NUM = '8613587992001';

  function getQuoteList() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch (_) {
      return [];
    }
  }

  function saveQuoteList(list) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
    } catch (_) {}
    updateQuoteUI();
    window.dispatchEvent(new CustomEvent('mt:quote-updated', { detail: list }));
  }

  function addToQuote(item) {
    const list = getQuoteList();
    const exists = list.find((x) => x.mt === item.mt && x.oe === item.oe);
    if (!exists) {
      list.push({
        mt: item.mt || '',
        oe: item.oe || '',
        item: item.item || 'Suspension Part',
        app: item.app || '',
        brand: item.brand || '',
        qty: 50,
      });
      saveQuoteList(list);
    }
    return list;
  }

  function removeFromQuote(index) {
    const list = getQuoteList();
    list.splice(index, 1);
    saveQuoteList(list);
  }

  function updateQty(index, qty) {
    const list = getQuoteList();
    if (list[index]) {
      list[index].qty = Math.max(1, parseInt(qty, 10) || 1);
      saveQuoteList(list);
    }
  }

  function clearQuote() {
    saveQuoteList([]);
  }

  function formatQuoteText(list) {
    if (!list.length) return '';
    return list
      .map(
        (x, i) =>
          `${i + 1}. MT No: ${x.mt || 'N/A'} | OE: ${x.oe || 'N/A'} | ${x.item} | App: ${x.app || x.brand} | Est. Qty: ${x.qty} pcs`
      )
      .join('\n');
  }

  function escapeHtml(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function updateQuoteUI() {
    const list = getQuoteList();
    document.querySelectorAll('[data-quote-count]').forEach((el) => {
      el.textContent = String(list.length);
    });

    const body = document.getElementById('quote-drawer-items');
    if (body) {
      if (!list.length) {
        body.innerHTML = `
          <div style="text-align:center; padding:40px 16px; color:#596373;">
            <p style="font-weight:600; color:#14171D; margin-bottom:8px;">Your RFQ list is empty</p>
            <p style="font-size:14px;">Browse our <a href="/products/">online SKU catalog</a> and click <strong>+ Quote</strong> on any part to build an instant inquiry list.</p>
          </div>
        `;
      } else {
        body.innerHTML = list
          .map(
            (x, idx) => `
          <div class="quote-item">
            <div style="flex:1; min-width:0;">
              <div class="code-cell">${escapeHtml(x.mt || 'Custom Part')}</div>
              <div class="quote-item-meta" style="font-family:var(--font-mono); font-size:11.5px; margin:2px 0;">OE: ${escapeHtml(x.oe)}</div>
              <div class="quote-item-meta">${escapeHtml(x.item)} — ${escapeHtml(x.app || x.brand)}</div>
              <div style="margin-top:8px; display:flex; align-items:center; gap:8px;">
                <label style="font-size:12px; color:#596373;">Qty:</label>
                <input type="number" min="1" value="${x.qty}" data-qty-idx="${idx}" class="input" style="width:86px; padding:4px 8px; font-size:13px;" aria-label="Estimated quantity" />
                <span style="font-size:12px; color:#7B8596;">pcs</span>
              </div>
            </div>
            <button type="button" class="quote-remove" data-remove-idx="${idx}" aria-label="Remove item">&times;</button>
          </div>
        `
          )
          .join('');
      }
    }

    // Update drawer action buttons
    const mailBtn = document.getElementById('drawer-email-rfq');
    const waBtn = document.getElementById('drawer-wa-rfq');
    const summaryText = formatQuoteText(list);
    if (mailBtn) {
      const subject = encodeURIComponent(`RFQ Inquiry (${list.length} Parts) - controlarmcn.com`);
      const bodyText = encodeURIComponent(
        `Hello Sarah / Zhejiang MingTu Team,\n\nPlease quote FOB pricing, MOQ, and lead time for the following suspension parts:\n\n${summaryText || '[Please enter part numbers]'}\n\nCompany Name:\nDestination Country/Port:\nNotes:`
      );
      mailBtn.href = `mailto:${EMAIL_TO}?subject=${subject}&body=${bodyText}`;
    }
    if (waBtn) {
      const waText = encodeURIComponent(
        `Hello MingTu Team, I would like a quote for:\n${summaryText || 'Suspension Control Arms'}`
      );
      waBtn.href = `https://wa.me/${WHATSAPP_NUM}?text=${waText}`;
    }

    // Sync contact page textarea if present
    const rfqPartsField = document.getElementById('rfq-parts');
    if (rfqPartsField && !rfqPartsField.dataset.userEdited && summaryText) {
      rfqPartsField.value = summaryText;
    }
  }

  function openDrawer() {
    const drawer = document.getElementById('quote-drawer');
    const backdrop = document.getElementById('quote-drawer-backdrop');
    if (drawer && backdrop) {
      drawer.classList.add('open');
      backdrop.classList.add('open');
      document.body.style.overflow = 'hidden';
    }
  }

  function closeDrawer() {
    const drawer = document.getElementById('quote-drawer');
    const backdrop = document.getElementById('quote-drawer-backdrop');
    if (drawer && backdrop) {
      drawer.classList.remove('open');
      backdrop.classList.remove('open');
      document.body.style.overflow = '';
    }
  }

  window.MTQuote = {
    get: getQuoteList,
    add: addToQuote,
    remove: removeFromQuote,
    clear: clearQuote,
    open: openDrawer,
    close: closeDrawer,
  };

  document.addEventListener('DOMContentLoaded', () => {
    updateQuoteUI();

    // Mobile nav toggle
    const menuBtn = document.getElementById('mobile-menu-toggle');
    const mobileNav = document.getElementById('mobile-nav');
    if (menuBtn && mobileNav) {
      menuBtn.addEventListener('click', () => {
        const open = mobileNav.classList.toggle('open');
        menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
    }

    // Quote drawer open/close
    document.querySelectorAll('[data-open-quote]').forEach((btn) => {
      btn.addEventListener('click', openDrawer);
    });
    const closeBtn = document.getElementById('quote-drawer-close');
    const backdrop = document.getElementById('quote-drawer-backdrop');
    const clearBtn = document.getElementById('quote-drawer-clear');
    if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
    if (backdrop) backdrop.addEventListener('click', closeDrawer);
    if (clearBtn) clearBtn.addEventListener('click', clearQuote);

    // Delegated qty & remove handlers inside drawer
    const drawerBody = document.getElementById('quote-drawer-items');
    if (drawerBody) {
      drawerBody.addEventListener('click', (e) => {
        const rm = e.target.closest('[data-remove-idx]');
        if (rm) removeFromQuote(parseInt(rm.dataset.removeIdx, 10));
      });
      drawerBody.addEventListener('change', (e) => {
        const inp = e.target.closest('[data-qty-idx]');
        if (inp) updateQty(parseInt(inp.dataset.qtyIdx, 10), inp.value);
      });
    }

    // Hero search form
    const heroForm = document.getElementById('hero-oe-search-form');
    if (heroForm) {
      heroForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const q = (document.getElementById('hero-oe-search-input')?.value || '').trim();
        window.location.href = q ? `/products/?q=${encodeURIComponent(q)}` : '/products/';
      });
      document.querySelectorAll('[data-sample-q]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const q = btn.dataset.sampleQ;
          window.location.href = `/products/?q=${encodeURIComponent(q)}`;
        });
      });
    }

    // Contact page RFQ form
    const contactForm = document.getElementById('mt-rfq-form');
    if (contactForm) {
      const partsField = document.getElementById('rfq-parts');
      if (partsField) {
        partsField.addEventListener('input', () => {
          partsField.dataset.userEdited = '1';
        });
      }

      function buildRfqMessage() {
        const name = (document.getElementById('rfq-name')?.value || '').trim();
        const company = (document.getElementById('rfq-company')?.value || '').trim();
        const email = (document.getElementById('rfq-email')?.value || '').trim();
        const phone = (document.getElementById('rfq-phone')?.value || '').trim();
        const country = (document.getElementById('rfq-country')?.value || '').trim();
        const incoterm = (document.getElementById('rfq-incoterm')?.value || 'FOB').trim();
        const parts = (document.getElementById('rfq-parts')?.value || '').trim();
        return [
          `Name: ${name}`,
          `Company: ${company}`,
          `Email: ${email}`,
          `WhatsApp/Phone: ${phone}`,
          `Destination Country/Port: ${country}`,
          `Preferred Term: ${incoterm}`,
          '',
          'Requested Parts / Project Details:',
          parts || '(Not specified)',
        ].join('\n');
      }

      contactForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const msg = buildRfqMessage();
        const company = (document.getElementById('rfq-company')?.value || 'Website Buyer').trim();
        const subject = encodeURIComponent(`RFQ from ${company} via controlarmcn.com`);
        const body = encodeURIComponent(msg);
        window.location.href = `mailto:${EMAIL_TO}?subject=${subject}&body=${body}`;
        const status = document.getElementById('rfq-status');
        if (status) {
          status.textContent =
            'Opening your email app addressed to sarah@zjmingtu.com. You can also send directly via WhatsApp below.';
          status.style.display = 'block';
        }
      });

      const waSubmit = document.getElementById('rfq-send-whatsapp');
      if (waSubmit) {
        waSubmit.addEventListener('click', () => {
          const msg = buildRfqMessage();
          window.open(
            `https://wa.me/${WHATSAPP_NUM}?text=${encodeURIComponent('Hello MingTu Team,\n\n' + msg)}`,
            '_blank',
            'noopener'
          );
        });
      }

      const copyBtn = document.getElementById('rfq-copy-btn');
      if (copyBtn) {
        copyBtn.addEventListener('click', async () => {
          try {
            await navigator.clipboard.writeText(buildRfqMessage());
            copyBtn.textContent = 'Copied to Clipboard';
            setTimeout(() => {
              copyBtn.textContent = 'Copy Inquiry Text';
            }, 2200);
          } catch (_) {}
        });
      }
    }

    // Automatically open anchored <details> items (e.g. /industry-news/mt-events/#article-slug)
    function openAnchoredDetails() {
      const hash = window.location.hash;
      if (!hash || hash.length < 2) return;
      const target = document.getElementById(decodeURIComponent(hash.slice(1)));
      if (target && target.tagName === 'DETAILS') {
        target.open = true;
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
    openAnchoredDetails();
    window.addEventListener('hashchange', openAnchoredDetails);
  });
})();
