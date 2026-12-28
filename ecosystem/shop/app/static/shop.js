'use strict';
(function () {
  /* Navbar scroll state */
  var navbar = document.getElementById('navbar');
  function syncNav() {
    if (!navbar) return;
    navbar.classList.toggle('scrolled', (window.scrollY || 0) > 14);
  }
  window.addEventListener('scroll', syncNav, { passive: true });
  syncNav();

  /* Mobile drawer toggle */
  var hamburger = document.getElementById('hamburger');
  var navLinks = document.getElementById('navLinks');
  function closeMenu() {
    if (!hamburger || !navLinks) return;
    navLinks.classList.remove('open');
    hamburger.setAttribute('aria-expanded', 'false');
  }
  if (hamburger && navLinks) {
    hamburger.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = navLinks.classList.toggle('open');
      hamburger.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('click', function (e) {
      if (navLinks.classList.contains('open') && !navLinks.contains(e.target) && !hamburger.contains(e.target)) {
        closeMenu();
      }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeMenu();
    });
  }

  /* Flash message dismiss */
  document.querySelectorAll('.flash-close').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var wrap = btn.closest('.flash-msg');
      if (wrap) wrap.remove();
    });
  });

  /* Copy unique User ID button */
  document.querySelectorAll('[data-copy-target]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var el = document.getElementById(btn.getAttribute('data-copy-target'));
      if (!el) return;
      var text = (el.textContent || '').trim();
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () {
          var prev = btn.textContent;
          btn.textContent = 'Copied';
          setTimeout(function () { btn.textContent = prev; }, 1400);
        });
      }
    });
  });

  /* Live password strength indicator */
  document.querySelectorAll('[data-strength-target]').forEach(function (input) {
    var out = document.getElementById(input.getAttribute('data-strength-target'));
    if (!out) return;
    input.addEventListener('input', function () {
      var v = input.value || '';
      out.className = 'pw-strength';
      if (!v) { out.textContent = ''; return; }
      var score = 0;
      if (v.length >= 8) score++;
      if (v.length >= 12) score++;
      if (/[A-Za-z]/.test(v) && /\d/.test(v)) score++;
      if (/[^A-Za-z0-9]/.test(v)) score++;
      if (score <= 1) { out.textContent = 'Strength: Weak'; out.classList.add('weak'); }
      else if (score <= 2) { out.textContent = 'Strength: Fair'; out.classList.add('fair'); }
      else { out.textContent = 'Strength: Strong'; out.classList.add('strong'); }
    });
  });

  /* Subscriptions page monthly/annual toggle */
  var cycleBtns = document.querySelectorAll('[data-cycle-btn]');
  if (cycleBtns.length) {
    function money(cents) {
      return '$' + (cents / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    cycleBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var cycle = btn.getAttribute('data-cycle-btn');
        cycleBtns.forEach(function (b) { b.classList.toggle('active', b === btn); });
        document.querySelectorAll('[data-cycle-input]').forEach(function (inp) { inp.value = cycle; });
        document.querySelectorAll('[data-plan-price]').forEach(function (el) {
          var cents = parseInt(el.getAttribute(cycle === 'annual' ? 'data-annual' : 'data-monthly'), 10);
          var suffix = cycle === 'annual' ? '/yr' : '/mo';
          el.textContent = '';
          el.appendChild(document.createTextNode(money(cents)));
          var sp = document.createElement('span');
          sp.textContent = suffix;
          el.appendChild(sp);
        });
      });
    });
  }

  /* Checkout payment tabs & dynamic totals */
  var checkoutForm = document.getElementById('checkoutForm');
  if (checkoutForm) {
    function fmt(cents) {
      return '$' + (cents / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    document.querySelectorAll('[data-pay-tab]').forEach(function (radio) {
      radio.addEventListener('change', function () {
        var mode = radio.getAttribute('data-pay-tab');
        document.querySelectorAll('.pay-tab').forEach(function (t) {
          t.classList.toggle('active', t.contains(radio));
        });
        document.querySelectorAll('[data-pay-panel]').forEach(function (panel) {
          panel.classList.toggle('is-hidden', panel.getAttribute('data-pay-panel') !== mode);
        });
      });
    });

    var cycleSel = document.getElementById('billingCycle');
    var coSub = document.getElementById('coSub');
    var coPlan = document.getElementById('coPlan');
    var coTax = document.getElementById('coTax');
    var coTotal = document.getElementById('coTotal');
    var baseCents = parseInt((coSub && coSub.getAttribute('data-cents')) || '0', 10);

    function refreshTotals() {
      var cycle = cycleSel ? cycleSel.value : 'monthly';
      var selectedCents = 0;
      document.querySelectorAll('.sub-opt').forEach(function (label) {
        var radio = label.querySelector('input[type="radio"]');
        var priceEl = label.querySelector('[data-monthly]');
        if (priceEl) {
          var pc = parseInt(priceEl.getAttribute(cycle === 'annual' ? 'data-annual' : 'data-monthly'), 10);
          priceEl.textContent = fmt(pc);
          if (radio && radio.checked) selectedCents = pc;
        }
        label.classList.toggle('active', Boolean(radio && radio.checked));
      });
      var subTotal = baseCents + selectedCents;
      var tax = Math.round(subTotal * 0.18);
      if (coPlan) coPlan.textContent = fmt(selectedCents);
      if (coTax) coTax.textContent = fmt(tax);
      if (coTotal) coTotal.textContent = fmt(subTotal + tax);
    }

    if (cycleSel) cycleSel.addEventListener('change', refreshTotals);
    checkoutForm.querySelectorAll('input[name="subscription_plan"]').forEach(function (r) {
      r.addEventListener('change', refreshTotals);
    });
    refreshTotals();
  }
})();
