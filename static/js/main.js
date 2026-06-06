/* ═══════════════════════════════════════════════════════
   ShopVista E-Commerce — Main JavaScript
   ═══════════════════════════════════════════════════════ */

document.addEventListener('DOMContentLoaded', function () {

  // ──────────────────────────────────────────────────
  // Auto-dismiss alerts after 5 seconds
  // ──────────────────────────────────────────────────
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(function (alert) {
    setTimeout(function () {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // ──────────────────────────────────────────────────
  // Quantity input: prevent negative / zero values
  // ──────────────────────────────────────────────────
  const qtyInputs = document.querySelectorAll('input[type="number"][name="quantity"]');
  qtyInputs.forEach(function (input) {
    input.addEventListener('change', function () {
      const min = parseInt(this.min) || 1;
      const max = parseInt(this.max) || 9999;
      let val = parseInt(this.value) || 1;
      if (val < min) val = min;
      if (val > max) val = max;
      this.value = val;
    });
  });

  // ──────────────────────────────────────────────────
  // Navbar scroll: add shadow on scroll
  // ──────────────────────────────────────────────────
  const navbar = document.getElementById('mainNavbar');
  if (navbar) {
    window.addEventListener('scroll', function () {
      if (window.scrollY > 20) {
        navbar.style.boxShadow = '0 4px 30px rgba(0,0,0,0.4)';
      } else {
        navbar.style.boxShadow = '0 2px 20px rgba(0,0,0,0.3)';
      }
    });
  }

  // ──────────────────────────────────────────────────
  // Animate cards on scroll (Intersection Observer)
  // ──────────────────────────────────────────────────
  const cards = document.querySelectorAll('.product-card, .order-card, .review-card');
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.style.opacity = '1';
          entry.target.style.transform = 'translateY(0)';
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1 });

    cards.forEach(function (card) {
      card.style.opacity = '0';
      card.style.transform = 'translateY(20px)';
      card.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
      observer.observe(card);
    });
  }

  // ──────────────────────────────────────────────────
  // Review star rating: interactive star selection
  // ──────────────────────────────────────────────────
  const ratingStars = document.querySelectorAll('.rating-input-star');
  ratingStars.forEach(function (star) {
    star.addEventListener('mouseover', function () {
      const val = parseInt(this.dataset.value);
      ratingStars.forEach(function (s) {
        s.classList.toggle('hovered', parseInt(s.dataset.value) <= val);
      });
    });
    star.addEventListener('mouseout', function () {
      ratingStars.forEach(function (s) { s.classList.remove('hovered'); });
    });
  });

  // ──────────────────────────────────────────────────
  // Image preview on product upload (admin / form)
  // ──────────────────────────────────────────────────
  const imgInput = document.getElementById('id_image');
  const imgPreview = document.getElementById('image-preview');
  if (imgInput && imgPreview) {
    imgInput.addEventListener('change', function () {
      const file = this.files[0];
      if (file) {
        const reader = new FileReader();
        reader.onload = function (e) {
          imgPreview.src = e.target.result;
          imgPreview.style.display = 'block';
        };
        reader.readAsDataURL(file);
      }
    });
  }

});
