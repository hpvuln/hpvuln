'use strict';
(function () {
  /* Navbar scroll state */
  var navbar = document.getElementById('navbar');
  function syncNav() {
    if (!navbar) return;
    if ((window.scrollY || 0) > 14) {
      navbar.classList.add('scrolled');
    } else {
      navbar.classList.remove('scrolled');
    }
  }
  window.addEventListener('scroll', syncNav, { passive: true });
  syncNav();

  /* Accessible mobile hamburger drawer */
  var hamburger = document.getElementById('hamburger');
  var navLinks = document.getElementById('navLinks');
  function closeMenu() {
    if (!navLinks || !hamburger) return;
    navLinks.classList.remove('open');
    hamburger.setAttribute('aria-expanded', 'false');
  }
  if (hamburger && navLinks) {
    hamburger.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = navLinks.classList.toggle('open');
      hamburger.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    navLinks.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', closeMenu);
    });
    document.addEventListener('click', function (e) {
      if (navLinks.classList.contains('open') && !navLinks.contains(e.target) && !hamburger.contains(e.target)) {
        closeMenu();
      }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        closeMenu();
        if (typeof window.closeModal === 'function') window.closeModal();
      }
    });
  }

  /* Smooth scroll reveal with safe fallback */
  var reveals = document.querySelectorAll('.reveal');
  if (reveals.length) {
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add('visible');
            io.unobserve(entry.target);
          }
        });
      }, { threshold: 0.08, rootMargin: '0px 0px -30px 0px' });
      reveals.forEach(function (el) { io.observe(el); });
      /* Safety net so above-the-fold or tall pages never remain hidden */
      setTimeout(function () {
        reveals.forEach(function (el) {
          var rect = el.getBoundingClientRect();
          if (rect.top < window.innerHeight + 120) el.classList.add('visible');
        });
      }, 280);
    } else {
      reveals.forEach(function (el) { el.classList.add('visible'); });
    }
  }
})();
