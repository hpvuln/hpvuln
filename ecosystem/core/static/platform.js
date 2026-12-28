'use strict';
(function () {
  /* Dismiss flash messages */
  document.querySelectorAll('[data-flash-close]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var item = btn.closest('.flash-item');
      if (item) item.remove();
    });
  });

  /* Accessible navbar dropdowns */
  var dropdowns = document.querySelectorAll('.nav-dd');
  function closeDropdowns(except) {
    dropdowns.forEach(function (dd) {
      if (dd === except) return;
      dd.classList.remove('open');
      var trigger = dd.querySelector('[data-dd-trigger]');
      if (trigger) trigger.setAttribute('aria-expanded', 'false');
    });
  }
  dropdowns.forEach(function (dd) {
    var trigger = dd.querySelector('[data-dd-trigger]');
    if (!trigger) return;
    trigger.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = dd.classList.toggle('open');
      trigger.setAttribute('aria-expanded', open ? 'true' : 'false');
      closeDropdowns(dd);
    });
  });
  document.addEventListener('click', function () { closeDropdowns(null); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeDropdowns(null);
  });

  /* Payment method tab switcher */
  var payTabs = document.querySelectorAll('[data-pay-tab]');
  if (payTabs.length) {
    var methodInput = document.getElementById('paymentMethodInput');
    var panes = document.querySelectorAll('[data-pay-pane]');
    function activatePay(key) {
      payTabs.forEach(function (t) {
        t.classList.toggle('active', t.getAttribute('data-pay-tab') === key);
      });
      panes.forEach(function (p) {
        p.hidden = p.getAttribute('data-pay-pane') !== key;
      });
      if (methodInput) methodInput.value = key;
    }
    payTabs.forEach(function (t) {
      t.addEventListener('click', function () {
        activatePay(t.getAttribute('data-pay-tab'));
      });
    });
  }

  /* Saved address quick-fill on checkout */
  var addrSelect = document.getElementById('savedAddressSelect');
  if (addrSelect) {
    addrSelect.addEventListener('change', function () {
      var opt = addrSelect.options[addrSelect.selectedIndex];
      if (!opt || !opt.value) return;
      var fields = {
        shipping_name: 'data-recipient',
        shipping_address: 'data-street',
        shipping_city: 'data-city',
        shipping_postal: 'data-postal'
      };
      Object.keys(fields).forEach(function (id) {
        var el = document.getElementById(id);
        var val = opt.getAttribute(fields[id]);
        if (el && val) el.value = val;
      });
    });
  }

  /* Billing cycle toggle on subscriptions */
  var cycleBtns = document.querySelectorAll('[data-cycle-btn]');
  if (cycleBtns.length) {
    cycleBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var cycle = btn.getAttribute('data-cycle-btn');
        cycleBtns.forEach(function (b) { b.classList.toggle('active', b === btn); });
        document.querySelectorAll('[data-cycle-input]').forEach(function (inp) {
          inp.value = cycle;
        });
        document.querySelectorAll('[data-price-monthly]').forEach(function (el) {
          el.textContent = cycle === 'annual' ? el.getAttribute('data-price-annual') : el.getAttribute('data-price-monthly');
        });
        document.querySelectorAll('[data-cycle-label]').forEach(function (el) {
          el.textContent = cycle === 'annual' ? '/ year' : '/ month';
        });
      });
    });
  }

  /* Copy buttons */
  document.querySelectorAll('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var val = btn.getAttribute('data-copy') || '';
      if (!val || !navigator.clipboard) return;
      navigator.clipboard.writeText(val).then(function () {
        var prev = btn.textContent;
        btn.textContent = 'Copied';
        setTimeout(function () { btn.textContent = prev; }, 1400);
      });
    });
  });

  /* Print invoice button */
  document.querySelectorAll('[data-print]').forEach(function (btn) {
    btn.addEventListener('click', function () { window.print(); });
  });

  /* Confirm destructive forms */
  document.querySelectorAll('form[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      var msg = form.getAttribute('data-confirm') || 'Are you sure?';
      if (!window.confirm(msg)) e.preventDefault();
    });
  });

  /* Interactive GraphQL query runner on /developers */
  var gqlBtn = document.getElementById('runGqlBtn');
  var gqlInput = document.getElementById('gqlQueryInput');
  var gqlOut = document.getElementById('gqlResultOut');
  if (gqlBtn && gqlInput && gqlOut) {
    gqlBtn.addEventListener('click', function () {
      gqlOut.textContent = 'Running query...';
      fetch('/api/graphql', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: gqlInput.value })
      })
        .then(function (r) { return r.json(); })
        .then(function (data) { gqlOut.textContent = JSON.stringify(data, null, 2); })
        .catch(function (err) { gqlOut.textContent = 'Request failed: ' + err.message; });
    });
  }
})();
