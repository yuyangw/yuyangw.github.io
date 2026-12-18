(() => {
  const root = document.documentElement;

  // 1. Theme toggle (persists preference; defaults to light or OS preference)
  const storedTheme = localStorage.getItem('theme');
  if (storedTheme === 'dark' || storedTheme === 'light') {
    root.setAttribute('data-theme', storedTheme);
  } else if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
    root.setAttribute('data-theme', 'dark');
  }

  const toggleBtn = document.getElementById('theme-toggle');
  if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      localStorage.setItem('theme', next);
    });
  }

  // 2. Subtle sticky nav border on scroll
  const nav = document.getElementById('site-nav');
  if (nav) {
    const onScroll = () => nav.classList.toggle('is-scrolled', window.scrollY > 8);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  // 3. BibTeX toggle + copy
  document.querySelectorAll('[data-bib-toggle]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const targetId = btn.getAttribute('data-bib-toggle');
      const panel = document.getElementById(targetId);
      if (!panel) return;
      const opening = panel.hidden;
      panel.hidden = !opening;
      btn.setAttribute('aria-expanded', String(opening));
    });
  });

  document.querySelectorAll('[data-bib-copy]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const targetId = btn.getAttribute('data-bib-copy');
      const code = document.getElementById(targetId);
      if (!code) return;
      try {
        await navigator.clipboard.writeText(code.textContent.trim());
        const prev = btn.textContent;
        btn.textContent = 'Copied';
        setTimeout(() => { btn.textContent = prev; }, 1400);
      } catch {
        const range = document.createRange();
        range.selectNodeContents(code);
        const sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
      }
    });
  });

  // 4. Category filter for All Publications
  const filterBtns = document.querySelectorAll('[data-filter]');
  const categoryGroups = document.querySelectorAll('.pub-category-group');

  filterBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const cat = btn.getAttribute('data-filter');
      filterBtns.forEach((b) => {
        const active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-pressed', String(active));
      });
      categoryGroups.forEach((group) => {
        group.hidden = cat !== 'all' && group.getAttribute('data-category-group') !== cat;
      });
    });
  });

  // 5. Figure Lightbox zoom
  const lightbox = document.getElementById('lightbox');
  const lbImg = document.getElementById('lightbox-img');
  const lbCaption = document.getElementById('lightbox-caption');

  const closeLightbox = () => {
    if (!lightbox) return;
    lightbox.hidden = true;
    document.body.style.overflow = '';
  };

  document.querySelectorAll('[data-zoom-src]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!lightbox || !lbImg || !lbCaption) return;
      lbImg.src = btn.getAttribute('data-zoom-src');
      lbImg.alt = btn.getAttribute('data-zoom-title') || '';
      lbCaption.textContent = btn.getAttribute('data-zoom-title') || '';
      lightbox.hidden = false;
      document.body.style.overflow = 'hidden';
    });
  });

  if (lightbox) {
    lightbox.addEventListener('click', (e) => {
      if (e.target === lightbox) closeLightbox();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !lightbox.hidden) closeLightbox();
    });
  }

  // 6. Gracefully refresh GitHub star counts (cached per session; falls back to baked-in counts)
  const formatStars = (n) => (n >= 1000 ? `${(n / 1000).toFixed(1)}k` : String(n));
  const starBadges = Array.from(document.querySelectorAll('[data-gh-stars]'));
  const repos = [...new Set(starBadges.map((el) => el.getAttribute('data-gh-stars')).filter(Boolean))];

  repos.forEach(async (repo) => {
    const cacheKey = `gh-stars:${repo}`;
    const apply = (count) => {
      const formatted = formatStars(count);
      starBadges
        .filter((el) => el.getAttribute('data-gh-stars') === repo)
        .forEach((el) => {
          const span = el.querySelector('.star-count');
          if (span) span.textContent = formatted;
        });
    };

    const cached = sessionStorage.getItem(cacheKey);
    if (cached) {
      const n = Number(cached);
      if (Number.isFinite(n) && n > 0) apply(n);
      return;
    }

    try {
      const res = await fetch(`https://api.github.com/repos/${repo}`, {
        headers: { Accept: 'application/vnd.github+json' },
      });
      if (!res.ok) return;
      const data = await res.json();
      if (typeof data.stargazers_count === 'number' && data.stargazers_count > 0) {
        sessionStorage.setItem(cacheKey, String(data.stargazers_count));
        apply(data.stargazers_count);
      }
    } catch {
      // Offline or rate-limited: keep baked-in static count silently
    }
  });
})();
