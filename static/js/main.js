document.addEventListener('DOMContentLoaded', () => {
  const navbar = document.querySelector('.navbar');
  const onScroll = () => {
    if (!navbar) return;
    navbar.classList.toggle('nav-scrolled', window.scrollY > 24);
  };
  onScroll();
  window.addEventListener('scroll', onScroll);

  const hero = document.getElementById('hero');
  const backLayer = document.querySelector('.hero-layer-back');
  if (hero && backLayer) {
    hero.addEventListener('mousemove', (e) => {
      const rect = hero.getBoundingClientRect();
      const x = (e.clientX - rect.left) / rect.width - 0.5;
      const y = (e.clientY - rect.top) / rect.height - 0.5;
      backLayer.style.transform = `scale(1.12) translate(${x * 16}px, ${y * 10}px)`;
    });
  }

  const particleRoot = document.getElementById('heroParticles');
  if (particleRoot) {
    const frag = document.createDocumentFragment();
    for (let i = 0; i < 70; i += 1) {
      const dot = document.createElement('span');
      const size = Math.random() * 2.8 + 1;
      dot.style.position = 'absolute';
      dot.style.width = `${size}px`;
      dot.style.height = `${size}px`;
      dot.style.borderRadius = '50%';
      dot.style.left = `${Math.random() * 100}%`;
      dot.style.top = `${Math.random() * 100}%`;
      dot.style.opacity = String(Math.random() * 0.75 + 0.2);
      dot.style.background = Math.random() > 0.5 ? '#00D4FF' : '#0066FF';
      dot.style.boxShadow = `0 0 ${Math.random() * 12 + 4}px ${dot.style.background}`;
      dot.style.animation = `floatDot ${Math.random() * 10 + 8}s ease-in-out ${Math.random() * 4}s infinite`;
      frag.appendChild(dot);
    }
    particleRoot.appendChild(frag);

    const style = document.createElement('style');
    style.textContent = `
      @keyframes floatDot {
        0%, 100% { transform: translateY(0px) translateX(0px); }
        50% { transform: translateY(-12px) translateX(8px); }
      }
    `;
    document.head.appendChild(style);
  }

  const revealEls = document.querySelectorAll('[data-reveal]');
  if (revealEls.length) {
    const revealObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          revealObserver.unobserve(entry.target);
        }
      });
    }, { threshold: 0.18 });

    revealEls.forEach((el) => revealObserver.observe(el));
  }

  const counters = document.querySelectorAll('.counter');
  if (counters.length) {
    const runCounter = (counter) => {
      const target = Number(counter.dataset.target || 0);
      let current = 0;
      const step = Math.max(1, Math.ceil(target / 40));
      const tick = () => {
        current += step;
        if (current >= target) {
          counter.textContent = target;
          return;
        }
        counter.textContent = current;
        requestAnimationFrame(tick);
      };
      tick();
    };

    const counterObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          runCounter(entry.target);
          counterObserver.unobserve(entry.target);
        }
      });
    }, { threshold: 0.6 });

    counters.forEach((counter) => counterObserver.observe(counter));
  }

  document.querySelectorAll('[data-tilt-card]').forEach((card) => {
    card.addEventListener('mousemove', (e) => {
      const rect = card.getBoundingClientRect();
      const x = (e.clientX - rect.left) / rect.width;
      const y = (e.clientY - rect.top) / rect.height;
      const rotateX = (0.5 - y) * 10;
      const rotateY = (x - 0.5) * 10;
      card.style.transform = `perspective(800px) rotateX(${rotateX}deg) rotateY(${rotateY}deg)`;
    });
    card.addEventListener('mouseleave', () => {
      card.style.transform = 'perspective(800px) rotateX(0) rotateY(0)';
    });
  });

  document.querySelectorAll('.js-confirm-cancel').forEach((button) => {
    button.addEventListener('click', (e) => {
      if (!window.confirm('Cancel this trip? This will mark it as cancelled.')) {
        e.preventDefault();
      }
    });
  });

  const inviteChecks = document.querySelectorAll('.invite-user-check');
  const inviteCount = document.querySelector('[data-invite-count]');
  const inviteSelectAllButton = document.querySelector('[data-invite-select-all]');
  if (inviteChecks.length && inviteCount) {
    const syncInviteCount = () => {
      const selected = Array.from(inviteChecks).filter((check) => check.checked).length;
      inviteCount.textContent = String(selected);
      if (inviteSelectAllButton) {
        inviteSelectAllButton.textContent = selected === inviteChecks.length ? 'Clear All' : 'Select All';
      }
    };

    inviteChecks.forEach((check) => check.addEventListener('change', syncInviteCount));
    if (inviteSelectAllButton) {
      inviteSelectAllButton.addEventListener('click', () => {
        const shouldSelectAll = Array.from(inviteChecks).some((check) => !check.checked);
        inviteChecks.forEach((check) => {
          check.checked = shouldSelectAll;
        });
        syncInviteCount();
      });
    }
    syncInviteCount();
  }
});
