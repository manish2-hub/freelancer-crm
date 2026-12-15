// FreelancerCRM - Main JavaScript

document.addEventListener('DOMContentLoaded', function () {

  // ---- SIDEBAR TOGGLE ----
  const sidebar = document.getElementById('sidebar');
  const mainContent = document.getElementById('mainContent');
  const sidebarToggle = document.getElementById('sidebarToggle');
  let overlay = document.createElement('div');
  overlay.className = 'sidebar-overlay';
  document.body.appendChild(overlay);

  function isMobile() { return window.innerWidth < 992; }

  if (sidebarToggle) {
    sidebarToggle.addEventListener('click', function () {
      if (isMobile()) {
        sidebar.classList.toggle('show');
        overlay.classList.toggle('show');
      } else {
        // Desktop collapse
        if (sidebar.style.width === '70px') {
          sidebar.style.width = '260px';
          mainContent.style.marginLeft = '260px';
          document.querySelectorAll('.brand-text, .nav-section-title, .sidebar-nav .nav-link span, .user-info').forEach(el => el.style.display = '');
        } else {
          sidebar.style.width = '70px';
          mainContent.style.marginLeft = '70px';
          document.querySelectorAll('.brand-text, .nav-section-title, .sidebar-nav .nav-link span, .user-info').forEach(el => el.style.display = 'none');
        }
      }
    });
  }

  overlay.addEventListener('click', function () {
    sidebar.classList.remove('show');
    overlay.classList.remove('show');
  });

  // ---- DARK MODE TOGGLE ----
  const themeToggle = document.getElementById('themeToggle');
  const themeIcon = document.getElementById('themeIcon');
  const html = document.documentElement;

  function applyTheme(theme) {
    html.setAttribute('data-bs-theme', theme);
    if (themeIcon) {
      themeIcon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
    }
    localStorage.setItem('crm_theme', theme);
  }

  // Load saved theme
  const savedTheme = localStorage.getItem('crm_theme') || 'dark';
  applyTheme(savedTheme);

  if (themeToggle) {
    themeToggle.addEventListener('click', function () {
      const current = html.getAttribute('data-bs-theme');
      applyTheme(current === 'dark' ? 'light' : 'dark');
    });
  }

  // ---- AUTO-DISMISS TOASTS ----
  document.querySelectorAll('.toast').forEach(function (toastEl) {
    const toast = new bootstrap.Toast(toastEl, { delay: 4500, autohide: true });
    toast.show();
  });

  // ---- CONFIRM DELETES ----
  document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      if (!confirm(this.dataset.confirm || 'Are you sure?')) {
        e.preventDefault();
      }
    });
  });

  // ---- ACTIVE NAV HIGHLIGHT ----
  const currentPath = window.location.pathname;
  document.querySelectorAll('.sidebar-nav .nav-link').forEach(function (link) {
    const href = link.getAttribute('href');
    if (href && currentPath.startsWith(href) && href !== '/') {
      link.classList.add('active');
    }
  });

  // ---- TABLE ROW CLICK (if data-href) ----
  document.querySelectorAll('tr[data-href]').forEach(function (row) {
    row.style.cursor = 'pointer';
    row.addEventListener('click', function (e) {
      if (!e.target.closest('a, button, .btn, .btn-group')) {
        window.location.href = this.dataset.href;
      }
    });
  });

  // ---- SEARCH WITH DEBOUNCE ----
  const searchInputs = document.querySelectorAll('input[name="search"]');
  searchInputs.forEach(function (input) {
    let debounceTimer;
    input.addEventListener('input', function () {
      clearTimeout(debounceTimer);
      // Visual feedback
      debounceTimer = setTimeout(function () {
        // Auto-submit not enabled by default; user presses enter or clicks filter
      }, 500);
    });
    // Submit on Enter
    input.addEventListener('keypress', function (e) {
      if (e.key === 'Enter') {
        e.preventDefault();
        this.closest('form').submit();
      }
    });
  });

  // ---- FLOATING ACTION BUTTON TOOLTIP ----
  const tooltipTriggerList = document.querySelectorAll('[title]');
  tooltipTriggerList.forEach(function (el) {
    new bootstrap.Tooltip(el, { trigger: 'hover', placement: 'top' });
  });

  // ---- PROGRESS BAR ANIMATION ----
  document.querySelectorAll('.progress-bar').forEach(function (bar) {
    const width = bar.style.width;
    bar.style.width = '0';
    setTimeout(function () {
      bar.style.transition = 'width 0.8s ease';
      bar.style.width = width;
    }, 200);
  });

  // ---- FILE INPUT DISPLAY ----
  document.querySelectorAll('input[type="file"]').forEach(function (input) {
    input.classList.add('form-control');
    input.addEventListener('change', function () {
      const label = this.nextElementSibling;
      if (label && label.tagName === 'LABEL') {
        const fileName = this.files[0] ? this.files[0].name : 'No file chosen';
        label.textContent = fileName;
      }
    });
  });

  // ---- NUMERIC INPUT FORMATTING ----
  document.querySelectorAll('input[name="amount"], input[name="monthly_cost"], input[name="yearly_cost"], input[name="project_cost"], input[name="budget"]').forEach(function(input) {
    input.addEventListener('input', function() {
      // Remove non-numeric except decimal
      this.value = this.value.replace(/[^0-9.]/g, '');
    });
  });

  // ---- RESPONSIVE TABLE SCROLL HINT ----
  document.querySelectorAll('.table-responsive').forEach(function (wrapper) {
    if (wrapper.scrollWidth > wrapper.clientWidth) {
      wrapper.style.borderBottom = '2px solid var(--primary)';
    }
  });

  // ---- PRINT SUPPORT ----
  window.printPage = function() { window.print(); };

  // ---- COPY TO CLIPBOARD ----
  window.copyToClipboard = function(text) {
    navigator.clipboard.writeText(text).then(function() {
      showToast('Copied to clipboard!', 'success');
    });
  };

  // ---- SHOW TOAST ----
  window.showToast = function(message, type = 'info') {
    const container = document.querySelector('.toast-container') || createToastContainer();
    const toastEl = document.createElement('div');
    toastEl.className = `toast show align-items-center text-bg-${type} border-0`;
    toastEl.innerHTML = `<div class="d-flex"><div class="toast-body">${message}</div><button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>`;
    container.appendChild(toastEl);
    const toast = new bootstrap.Toast(toastEl, { delay: 3500 });
    toast.show();
    toastEl.addEventListener('hidden.bs.toast', function() { toastEl.remove(); });
  };

  function createToastContainer() {
    const div = document.createElement('div');
    div.className = 'toast-container position-fixed top-0 end-0 p-3';
    div.style.zIndex = '9999';
    document.body.appendChild(div);
    return div;
  }

  // ---- WHATSAPP QUICK LINK ----
  window.openWhatsApp = function(number) {
    const clean = number.replace(/[^0-9]/g, '');
    window.open('https://wa.me/91' + clean, '_blank');
  };

  // ---- DATE DEFAULT TO TODAY ----
  document.querySelectorAll('input[type="date"]').forEach(function(input) {
    if (!input.value && input.hasAttribute('data-default-today')) {
      const today = new Date().toISOString().split('T')[0];
      input.value = today;
    }
  });

  // ---- AUTO-CALCULATE YEARLY FROM MONTHLY ----
  const monthlyInput = document.querySelector('input[name="monthly_cost"]');
  const yearlyInput = document.querySelector('input[name="yearly_cost"]');
  if (monthlyInput && yearlyInput) {
    monthlyInput.addEventListener('input', function() {
      const monthly = parseFloat(this.value) || 0;
      if (!yearlyInput.dataset.manual) {
        yearlyInput.value = (monthly * 12).toFixed(2);
      }
    });
    yearlyInput.addEventListener('input', function() {
      yearlyInput.dataset.manual = 'true';
    });
  }

  // ---- MOBILE: Close sidebar on nav click ----
  document.querySelectorAll('.sidebar-nav .nav-link').forEach(function(link) {
    link.addEventListener('click', function() {
      if (isMobile()) {
        sidebar.classList.remove('show');
        overlay.classList.remove('show');
      }
    });
  });

});
