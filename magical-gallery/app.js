const wallpapers = [
  {
    id: "anya-forger",
    title: "Anya Forger",
    image: "./images/wallpapers/anya-forger.png",
    resolution: "1920x1080",
    tags: ["spy-x-family", "cute", "anime"],
  },
  {
    id: "eren",
    title: "Eren Yeager",
    image: "./images/wallpapers/eren.png",
    resolution: "2560x1440",
    tags: ["aot", "attack-on-titan", "titan"],
  },
  {
    id: "frieren",
    title: "Frieren",
    image: "./images/wallpapers/frieren.png",
    resolution: "3840x2160",
    tags: ["frieren", "mage", "fantasy"],
  },
  {
    id: "jinwoo",
    title: "Sung Jinwoo",
    image: "./images/wallpapers/Jinwoo.png",
    resolution: "3840x2160",
    tags: ["solo-leveling", "monarch", "shadow"],
  },
  {
    id: "light",
    title: "Light Yagami",
    image: "./images/wallpapers/light.png",
    resolution: "1920x1080",
    tags: ["death-note", "kira", "smart"],
  },
  {
    id: "minato",
    title: "Minato Namikaze",
    image: "./images/wallpapers/minato.png",
    resolution: "2560x1440",
    tags: ["naruto", "hokage", "yellow-flash"],
  },
  {
    id: "naruto",
    title: "Naruto Uzumaki",
    image: "./images/wallpapers/naruto.png",
    resolution: "3840x2160",
    tags: ["ninja", "hokage", "heroes"],
  },
  {
    id: "saitama",
    title: "Saitama",
    image: "./images/wallpapers/one-punch-man.png",
    resolution: "1920x1080",
    tags: ["one-punch-man", "saitama", "hero"],
  },
  {
    id: "levi",
    title: "Levi Ackerman",
    image: "./images/wallpapers/levi-ackerman.png",
    resolution: "2560x1440",
    tags: ["aot", "captain", "scout-regiment"],
  },
];

const gallery = document.getElementById("gallery");
const countEl = document.getElementById("wallpaper-count");
const searchInput = document.getElementById("search-input");
const searchForm = document.getElementById("search-form");
const emptyState = document.getElementById("empty-state");

const downloadIcon = `
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none"
       stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
    <polyline points="7 10 12 15 17 10"></polyline>
    <line x1="12" x2="12" y1="15" y2="3"></line>
  </svg>`;

function escapeHtml(str) {
  return String(str).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[c]));
}

function renderCards(list) {
  gallery.innerHTML = list
    .map((w) => {
      const safeTitle = escapeHtml(w.title);
      const safeImage = escapeHtml(w.image);
      const safeRes = escapeHtml(w.resolution);
      const downloadName = `${w.id}.png`;
      const tagsHtml = w.tags
        .map((t) => `<span class="tag">${escapeHtml(t)}</span>`)
        .join("");
      return `
      <article class="card">
        <div class="card-image-wrap">
          <img src="${safeImage}" alt="${safeTitle}" loading="lazy" />
          <div class="resolution-badge">${safeRes}</div>
        </div>
        <div class="card-body">
          <div class="card-header">
            <h3 class="card-title">${safeTitle}</h3>
            <a class="download-btn" href="${safeImage}" download="${downloadName}" title="Download ${safeTitle}" aria-label="Download ${safeTitle}">
              ${downloadIcon}
            </a>
          </div>
          <div class="tags">${tagsHtml}</div>
        </div>
      </article>`;
    })
    .join("");

  countEl.textContent = list.length;
  emptyState.hidden = list.length !== 0;
}

function filterWallpapers(query) {
  const q = query.trim().toLowerCase();
  if (!q) return wallpapers;
  return wallpapers.filter((w) => {
    if (w.title.toLowerCase().includes(q)) return true;
    if (w.tags.some((t) => t.toLowerCase().includes(q))) return true;
    return false;
  });
}

function handleSearch() {
  const filtered = filterWallpapers(searchInput.value);
  renderCards(filtered);
}

searchInput.addEventListener("input", handleSearch);
searchForm.addEventListener("submit", (e) => {
  e.preventDefault();
  handleSearch();
});

document.getElementById("year").textContent = new Date().getFullYear();

renderCards(wallpapers);
