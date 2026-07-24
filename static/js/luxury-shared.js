(function () {
  function onReady(fn) {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', fn);
    } else {
      fn();
    }
  }

  function markActiveNav() {
    var path = window.location.pathname;
    var links = document.querySelectorAll('.main-nav a[href]');
    links.forEach(function (a) {
      var href = a.getAttribute('href');
      if (!href) return;
      var isActive = href === '/' ? path === '/' : path.indexOf(href) === 0;
      if (isActive) a.classList.add('active');
    });
  }

  function applyReveal() {
    var selectors = [
      '.svc-card',
      '.svc-img-card',
      '.abt-value-card',
      '.abt-team-card',
      '.ct-info-card',
      '.ct-form-card',
      '.product-card',
      '.home-collection-card',
      '.home-product-card',
      '.home-testimonial-card',
      '.miw-reveal',
      '.miw-reveal-left'
    ];

    var nodes = document.querySelectorAll(selectors.join(','));
    if (!nodes.length) return;

    nodes.forEach(function (el) {
      el.classList.add('miw-reveal-on-scroll');
    });

    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('in-view');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.14, rootMargin: '0px 0px -40px 0px' });

    nodes.forEach(function (el) { io.observe(el); });
  }

  function bindMobileMenuClose() {
    var nav = document.querySelector('.main-nav');
    if (!nav) return;
    nav.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', function () {
        nav.classList.remove('open');
      });
    });
  }

  function bindHeaderScrollState() {
    var header = document.querySelector('.site-header');
    if (!header) return;

    var sync = function () {
      header.classList.toggle('is-scrolled', window.scrollY > 12);
    };

    sync();
    window.addEventListener('scroll', sync, { passive: true });
  }

  onReady(function () {
    markActiveNav();
    bindMobileMenuClose();
    bindHeaderScrollState();
    applyReveal();
  });
})();
