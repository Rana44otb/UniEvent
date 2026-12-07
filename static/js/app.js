// UniEvents front-end behaviour
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));

  // Flash messages: dismiss + auto-hide
  $$('.flash').forEach((f) => {
    $('button', f).addEventListener('click', () => f.remove());
    setTimeout(() => f.remove(), 6000);
  });

  // Mobile menu
  const menuBtn = $('.menu-btn');
  if (menuBtn) {
    menuBtn.addEventListener('click', () => {
      const open = $('#navLinks').classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', open);
    });
  }

  // Auto-submit filters
  $$('[data-autosubmit]').forEach((el) => el.addEventListener('change', () => el.form.submit()));

  // Confirmation dialog for important actions
  const dialog = document.createElement('dialog');
  dialog.innerHTML = '<h3>Are you sure?</h3><p></p><div class="actions">' +
    '<button type="button" class="btn btn-ghost" data-no>Go back</button>' +
    '<button type="button" class="btn btn-primary" data-yes>Confirm</button></div>';
  document.body.appendChild(dialog);
  let pending = null;
  $$('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      if (form.dataset.confirmed) return;
      e.preventDefault();
      pending = form;
      $('p', dialog).textContent = form.dataset.confirm;
      const yes = $('[data-yes]', dialog);
      yes.textContent = form.dataset.confirmOk || 'Confirm';
      yes.className = 'btn ' + ('danger' in form.dataset ? 'btn-danger' : 'btn-primary');
      dialog.showModal();
    });
  });
  $('[data-no]', dialog).addEventListener('click', () => dialog.close());
  $('[data-yes]', dialog).addEventListener('click', () => {
    if (!pending) return;
    pending.dataset.confirmed = '1';
    const btn = $('button[type=submit], button:not([type])', pending);
    if (btn) { btn.disabled = true; btn.textContent = 'Working…'; }
    dialog.close();
    pending.submit();
  });

  // Tabs
  $$('[data-tab]').forEach((tab) => {
    tab.addEventListener('click', () => {
      $$('[data-tab]', tab.parentElement).forEach((t) => {
        t.setAttribute('aria-selected', t === tab);
        document.getElementById(t.getAttribute('aria-controls')).hidden = t !== tab;
      });
    });
  });

  // Live table search
  $$('[data-filter-table]').forEach((input) => {
    const rows = $$('#' + input.dataset.filterTable + ' tbody tr');
    input.addEventListener('input', () => {
      const q = input.value.trim().toLowerCase();
      rows.forEach((r) => { r.hidden = q && !r.textContent.toLowerCase().includes(q); });
    });
  });

  // Signup: show the required email domain
  const uniSel = $('select[data-domain-target]');
  if (uniSel) {
    const hint = $('#domainHint');
    const email = $('#email');
    const update = () => {
      const d = uniSel.selectedOptions[0] && uniSel.selectedOptions[0].dataset.domain;
      hint.textContent = d ? 'Must end with @' + d : "Must end with your university's domain.";
      if (d) email.placeholder = 'name@' + d;
    };
    uniSel.addEventListener('change', update);
    update();
  }

  // Add/edit event: live preview card
  const form = $('#eventForm');
  if (form) {
    const prev = $('#preview');
    const out = (k, v) => { const el = $('[data-out="' + k + '"]', prev); if (el) el.textContent = v; };
    const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    const render = () => {
      const f = form.elements;
      out('title', f.title.value || 'Event title');
      const place = [f.building.value, f.room.value, f.city.value].map((v) => v.trim()).filter(Boolean).join(', ');
      out('location', place || 'Location');
      out('capacity', f.capacity.value ? f.capacity.value + ' seats left' : 'Seats');
      if (f.date.value) {
        const [, m, d] = f.date.value.split('-');
        out('day', d); out('mon', months[+m - 1]);
      } else { out('day', '--'); out('mon', 'Date'); }
      if (f.time.value) {
        let [h, mi] = f.time.value.split(':').map(Number);
        const ap = h >= 12 ? 'PM' : 'AM'; h = h % 12 || 12;
        out('time', h + ':' + String(mi).padStart(2, '0') + ' ' + ap);
      } else out('time', 'Time');
      const t = form.querySelector('input[name=type]:checked');
      if (t) { out('type', t.dataset.name); prev.style.setProperty('--c', t.dataset.color || '#284A3E'); }
      const au = form.querySelector('input[name=audience]:checked');
      if (au) out('audience', {Male: 'Male students only', Female: 'Female students only'}[au.value] || 'Open to everyone');
    };
    form.addEventListener('input', render);
    form.addEventListener('change', render);
    render();
  }
})();

// Filter panel toggle
(function () {
  const btn = document.querySelector('.filter-toggle');
  if (!btn) return;
  const panel = document.getElementById('filterPanel');
  btn.addEventListener('click', () => {
    const open = panel.hidden;
    panel.hidden = !open;
    btn.setAttribute('aria-expanded', open);
  });
})();

// ---- Comments: character counter + live search on the organizer comments page
document.querySelectorAll('textarea[data-counter]').forEach((ta) => {
  const out = document.getElementById(ta.dataset.counter);
  const update = () => { if (out) out.textContent = ta.value.length; };
  ta.addEventListener('input', update); update();
});
document.querySelectorAll('[data-filter-list]').forEach((input) => {
  const list = document.getElementById(input.dataset.filterList);
  if (!list) return;
  input.addEventListener('input', () => {
    const q = input.value.trim().toLowerCase();
    list.querySelectorAll('.comment').forEach((c) => {
      c.style.display = c.textContent.toLowerCase().includes(q) ? '' : 'none';
    });
  });
});

// ---- Reports: click anywhere on a row to open its page; stop if "From" is after "To"
document.querySelectorAll('tr[data-href]').forEach((row) => {
  row.addEventListener('click', (e) => { if (!e.target.closest('a')) window.location = row.dataset.href; });
});
document.querySelectorAll('.report-filters').forEach((form) => {
  const start = form.querySelector('[name=start]'), end = form.querySelector('[name=end]');
  if (start && end) {
    const sync = () => { end.min = start.value || ''; start.max = end.value || ''; };
    start.addEventListener('input', sync); end.addEventListener('input', sync); sync();
  }
});

// ---- Steps at the top of "Add New Event": scroll to the part and highlight it
document.querySelectorAll('[data-step-focus]').forEach((link) => {
  link.addEventListener('click', (e) => {
    const el = document.getElementById(link.dataset.stepFocus);
    if (!el) return;
    e.preventDefault();
    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    el.classList.remove('flash-target'); void el.offsetWidth; el.classList.add('flash-target');
    setTimeout(() => el.focus({ preventScroll: true }), 400);
  });
});

// ---- Major "Other": show a box to write the major
document.querySelectorAll('select[data-other]').forEach((sel) => {
  const box = document.getElementById(sel.dataset.other);
  const sync = () => {
    const other = sel.value === 'Other';
    box.hidden = !other; box.required = other;
    if (other && document.activeElement === sel) box.focus();
  };
  sel.addEventListener('change', sync); sync();
});
