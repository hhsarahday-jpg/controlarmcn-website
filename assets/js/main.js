/* ==========================================================================
   Zhejiang MingTu Auto Parts — Global UI & RFQ Quote Cart
   ========================================================================== */
(function () {
  'use strict';

  const STORAGE_KEY = 'mt_rfq_quote_list_v1';
  const BUYER_STORAGE_KEY = 'mt_rfq_buyer_v1';
  const EMAIL_TO = 'sarah@controlarmcn.com';
  const EMAIL_CC = 'sarah@zjmingtu.com';
  const FORMSUBMIT_ENDPOINT = `https://formsubmit.co/ajax/${EMAIL_TO}`;
  const WHATSAPP_NUM = '8613587992001';

  // GA4 / Cloudflare Zaraz event tracking (no duplicate firing)
  function trackEvent(eventName, params) {
    const payload = Object.assign({ page_path: window.location.pathname }, params || {});
    try {
      if (typeof window.gtag === 'function') {
        window.gtag('event', eventName, payload);
      } else if (window.zaraz && typeof window.zaraz.track === 'function') {
        window.zaraz.track(eventName, payload);
      } else {
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push(Object.assign({ event: eventName }, payload));
      }
    } catch (_) {}
  }
  window.MTTrack = trackEvent;

  function getSavedBuyer() {
    try {
      const raw = sessionStorage.getItem(BUYER_STORAGE_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch (_) {
      return {};
    }
  }

  function saveBuyer(partial) {
    try {
      const merged = Object.assign(getSavedBuyer(), partial);
      sessionStorage.setItem(BUYER_STORAGE_KEY, JSON.stringify(merged));
    } catch (_) {}
  }

  function setStatus(el, kind, htmlMsg) {
    if (!el) return;
    el.className = `rfq-status show ${kind}`;
    el.innerHTML = htmlMsg;
  }

  function clearStatus(el) {
    if (!el) return;
    el.className = 'rfq-status';
    el.innerHTML = '';
  }

  async function sendRfqViaFormSubmit(payload) {
    const res = await fetch(FORMSUBMIT_ENDPOINT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify(payload),
    });
    let data = {};
    try {
      data = await res.json();
    } catch (_) {}
    const ok = res.ok && (data.success === true || data.success === 'true');
    return { ok, status: res.status, message: String(data.message || '') };
  }

  function buildMailtoHref(subject, bodyText) {
    return `mailto:${EMAIL_TO}?cc=${encodeURIComponent(EMAIL_CC)}&subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(bodyText)}`;
  }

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
    const sameId = (x) =>
      (x.mt || '') === (item.mt || '') &&
      (x.oe || '') === (item.oe || '') &&
      (Boolean(item.mt || item.oe) ||
        ((x.item || '') === (item.item || '') &&
          (x.desc || '') === (item.desc || '') &&
          (x.app || '') === (item.app || '')));
    const exists = list.find(sameId);
    if (!exists) {
      list.push({
        mt: item.mt || '',
        oe: item.oe || '',
        item: item.item || 'Suspension Part',
        desc: item.desc || '',
        app: item.app || '',
        brand: item.brand || '',
        qty: 50,
      });
      saveQuoteList(list);
      trackEvent('add_to_rfq', {
        mt_no: item.mt || 'on_request',
        oe_no: String(item.oe || 'on_request').slice(0, 64),
        brand: item.brand || '',
        part_type: item.item || 'Suspension Part',
      });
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
          `${i + 1}. MT No: ${x.mt || 'On request'} | OE: ${x.oe || 'N/A'} | ${x.item} | App: ${x.app || x.brand} | Est. Qty: ${x.qty} pcs`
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
          <div style="text-align:center; padding:32px 12px; color:#596373;">
            <p style="font-weight:600; color:#14171D; margin-bottom:8px;">Your RFQ list is empty</p>
            <p style="font-size:13.5px; margin:0;">Browse our <a href="/products/">online SKU catalog</a> and click <strong>+ Quote</strong> on any part to build an instant inquiry list.</p>
          </div>
        `;
      } else {
        body.innerHTML = list
          .map(
            (x, idx) => `
          <div class="quote-item">
            <div style="flex:1; min-width:0;">
              <div class="code-cell">${escapeHtml(x.mt || 'MT No: On request')}</div>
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

    // Update WhatsApp shortcut link in drawer
    const waBtn = document.getElementById('drawer-wa-rfq');
    const summaryText = formatQuoteText(list);
    if (waBtn) {
      const waText = encodeURIComponent(
        `Hello MingTu Team, I would like a quote for:\n${summaryText || 'Suspension Control Arms'}`
      );
      waBtn.href = `https://wa.me/${WHATSAPP_NUM}?text=${waText}`;
    }

    // Update Drawer submit button label with live item count
    const drawerSubmitBtn = document.getElementById('drawer-email-rfq');
    if (drawerSubmitBtn && !drawerSubmitBtn.disabled) {
      drawerSubmitBtn.textContent = list.length
        ? `Send RFQ (${list.length} ${list.length === 1 ? 'Part' : 'Parts'}) via Email`
        : 'Send RFQ via Email';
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

    // Restore saved buyer info across drawer and contact form
    const savedBuyer = getSavedBuyer();
    const bindSync = (elId, key) => {
      const el = document.getElementById(elId);
      if (!el) return;
      if (savedBuyer[key] && !el.value) el.value = savedBuyer[key];
      el.addEventListener('input', () => saveBuyer({ [key]: el.value.trim() }));
    };
    bindSync('drawer-name', 'name');
    bindSync('drawer-email', 'email');
    bindSync('drawer-company', 'company');
    bindSync('drawer-phone', 'phone');
    bindSync('rfq-name', 'name');
    bindSync('rfq-email', 'email');
    bindSync('rfq-company', 'company');
    bindSync('rfq-phone', 'phone');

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
    if (clearBtn) {
      clearBtn.addEventListener('click', () => {
        clearQuote();
        clearStatus(document.getElementById('drawer-rfq-status'));
      });
    }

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

    const PAGE_LOADED_AT = Date.now();
    const LAST_RFQ_KEY = 'mt_last_rfq_v1';

    function saveLastRfqSummary(info) {
      try {
        sessionStorage.setItem(LAST_RFQ_KEY, JSON.stringify(info));
      } catch (_) {}
    }

    // Direct email submission from RFQ Quote Drawer via FormSubmit.co AJAX
    const drawerForm = document.getElementById('drawer-rfq-form');
    if (drawerForm) {
      drawerForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const statusEl = document.getElementById('drawer-rfq-status');
        const submitBtn = document.getElementById('drawer-email-rfq');
        const list = getQuoteList();
        const name = (document.getElementById('drawer-name')?.value || '').trim();
        const email = (document.getElementById('drawer-email')?.value || '').trim();
        const company = (document.getElementById('drawer-company')?.value || '').trim();
        const phone = (document.getElementById('drawer-phone')?.value || '').trim();
        const honey = (drawerForm.querySelector('input[name="_honey"]')?.value || '').trim();

        // Silent bot drop if honeypot is filled
        if (honey) {
          window.location.href = '/thank-you/';
          return;
        }
        if (Date.now() - PAGE_LOADED_AT < 1200) {
          setStatus(statusEl, 'info', 'Please take a moment to review your inquiry before sending.');
          return;
        }

        if (!list.length) {
          setStatus(
            statusEl,
            'info',
            'Add at least one part with <strong>+ Quote</strong> first, or use <a href="/contact-us-now/">Full Form</a> for a custom inquiry.'
          );
          return;
        }

        const summaryText = formatQuoteText(list);
        const subject = `RFQ Inquiry (${list.length} Parts) - ${company || name || 'Website Buyer'} - controlarmcn.com`;
        const fallbackBody = [
          `Name: ${name}`,
          `Email: ${email}`,
          `Company / Country: ${company || 'N/A'}`,
          `WhatsApp / Phone: ${phone || 'N/A'}`,
          '',
          'Requested Parts:',
          summaryText,
        ].join('\n');

        if (submitBtn) {
          submitBtn.disabled = true;
          submitBtn.textContent = 'Sending RFQ...';
        }
        clearStatus(statusEl);

        try {
          const result = await sendRfqViaFormSubmit({
            name,
            email,
            company: company || 'Not specified',
            whatsapp_or_phone: phone || 'Not specified',
            parts_count: String(list.length),
            rfq_parts: summaryText,
            source_page: window.location.href,
            _subject: subject,
            _cc: EMAIL_CC,
            _template: 'table',
            _captcha: 'false',
            _honey: honey,
          });

          if (result.ok) {
            trackEvent('rfq_submit', {
              source: 'rfq_drawer',
              parts_count: list.length,
            });
            saveLastRfqSummary({
              name,
              company,
              partsCount: list.length,
              source: 'RFQ Quote List',
              sentAt: new Date().toISOString(),
            });
            setStatus(
              statusEl,
              'success',
              `<strong>RFQ Sent!</strong> Your ${list.length}-part inquiry was emailed to <strong>${EMAIL_TO}</strong> (CC: <strong>${EMAIL_CC}</strong>). Redirecting...`
            );
            setTimeout(() => {
              window.location.href = '/thank-you/';
            }, 700);
          } else if (result.message.toLowerCase().includes('activation')) {
            setStatus(
              statusEl,
              'info',
              `Form activation email sent to <strong>${EMAIL_TO}</strong>. Once activated, direct submissions work automatically. You can also send via <strong>WhatsApp</strong> below or <a href="${escapeHtml(buildMailtoHref(subject, fallbackBody))}">open your mail app</a>.`
            );
          } else {
            throw new Error(result.message || `HTTP ${result.status}`);
          }
        } catch (_) {
          setStatus(
            statusEl,
            'error',
            `Could not reach the email server right now. Please click <strong>WhatsApp</strong> below or <a href="${escapeHtml(buildMailtoHref(subject, fallbackBody))}">send via your email app</a>.`
          );
        } finally {
          if (submitBtn) {
            submitBtn.disabled = false;
            updateQuoteUI();
          }
        }
      });
    }

    // Hero & 404 search form
    const heroForm = document.getElementById('hero-oe-search-form');
    if (heroForm) {
      const searchBase = heroForm.dataset.searchBase || '/products/';
      heroForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const q = (document.getElementById('hero-oe-search-input')?.value || '').trim();
        if (q) {
          trackEvent('catalog_search', { search_term: q.slice(0, 80), source: 'hero_search' });
        }
        window.location.href = q ? `${searchBase}?q=${encodeURIComponent(q)}` : searchBase;
      });
      document.querySelectorAll('[data-sample-q]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const q = btn.dataset.sampleQ;
          trackEvent('catalog_search', { search_term: q, source: 'sample_lookup' });
          window.location.href = `${searchBase}?q=${encodeURIComponent(q)}`;
        });
      });
    }

    // Contact page RFQ form (Direct FormSubmit.co AJAX + WhatsApp + Copy)
    const contactForm = document.getElementById('mt-rfq-form');
    if (contactForm) {
      const partsField = document.getElementById('rfq-parts');
      if (partsField) {
        partsField.addEventListener('input', () => {
          partsField.dataset.userEdited = '1';
        });
      }

      function getContactFields() {
        return {
          name: (document.getElementById('rfq-name')?.value || '').trim(),
          company: (document.getElementById('rfq-company')?.value || '').trim(),
          email: (document.getElementById('rfq-email')?.value || '').trim(),
          phone: (document.getElementById('rfq-phone')?.value || '').trim(),
          country: (document.getElementById('rfq-country')?.value || '').trim(),
          incoterm: (document.getElementById('rfq-incoterm')?.value || 'FOB Ningbo / Shanghai').trim(),
          parts: (document.getElementById('rfq-parts')?.value || '').trim(),
          honey: (contactForm.querySelector('input[name="_honey"]')?.value || '').trim(),
        };
      }

      function buildRfqMessage() {
        const f = getContactFields();
        return [
          `Name: ${f.name}`,
          `Company: ${f.company}`,
          `Email: ${f.email}`,
          `WhatsApp/Phone: ${f.phone}`,
          `Destination Country/Port: ${f.country}`,
          `Preferred Term: ${f.incoterm}`,
          '',
          'Requested Parts / Project Details:',
          f.parts || '(Not specified)',
        ].join('\n');
      }

      contactForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const f = getContactFields();
        const statusEl = document.getElementById('rfq-status');
        const submitBtn = document.getElementById('rfq-submit-btn');

        // Silent bot drop if honeypot is filled
        if (f.honey) {
          window.location.href = '/thank-you/';
          return;
        }
        if (Date.now() - PAGE_LOADED_AT < 1200) {
          setStatus(statusEl, 'info', 'Please take a moment to review your inquiry before sending.');
          return;
        }

        const subject = `RFQ from ${f.company || f.name || 'Website Buyer'} via controlarmcn.com`;
        const msg = buildRfqMessage();

        if (submitBtn) {
          submitBtn.disabled = true;
          submitBtn.textContent = 'Sending RFQ...';
        }
        clearStatus(statusEl);

        try {
          const result = await sendRfqViaFormSubmit({
            name: f.name,
            company: f.company,
            email: f.email,
            whatsapp_or_phone: f.phone || 'Not specified',
            country_or_port: f.country || 'Not specified',
            incoterm: f.incoterm,
            rfq_parts: f.parts,
            source_page: window.location.href,
            _subject: subject,
            _cc: EMAIL_CC,
            _template: 'table',
            _captcha: 'false',
            _honey: f.honey,
          });

          if (result.ok) {
            trackEvent('rfq_submit', {
              source: 'contact_form',
              incoterm: f.incoterm,
            });
            saveLastRfqSummary({
              name: f.name,
              company: f.company,
              incoterm: f.incoterm,
              source: 'Contact RFQ Form',
              sentAt: new Date().toISOString(),
            });
            setStatus(
              statusEl,
              'success',
              `<strong>Thank you!</strong> Your RFQ has been sent to <strong>${EMAIL_TO}</strong> (CC: <strong>${EMAIL_CC}</strong>). Redirecting...`
            );
            setTimeout(() => {
              window.location.href = '/thank-you/';
            }, 700);
          } else if (result.message.toLowerCase().includes('activation')) {
            setStatus(
              statusEl,
              'info',
              `Form activation email sent to <strong>${EMAIL_TO}</strong>. Once activated, direct submissions work automatically. You can also click <strong>Send via WhatsApp</strong> or <a href="${escapeHtml(buildMailtoHref(subject, msg))}">open your mail app</a>.`
            );
          } else {
            throw new Error(result.message || `HTTP ${result.status}`);
          }
        } catch (_) {
          setStatus(
            statusEl,
            'error',
            `Could not send automatically right now. Please click <strong>Send via WhatsApp</strong> below, copy your inquiry, or <a href="${escapeHtml(buildMailtoHref(subject, msg))}">open your email app</a>.`
          );
        } finally {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Send RFQ via Email';
          }
        }
      });

      const waSubmit = document.getElementById('rfq-send-whatsapp');
      if (waSubmit) {
        waSubmit.addEventListener('click', () => {
          const msg = buildRfqMessage();
          trackEvent('whatsapp_click', { location: 'contact_rfq_button' });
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

    // Delegated tracking for WhatsApp and Email clicks + YouTube facade + static Part Page controls
    function syncPartPageButtons() {
      const list = getQuoteList();
      document.querySelectorAll('[data-part-add-rfq]').forEach((btn) => {
        const mt = btn.dataset.mt || '';
        const oe = btn.dataset.oe || '';
        const added = list.some((x) => x.mt === mt && x.oe === oe);
        btn.classList.toggle('added', added);
        btn.textContent = added ? 'In RFQ Quote List ✓' : '+ Add to RFQ';
      });
    }
    syncPartPageButtons();
    window.addEventListener('mt:quote-updated', syncPartPageButtons);

    document.addEventListener('click', (e) => {
      const partThumb = e.target.closest('[data-part-thumb]');
      if (partThumb) {
        const mainImg = document.getElementById('part-main-img');
        if (mainImg && partThumb.dataset.partThumb) {
          mainImg.src = partThumb.dataset.partThumb;
          if (partThumb.dataset.partAlt) mainImg.alt = partThumb.dataset.partAlt;
          document.querySelectorAll('[data-part-thumb]').forEach((b) => b.classList.remove('active'));
          partThumb.classList.add('active');
        }
        return;
      }

      const partAddBtn = e.target.closest('[data-part-add-rfq]');
      if (partAddBtn) {
        addToQuote({
          mt: partAddBtn.dataset.mt || '',
          oe: partAddBtn.dataset.oe || '',
          item: partAddBtn.dataset.item || 'Suspension Part',
          app: partAddBtn.dataset.app || '',
          brand: partAddBtn.dataset.brand || '',
        });
        syncPartPageButtons();
        return;
      }

      const ytBtn = e.target.closest('[data-yt-id]');
      if (ytBtn) {
        const vid = ytBtn.dataset.ytId;
        const vtitle = ytBtn.dataset.ytTitle || 'Zhejiang MingTu Video';
        const frame = ytBtn.closest('.video-frame');
        if (frame && vid) {
          const iframe = document.createElement('iframe');
          iframe.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(vid)}?autoplay=1&rel=0`;
          iframe.title = vtitle;
          iframe.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture';
          iframe.allowFullscreen = true;
          frame.innerHTML = '';
          frame.appendChild(iframe);
        }
        return;
      }

      const link = e.target.closest('a[href]');
      if (!link) return;
      const href = link.getAttribute('href') || '';
      if (href.includes('wa.me/')) {
        const loc = link.closest('.topbar')
          ? 'topbar'
          : link.closest('.site-footer')
            ? 'footer'
            : link.closest('#quote-drawer')
              ? 'rfq_drawer'
              : 'page_cta';
        trackEvent('whatsapp_click', { location: loc });
      } else if (href.startsWith('mailto:')) {
        const recipient = href.slice(7).split('?')[0];
        const loc = link.closest('.topbar')
          ? 'topbar'
          : link.closest('.site-footer')
            ? 'footer'
            : 'page_content';
        trackEvent('email_click', { recipient, location: loc });
      }
    });

    // Hydrate /thank-you/ summary card if present
    const tySummary = document.getElementById('mt-thank-you-summary');
    if (tySummary) {
      try {
        const raw = sessionStorage.getItem(LAST_RFQ_KEY);
        if (raw) {
          const info = JSON.parse(raw);
          const who = [info.name, info.company].filter(Boolean).join(' · ');
          const detail = info.partsCount
            ? `${info.partsCount} ${info.partsCount === 1 ? 'part' : 'parts'} via ${info.source}`
            : info.incoterm
              ? `Shipping term: ${info.incoterm}`
              : info.source || 'Website RFQ';
          tySummary.innerHTML = `<p style="margin:0; font-size:14px;"><strong>Submitted by:</strong> ${escapeHtml(who || 'Website Buyer')} &nbsp;&bull;&nbsp; <strong>Inquiry:</strong> ${escapeHtml(detail)}</p>`;
          tySummary.style.display = 'block';
        }
      } catch (_) {}
    }

    // Gated Master PDF Catalog Download (Name + Email + Country -> RFQ inbox, unlocks PDF immediately)
    document.querySelectorAll('[data-gated-catalog-form]').forEach((gForm) => {
      const unlockedBox = gForm.parentElement ? gForm.parentElement.querySelector('[data-gated-unlocked]') : null;
      const statusEl = gForm.parentElement ? gForm.parentElement.querySelector('[data-gated-status]') : null;
      const isEs = (document.documentElement.lang || '').toLowerCase().startsWith('es');
      const formLoadedAt = Date.now();
      const pdfUrl = gForm.dataset.pdfUrl || '/assets/docs/MingTu-Master-Suspension-Catalog-2026.pdf';

      if (sessionStorage.getItem('mt_catalog_pdf_unlocked') === '1' && unlockedBox) {
        unlockedBox.classList.add('show');
      }

      gForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const hp = gForm.querySelector('[name="_honey"]');
        if (hp && hp.value.trim()) return;
        if (Date.now() - formLoadedAt < 800) return;

        const name = (gForm.querySelector('[name="name"]')?.value || '').trim();
        const email = (gForm.querySelector('[name="email"]')?.value || '').trim();
        const country = (gForm.querySelector('[name="country"]')?.value || '').trim();
        if (!name || !email || !country) {
          if (statusEl) {
            setStatus(statusEl, 'error', isEs ? 'Por favor complete su nombre, correo empresarial y país.' : 'Please enter your name, business email, and country.');
          }
          return;
        }
        saveBuyer({ name, email, country });
        const btn = gForm.querySelector('button[type="submit"]');
        const origLabel = btn ? btn.textContent : '';
        if (btn) {
          btn.disabled = true;
          btn.textContent = isEs ? 'Enviando...' : 'Unlocking...';
        }
        try {
          await sendRfqViaFormSubmit({
            _subject: `Master PDF Catalog Download Request — ${name} (${country})`,
            _cc: EMAIL_CC,
            _replyto: email,
            _captcha: 'false',
            _template: 'table',
            Source: 'Gated PDF Master Catalog Download (www.controlarmcn.com)',
            Name: name,
            Email: email,
            Country: country,
            Page: window.location.href,
          });
        } catch (_) {}
        try {
          sessionStorage.setItem('mt_catalog_pdf_unlocked', '1');
        } catch (_) {}
        trackEvent('rfq_submit', { source: 'gated_pdf_catalog', country });
        if (unlockedBox) unlockedBox.classList.add('show');
        if (statusEl) {
          setStatus(
            statusEl,
            'success',
            isEs
              ? '¡Listo! Su solicitud fue enviada al equipo de Sarah Song y su catálogo PDF ya está desbloqueado abajo.'
              : 'Unlocked! Your request has been sent to Sarah Song & your 2026 Master PDF Catalog is ready below.'
          );
        }
        // Trigger direct PDF download
        const dl = document.createElement('a');
        dl.href = pdfUrl;
        dl.download = 'MingTu-Master-Suspension-Catalog-2026.pdf';
        document.body.appendChild(dl);
        dl.click();
        dl.remove();
        if (btn) {
          btn.disabled = false;
          btn.textContent = origLabel;
        }
      });
    });

    document.addEventListener('click', (e) => {
      const fullCsv = e.target.closest('[data-full-csv-download]');
      if (fullCsv) {
        const cnt = parseInt(fullCsv.dataset.skuCount || '2563', 10) || 2563;
        trackEvent('csv_download', { source: 'full_catalog_csv', rows: cnt });
      }
    });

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
