"use strict";

const state = {
  data: null,
  languageColors: new Map(),
  query: "",
  category: "all",
  tag: "",
  language: "",
  sort: "stars",
};

const LANGUAGE_ALIASES = {
  viml: "vim script",
};

const els = {
  stats: document.getElementById("stats"),
  search: document.getElementById("search"),
  language: document.getElementById("language"),
  sort: document.getElementById("sort"),
  categories: document.getElementById("categories"),
  tagbar: document.getElementById("tagbar"),
  tags: document.getElementById("tags"),
  summaryText: document.getElementById("summary-text"),
  clear: document.getElementById("clear"),
  results: document.getElementById("results"),
  error: document.getElementById("error"),
};

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function formatNumber(value) {
  return Number(value || 0).toLocaleString("en-US");
}

function formatStars(value) {
  const stars = Number(value || 0);
  if (stars < 1000) return String(stars);
  const k = stars / 1000;
  return (k >= 10 ? Math.round(k) : Math.round(k * 10) / 10) + "k";
}

function formatDate(iso) {
  return typeof iso === "string" ? iso.slice(0, 10) : "";
}

function languageColor(language) {
  if (!language) return "";
  const key = language.toLowerCase();
  return state.languageColors.get(LANGUAGE_ALIASES[key] || key) || "";
}

function categoryList() {
  const data = state.data;
  const known = new Map();
  for (const category of data.taxonomy || []) known.set(category.slug, category);
  for (const repo of data.repos) {
    if (!known.has(repo.category)) {
      known.set(repo.category, { slug: repo.category, name: repo.category, description: "" });
    }
  }
  const counts = new Map();
  for (const repo of data.repos) counts.set(repo.category, (counts.get(repo.category) || 0) + 1);
  return [...known.values()]
    .filter((category) => (counts.get(category.slug) || 0) > 0)
    .map((category) => ({ ...category, count: counts.get(category.slug) || 0 }));
}

function tagCounts() {
  const counts = new Map();
  for (const repo of state.data.repos) {
    for (const tag of repo.tags || []) counts.set(tag, (counts.get(tag) || 0) + 1);
  }
  return counts;
}

function buildLanguageOptions() {
  const counts = new Map();
  for (const repo of state.data.repos) {
    if (repo.language) counts.set(repo.language, (counts.get(repo.language) || 0) + 1);
  }
  const languages = [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  for (const [language, count] of languages) {
    const option = el("option", "", `${language} (${formatNumber(count)})`);
    option.value = language;
    els.language.append(option);
  }
}

function buildCategoryChips() {
  els.categories.replaceChildren();
  const all = el("button", "chip");
  all.type = "button";
  all.dataset.category = "all";
  all.append(el("span", "", "All"), el("span", "chip-count", formatNumber(state.data.repos.length)));
  els.categories.append(all);
  for (const category of categoryList()) {
    const button = el("button", "chip");
    button.type = "button";
    button.dataset.category = category.slug;
    button.append(el("span", "", category.name), el("span", "chip-count", formatNumber(category.count)));
    els.categories.append(button);
  }
  els.categories.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-category]");
    if (!button) return;
    state.category = button.dataset.category;
    render();
  });
}

function buildTagChips() {
  const counts = tagCounts();
  const tags = [...counts.entries()]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, 60)
    .map(([tag]) => tag);
  if (state.tag && !tags.includes(state.tag)) tags.unshift(state.tag);
  els.tags.replaceChildren();
  els.tagbar.hidden = tags.length === 0;
  for (const tag of tags) {
    const button = el("button", "chip");
    button.type = "button";
    button.dataset.tag = tag;
    button.append(el("span", "", tag), el("span", "chip-count", formatNumber(counts.get(tag) || 0)));
    els.tags.append(button);
  }
}

function matchesQuery(repo, query) {
  if (!query) return true;
  const haystack = [
    repo.full_name,
    repo.description,
    repo.language,
    ...(repo.topics || []),
    ...(repo.tags || []),
  ]
    .join(" ")
    .toLowerCase();
  return haystack.includes(query);
}

function filteredRepos() {
  const query = state.query.trim().toLowerCase();
  const repos = state.data.repos.filter((repo) => {
    if (state.category !== "all" && repo.category !== state.category) return false;
    if (state.tag && !(repo.tags || []).includes(state.tag)) return false;
    if (state.language && repo.language !== state.language) return false;
    return matchesQuery(repo, query);
  });
  const byName = (a, b) => a.full_name.localeCompare(b.full_name);
  const byStars = (a, b) => Number(b.stars || 0) - Number(a.stars || 0) || byName(a, b);
  if (state.sort === "name") repos.sort(byName);
  else if (state.sort === "starred") {
    repos.sort((a, b) => String(b.starred_at || "").localeCompare(String(a.starred_at || "")) || byStars(a, b));
  } else if (state.sort === "pushed") {
    repos.sort((a, b) => String(b.pushed_at || "").localeCompare(String(a.pushed_at || "")) || byStars(a, b));
  } else {
    repos.sort(byStars);
  }
  return repos;
}

function renderTagButtons(container, tags) {
  for (const tag of tags || []) {
    const button = el("button", "tag-button", tag);
    button.type = "button";
    button.dataset.tag = tag;
    button.title = `Filter by tag: ${tag}`;
    button.addEventListener("click", () => {
      state.tag = state.tag === tag ? "" : tag;
      buildTagChips();
      render();
    });
    container.append(button);
  }
}

function renderCard(repo) {
  const card = el("article", "repo");

  const top = el("div", "repo-top");
  const link = el("a", "repo-name");
  link.href = repo.html_url || `https://github.com/${repo.full_name}`;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  const name = repo.full_name || "";
  const slash = name.indexOf("/");
  if (slash > -1) {
    link.append(el("span", "repo-owner", name.slice(0, slash + 1)));
    link.append(document.createTextNode(name.slice(slash + 1)));
  } else {
    link.textContent = name;
  }
  top.append(link);

  const stars = el("span", "repo-stars", `★ ${formatStars(repo.stars)}`);
  stars.title = `${formatNumber(repo.stars)} stars`;
  top.append(stars);
  card.append(top);

  const description = repo.description || "No description";
  card.append(el("p", `repo-desc${repo.description ? "" : " empty"}`, description));

  const meta = el("div", "repo-meta");
  if (repo.language) {
    const language = el("span", "lang");
    const dot = el("span", "lang-dot");
    dot.setAttribute("aria-hidden", "true");
    const color = languageColor(repo.language);
    if (color) dot.style.backgroundColor = color;
    language.append(dot);
    language.append(document.createTextNode(repo.language));
    meta.append(language);
  }
  if (repo.archived) {
    meta.append(el("span", "badge", "Archived"));
  }
  if (repo.starred_at) {
    const starred = el("time", "meta-date", `starred ${formatDate(repo.starred_at)}`);
    starred.dateTime = repo.starred_at;
    starred.title = `Starred on ${repo.starred_at}`;
    meta.append(starred);
  }
  if (repo.pushed_at) {
    const pushed = el("time", "meta-date", `pushed ${formatDate(repo.pushed_at)}`);
    pushed.dateTime = repo.pushed_at;
    pushed.title = `Last push on ${repo.pushed_at}`;
    meta.append(pushed);
  }
  if (meta.childNodes.length) card.append(meta);

  if (repo.tags && repo.tags.length) {
    const tagRow = el("div", "repo-tags");
    renderTagButtons(tagRow, repo.tags);
    card.append(tagRow);
  }
  return card;
}

function updateControls() {
  for (const chip of els.categories.querySelectorAll("button[data-category]")) {
    chip.setAttribute("aria-pressed", String(chip.dataset.category === state.category));
  }
  for (const chip of els.tags.querySelectorAll("button[data-tag]")) {
    chip.setAttribute("aria-pressed", String(chip.dataset.tag === state.tag));
  }
  els.language.value = state.language;
  els.sort.value = state.sort;
}

function render() {
  if (!state.data) return;
  updateControls();
  const repos = filteredRepos();
  const total = state.data.repos.length;
  const activeFilters = Boolean(state.query.trim() || state.category !== "all" || state.tag || state.language);
  els.summaryText.textContent = `${formatNumber(repos.length)} of ${formatNumber(total)} repositories`;
  els.clear.hidden = !activeFilters;

  const grouped = new Map();
  for (const repo of repos) {
    if (!grouped.has(repo.category)) grouped.set(repo.category, []);
    grouped.get(repo.category).push(repo);
  }

  const fragment = document.createDocumentFragment();
  const categories = categoryList();
  for (const category of categories) {
    const items = grouped.get(category.slug);
    if (!items || !items.length) continue;
    const section = el("section", "category");
    section.id = `cat-${category.slug}`;
    const head = el("div", "category-head");
    head.append(el("h2", "", category.name));
    head.append(el("span", "category-count", `${formatNumber(items.length)} ${items.length === 1 ? "repository" : "repositories"}`));
    if (category.description) head.append(el("p", "category-desc", category.description));
    section.append(head);
    const grid = el("div", "repo-grid");
    for (const repo of items) grid.append(renderCard(repo));
    section.append(grid);
    fragment.append(section);
  }
  if (!repos.length) {
    fragment.append(el("p", "summary", "No repositories match these filters."));
  }
  els.results.replaceChildren(fragment);
}

function clearFilters() {
  state.query = "";
  state.category = "all";
  state.tag = "";
  state.language = "";
  els.search.value = "";
  buildTagChips();
  render();
}

function setup() {
  const data = state.data;
  const updated = formatDate(data.generated_at);
  const categoryCount = categoryList().length;
  els.stats.textContent = `${formatNumber(data.repos.length)} repositories · ${formatNumber(categoryCount)} categories${updated ? ` · updated ${updated}` : ""}`;
  buildLanguageOptions();
  buildCategoryChips();
  buildTagChips();

  let searchTimer = 0;
  els.search.addEventListener("input", () => {
    window.clearTimeout(searchTimer);
    searchTimer = window.setTimeout(() => {
      state.query = els.search.value;
      render();
    }, 100);
  });
  els.language.addEventListener("change", () => {
    state.language = els.language.value;
    render();
  });
  els.sort.addEventListener("change", () => {
    state.sort = els.sort.value;
    render();
  });
  els.tags.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-tag]");
    if (!button) return;
    state.tag = state.tag === button.dataset.tag ? "" : button.dataset.tag;
    buildTagChips();
    render();
  });
  els.clear.addEventListener("click", clearFilters);
  render();
}

async function init() {
  try {
    const [response, colorResponse] = await Promise.all([
      fetch("./stars.json", { cache: "no-cache" }),
      fetch("./language-colors.json", { cache: "no-cache" }).catch(() => null),
    ]);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (!data || !Array.isArray(data.repos)) throw new Error("unexpected stars.json shape");
    if (colorResponse && colorResponse.ok) {
      try {
        const colors = await colorResponse.json();
        state.languageColors = new Map(
          Object.entries(colors).map(([name, color]) => [name.toLowerCase(), color])
        );
      } catch (_error) {
        state.languageColors = new Map();
      }
    }
    state.data = data;
    setup();
  } catch (error) {
    els.stats.textContent = "Could not load stars.json";
    els.error.hidden = false;
    els.error.textContent = `Could not load the repository list: ${error.message}`;
    els.results.replaceChildren();
    els.clear.hidden = true;
    els.summaryText.textContent = "";
  }
}

init();
