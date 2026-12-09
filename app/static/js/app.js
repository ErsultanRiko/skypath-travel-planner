// Клиентский модуль SkyPath Travel Platform

const SEASON_LABELS = {
  summer: "Лето",
  winter: "Зима",
  spring: "Весна",
  autumn: "Осень",
  all_year: "Круглый год"
};

const DIFFICULTY_LABELS = {
  easy: "Комфорт",
  moderate: "Умеренный",
  active: "Активный"
};

const SVG_ICONS = {
  heartOutline: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>`,
  heartFilled: `<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>`,
  user: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>`,
  star: `<svg width="14" height="14" viewBox="0 0 24 24" fill="#D97706" stroke="#D97706" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>`,
  starPick: `<svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>`
};

function getInitials(fullName) {
  if (!fullName) return "П";
  const parts = fullName.trim().split(/\s+/);
  if (parts.length >= 2) {
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }
  return parts[0].slice(0, 2).toUpperCase();
}

function renderUserAvatar(fullName, avatarUrl, size = 38) {
  const initials = getInitials(fullName);
  const fontSize = Math.max(11, Math.round(size * 0.36));
  if (avatarUrl) {
    return `<img src="${avatarUrl}" alt="${fullName || 'Аватар'}" class="user-avatar-img" style="width:${size}px; height:${size}px;" onerror="this.style.display='none'; this.nextElementSibling.style.display='inline-flex';"><span class="user-avatar-fallback" style="display:none; width:${size}px; height:${size}px; font-size:${fontSize}px;">${initials}</span>`;
  }
  return `<span class="user-avatar-fallback" style="width:${size}px; height:${size}px; font-size:${fontSize}px;">${initials}</span>`;
}

function renderStars(count) {
  let out = "";
  for (let i = 0; i < count; i++) {
    out += SVG_ICONS.star;
  }
  return `<span style="display:inline-flex; align-items:center; gap:2px;">${out}</span>`;
}

function formatPrice(val) {
  return new Intl.NumberFormat("ru-RU").format(Math.round(val)) + " ₸";
}

function getToken() {
  return localStorage.getItem("skypath_token");
}

function setAuth(token, user) {
  localStorage.setItem("skypath_token", token);
  localStorage.setItem("skypath_user", JSON.stringify(user));
}

function clearAuth() {
  localStorage.removeItem("skypath_token");
  localStorage.removeItem("skypath_user");
}

function getStoredUser() {
  try {
    const raw = localStorage.getItem("skypath_user");
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function toggleMobileNav() {
  const menu = document.getElementById("nav-collapse");
  if (menu) {
    menu.classList.toggle("open");
  }
}

async function apiFetch(url, options = {}) {
  const token = getToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const resp = await fetch(url, { ...options, headers });
  if (resp.status === 204) {
    return null;
  }
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    let msg = "Ошибка выполнения запроса";
    if (typeof data.detail === "string") {
      msg = data.detail;
    } else if (Array.isArray(data.detail)) {
      msg = data.detail.map(e => `${e.loc?.slice(-1)[0] || "поле"}: ${e.msg}`).join("; ");
    }
    throw new Error(msg);
  }
  return data;
}

function showToast(message, type = "info") {
  const el = document.getElementById("global-toast");
  if (!el) return;
  el.textContent = message;
  el.className = `toast show ${type}`;
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => {
    el.classList.remove("show");
  }, 3600);
}

async function updateNavbarState() {
  const user = getStoredUser();
  const authArea = document.getElementById("nav-auth-area");
  const adminLink = document.getElementById("nav-admin-link");
  const cartBadge = document.getElementById("nav-cart-count");

  let unreadCount = 0;
  if (getToken()) {
    try {
      const uRes = await apiFetch("/api/support/unread-count");
      unreadCount = uRes.unread_count || 0;
    } catch {}
  }

  if (adminLink) {
    if (user && user.role === "admin") {
      adminLink.style.display = "inline-flex";
      adminLink.innerHTML = unreadCount > 0
        ? `Админ-панель <span class="cart-pill">${unreadCount}</span>`
        : `Админ-панель`;
    } else {
      adminLink.style.display = "none";
    }
  }

  if (authArea) {
    if (user) {
      const displayName = user.role === "admin" ? "Администратор" : user.full_name.split(" ")[0];
      const msgBadge = (user.role !== "admin" && unreadCount > 0)
        ? `<span class="cart-pill" title="Новые сообщения от поддержки">${unreadCount}</span>`
        : "";
      authArea.innerHTML = `
        <a href="/profile" class="user-chip" title="${user.full_name}">${renderUserAvatar(user.full_name, user.avatar_url, 24)}<span>${displayName}</span>${msgBadge}</a>
        <button onclick="logoutUser()" class="btn btn-outline btn-sm">Выйти</button>
      `;
    } else {
      authArea.innerHTML = `<a href="/login" class="btn btn-primary btn-sm">Войти</a>`;
    }
  }

  if (cartBadge && getToken()) {
    try {
      const cart = await apiFetch("/api/cart/");
      cartBadge.textContent = cart.total_items;
      cartBadge.style.display = cart.total_items > 0 ? "inline-block" : "none";
    } catch {
      cartBadge.style.display = "none";
    }
  }
}

async function logoutUser() {
  try {
    await apiFetch("/api/auth/logout", { method: "POST" });
  } catch {}
  clearAuth();
  window.location.href = "/login";
}

async function quickAddToPlan(destinationId, price, title) {
  if (!getToken()) {
    showToast("Войдите в аккаунт, чтобы добавлять направления в план поездки", "error");
    setTimeout(() => { window.location.href = "/login"; }, 900);
    return;
  }
  const dt = new Date();
  dt.setDate(dt.getDate() + 14);
  const defaultDate = dt.toISOString().split("T")[0];

  try {
    const res = await apiFetch("/api/cart/items", {
      method: "POST",
      body: JSON.stringify({
        destination_id: destinationId,
        travelers_count: 1,
        start_date: defaultDate,
        notes: "Добавлено из каталога направлений"
      })
    });
    const cartBadge = document.getElementById("nav-cart-count");
    if (cartBadge) {
      cartBadge.textContent = res.total_items;
      cartBadge.style.display = "inline-block";
    }
    showToast(`Направление «${title}» добавлено в план поездки`, "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function toggleFavoriteCard(destinationId, btnEl) {
  if (!getToken()) {
    showToast("Войдите в систему, чтобы сохранять направления в избранное", "error");
    return;
  }
  try {
    const res = await apiFetch(`/api/social/favorites/${destinationId}`, { method: "POST" });
    if (btnEl) {
      btnEl.classList.toggle("active", res.is_favorite);
      btnEl.innerHTML = res.is_favorite ? SVG_ICONS.heartFilled : SVG_ICONS.heartOutline;
    }
    showToast(res.message, "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", updateNavbarState);
