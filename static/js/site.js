document.addEventListener('DOMContentLoaded', () => {
    const menu = document.querySelector('[data-menu]');
    const links = document.querySelector('[data-nav-links]');

    if (menu && links) {
        menu.addEventListener('click', () => {
            links.classList.toggle('open');
            menu.setAttribute('aria-expanded', links.classList.contains('open'));
        });
    }

    document.querySelectorAll('[data-filter]').forEach((button) => {
        button.addEventListener('click', () => {
            document.querySelectorAll('[data-filter]').forEach((item) => item.classList.remove('active'));
            button.classList.add('active');
            const filter = button.dataset.filter;
            document.querySelectorAll('[data-package]').forEach((card) => {
                card.hidden = filter !== 'all' && card.dataset.category !== filter;
            });
        });
    });

    const revealObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) entry.target.classList.add('visible');
        });
    }, {threshold: 0.08});
    document.querySelectorAll('.reveal').forEach((item) => revealObserver.observe(item));

    document.querySelectorAll('[data-close-payment]').forEach((button) => {
        button.addEventListener('click', () => {
            document.querySelector('.payment-backdrop')?.remove();
            document.body.classList.remove('no-scroll');
        });
    });
    if (document.querySelector('.payment-backdrop')) document.body.classList.add('no-scroll');

    const slider = document.querySelector('[data-home-slider]');
    if (slider) {
        const slides = [...slider.querySelectorAll('[data-slide]')];
        const current = slider.querySelector('[data-slider-current]');
        const previousButton = slider.querySelector('[data-slider-prev]');
        const nextButton = slider.querySelector('[data-slider-next]');
        let activeIndex = 0;
        let timer = null;

        const showSlide = (index) => {
            if (!slides.length) return;
            activeIndex = (index + slides.length) % slides.length;
            slides.forEach((slide, slideIndex) => {
                slide.classList.toggle('is-active', slideIndex === activeIndex);
                slide.setAttribute('aria-hidden', slideIndex === activeIndex ? 'false' : 'true');
            });
            if (current) current.textContent = String(activeIndex + 1).padStart(2, '0');
        };

        const restartTimer = () => {
            window.clearInterval(timer);
            if (slides.length > 1 && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
                timer = window.setInterval(() => showSlide(activeIndex + 1), Math.max(2, Number(window.STUDIO_SETTINGS?.sliderSeconds || 6)) * 1000);
            }
        };

        previousButton?.addEventListener('click', (event) => {
            event.preventDefault();
            showSlide(activeIndex - 1);
            restartTimer();
        });
        nextButton?.addEventListener('click', (event) => {
            event.preventDefault();
            showSlide(activeIndex + 1);
            restartTimer();
        });

        showSlide(0);
        restartTimer();
    }
});


// Classy editorial motion: progressive enhancement only.
document.addEventListener('DOMContentLoaded', () => {
    if (window.STUDIO_SETTINGS?.animationEnabled === false || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    document.documentElement.classList.add('motion-ready');
    document.querySelectorAll('.card, .package-card, .home-portfolio-item, .payment-option').forEach((card) => {
        card.addEventListener('pointermove', (event) => {
            const rect = card.getBoundingClientRect();
            card.style.setProperty('--mx', `${event.clientX - rect.left}px`);
            card.style.setProperty('--my', `${event.clientY - rect.top}px`);
        });
    });
});


document.addEventListener('DOMContentLoaded', () => {
  const nav = document.querySelector('.nav');
  const syncNav = () => nav?.classList.toggle('nav-scrolled', window.scrollY > 40);
  syncNav();
  window.addEventListener('scroll', syncNav, {passive:true});
});
