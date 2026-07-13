/* ── State ─────────────────────────────────────────────────── */
let selectedTracks = new Map(); // uri -> track data
let currentAudio = null;
let activeGenreFilter = null;
let allSavedTracks = [];
let allLocalTracks = [];
let allDiscoveryTracks = [];
let albumViewEnabled = false;
let statsLoaded = false;

/* ── Genre grouping ────────────────────────────────────────── */
const GENRE_GROUPS = {
  "Metal":      ["metal", "doom", "sludge", "grindcore", "thrash", "stoner", "drone metal", "black", "death", "heavy"],
  "Rock":       ["rock", "indie", "alternative", "punk", "post-rock", "math rock", "prog", "shoegaze", "grunge", "emo", "hardcore", "post-hardcore"],
  "Jazz":       ["jazz", "fusion", "bebop", "swing", "soul jazz", "bossa"],
  "Ambient":    ["ambient", "drone", "experimental", "dark ambient", "new age", "neo-classical", "modern classical"],
  "Electronic": ["electronic", "techno", "idm", "synthwave", "darkwave", "industrial", "noise", "electronica"],
  "Folk":       ["folk", "acoustic", "singer-songwriter", "country", "bluegrass", "blues", "americana"],
  "Hip-Hop":    ["hip hop", "rap", "trap", "drill", "grime", "boom bap"],
  "R&B":        ["r&b", "soul", "neo soul", "motown"],
  "Classical":  ["classical", "orchestra", "symphony", "chamber", "baroque"],
};

function getGenreGroups(genres) {
  const groups = new Set();
  for (const g of genres) {
    const lower = g.toLowerCase();
    for (const [group, keywords] of Object.entries(GENRE_GROUPS)) {
      if (keywords.some(k => lower.includes(k))) {
        groups.add(group);
      }
    }
  }
  return [...groups];
}

/* ── Init ──────────────────────────────────────────────────── */
document.addEventListener("DOMContentLoaded", async () => {
  handleAuthCallback();
  await checkAuth();
  setupTabs();
});

function handleAuthCallback() {
  const params = new URLSearchParams(window.location.search);
  if (params.get("auth") === "error") {
    showToast("Spotify login failed. Please try again.", true);
  }
  if (params.has("auth")) {
    history.replaceState({}, "", "/");
  }
}

async function checkAuth() {
  try {
    const res = await fetch("/auth/status");
    const data = await res.json();
    if (data.authenticated) {
      showApp();
    } else {
      showLoginScreen();
    }
  } catch {
    showLoginScreen();
  }
}

function showApp() {
  document.getElementById("login-screen").classList.add("hidden");
  document.getElementById("app").classList.remove("hidden");
  document.getElementById("auth-btn").classList.add("hidden");
  document.getElementById("logout-btn").classList.remove("hidden");
  loadRecommendations();
  loadConcerts();
}

function showLoginScreen() {
  document.getElementById("login-screen").classList.remove("hidden");
  document.getElementById("app").classList.add("hidden");
  document.getElementById("auth-btn").classList.remove("hidden");
  document.getElementById("logout-btn").classList.add("hidden");
}

async function logout() {
  await fetch("/auth/logout");
  selectedTracks.clear();
  showLoginScreen();
}

/* ── Tabs ──────────────────────────────────────────────────── */
function setupTabs() {
  document.querySelectorAll(".tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
      document.querySelectorAll(".tab-content").forEach(c => c.classList.add("hidden"));
      tab.classList.add("active");
      document.getElementById(`tab-${tab.dataset.tab}`).classList.remove("hidden");

      if (tab.dataset.tab === "stats" && !statsLoaded) {
        loadStats();
      }
    });
  });
}

/* ── Recommendations ───────────────────────────────────────── */
async function loadRecommendations() {
  const loading = document.getElementById("rec-loading");
  const content = document.getElementById("rec-content");
  const error   = document.getElementById("rec-error");

  loading.classList.remove("hidden");
  content.classList.add("hidden");
  error.classList.add("hidden");

  try {
    const res = await fetch("/recommendations/");
    if (!res.ok) throw new Error();
    const data = await res.json();

    allSavedTracks = data.recommendations || [];
    allLocalTracks = data.local_library_recommendations || [];
    allDiscoveryTracks = data.discovery_recommendations || [];
    activeGenreFilter = null;
    albumViewEnabled = false;
    document.getElementById("album-view-btn").textContent = "Album View";

    buildGenreFilters([...allSavedTracks, ...allLocalTracks, ...allDiscoveryTracks]);
    renderRecommendations(allSavedTracks);
    renderArtists(data.top_artists || []);
    renderLocalLibraryTracks(allLocalTracks);
    renderDiscoveryTracks(allDiscoveryTracks);

    const stats = data.local_library_stats || {};
    document.getElementById("rec-subtitle").textContent =
      `Based on ${(data.recently_played || []).length} recent tracks, ${data.saved_album_count || 0} saved albums` +
      (stats.total_artists ? `, and ${stats.total_artists} local library artists` : "");

    const localLabel = document.getElementById("local-rec-label");
    const localSub = document.getElementById("local-rec-subtitle");
    if (!stats.mounted) {
      localLabel.textContent = "From Your Local Collection (not mounted)";
      localSub.textContent = "Mount /mnt/plex-music to enable local library recommendations.";
    } else {
      localLabel.textContent = "From Your Local Collection";
      localSub.textContent = `${stats.total_artists} artists scanned — showing a random sample each refresh`;
    }

    loading.classList.add("hidden");
    content.classList.remove("hidden");

    // Non-blocking loads for additional sections
    loadHemlok();
    loadPlaylists();
  } catch {
    loading.classList.add("hidden");
    error.classList.remove("hidden");
  }
}

/* ── Genre filters ─────────────────────────────────────────── */
function buildGenreFilters(allTracks) {
  const container = document.getElementById("genre-filters");
  container.innerHTML = "";

  const groupCounts = {};
  for (const track of allTracks) {
    for (const group of getGenreGroups(track.genres || [])) {
      groupCounts[group] = (groupCounts[group] || 0) + 1;
    }
  }

  const presentGroups = Object.keys(GENRE_GROUPS).filter(g => groupCounts[g]);
  if (!presentGroups.length) return;

  const allBtn = document.createElement("button");
  allBtn.className = "genre-chip active";
  allBtn.textContent = "All";
  allBtn.onclick = () => setGenreFilter(null, allBtn);
  container.appendChild(allBtn);

  for (const group of presentGroups) {
    const btn = document.createElement("button");
    btn.className = "genre-chip";
    btn.textContent = `${group} (${groupCounts[group]})`;
    btn.onclick = () => setGenreFilter(group, btn);
    container.appendChild(btn);
  }
}

function setGenreFilter(group, btn) {
  activeGenreFilter = group;
  document.querySelectorAll(".genre-chip").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  renderRecommendations(filterByGenre(allSavedTracks));
  renderLocalLibraryTracks(filterByGenre(allLocalTracks));
  renderDiscoveryTracks(filterByGenre(allDiscoveryTracks));
}

function filterByGenre(tracks) {
  if (!activeGenreFilter) return tracks;
  return tracks.filter(t => getGenreGroups(t.genres || []).includes(activeGenreFilter));
}

/* ── Track card helper ─────────────────────────────────────── */
function trackCardHTML(track, badgeHTML = "") {
  const openLink = track.id
    ? `<a class="open-spotify-link" href="https://open.spotify.com/track/${track.id}" target="_blank" onclick="event.stopPropagation()">Open in Spotify &#8599;</a>`
    : "";
  return `
    <div class="check">&#10003;</div>
    <img src="${track.image || ""}" alt="${esc(track.name)}" loading="lazy" />
    <div class="track-name">${esc(track.name)}</div>
    <div class="track-artist">${esc(track.artist)}</div>
    ${openLink}
    ${track.preview_url
      ? `<button class="preview-btn" onclick="togglePreview(event, '${esc(track.preview_url)}')">&#9654; Preview</button>`
      : ""}
    ${badgeHTML}
  `;
}

/* ── From Your Saved Albums ────────────────────────────────── */
function toggleAlbumView() {
  albumViewEnabled = !albumViewEnabled;
  document.getElementById("album-view-btn").textContent = albumViewEnabled ? "Track View" : "Album View";
  renderRecommendations(filterByGenre(allSavedTracks));
}

function renderRecommendations(tracks) {
  const grid = document.getElementById("rec-grid");
  grid.innerHTML = "";
  selectedTracks.clear();
  updateSelectedCount();

  if (!tracks.length) {
    grid.innerHTML = '<p class="subtitle" style="padding:20px 0">No new recommendations found — try refreshing.</p>';
    grid.classList.remove("album-mode");
    return;
  }

  if (albumViewEnabled) {
    renderRecommendationsByAlbum(tracks, grid);
  } else {
    grid.classList.remove("album-mode");
    tracks.forEach(track => {
      const card = document.createElement("div");
      card.className = "track-card";
      card.dataset.uri = track.uri;
      const badge = track.forgotten
        ? '<span class="source-badge forgotten">Forgotten gem</span>'
        : "";
      card.innerHTML = trackCardHTML(track, badge);
      card.addEventListener("click", (e) => {
        if (e.target.classList.contains("preview-btn") || e.target.classList.contains("open-spotify-link")) return;
        toggleTrackSelection(card, track);
      });
      grid.appendChild(card);
    });
  }
}

function renderRecommendationsByAlbum(tracks, grid) {
  grid.classList.add("album-mode");

  // Group tracks by album name
  const albumMap = new Map();
  for (const track of tracks) {
    const key = track.album || "Unknown Album";
    if (!albumMap.has(key)) {
      albumMap.set(key, { name: key, artist: track.artist, image: track.image, tracks: [] });
    }
    albumMap.get(key).tracks.push(track);
  }

  for (const [, album] of albumMap) {
    const row = document.createElement("div");
    row.className = "album-row";

    const forgotten = album.tracks.filter(t => t.forgotten).length;
    const forgottenNote = forgotten ? `<span class="source-badge forgotten" style="vertical-align:middle">${forgotten} forgotten gem${forgotten > 1 ? "s" : ""}</span>` : "";

    row.innerHTML = `
      <img src="${album.image || ""}" class="album-row-art" alt="${esc(album.name)}" />
      <div class="album-row-info">
        <div class="album-row-name">${esc(album.name)}</div>
        <div class="album-row-artist">${esc(album.artist)}</div>
        <div class="album-row-meta">${album.tracks.length} track${album.tracks.length !== 1 ? "s" : ""} ${forgottenNote}</div>
      </div>
      <button class="btn btn-ghost btn-small album-expand-btn">&#9654; Show</button>
    `;

    const tracksContainer = document.createElement("div");
    tracksContainer.className = "album-tracks hidden";

    album.tracks.forEach(track => {
      const item = document.createElement("div");
      item.className = "album-track-item";
      item.dataset.uri = track.uri;
      const openLink = track.id
        ? `<a class="open-spotify-link" href="https://open.spotify.com/track/${track.id}" target="_blank" onclick="event.stopPropagation()">↗</a>`
        : "";
      const badge = track.forgotten ? '<span class="source-badge forgotten" style="font-size:9px">Forgotten</span>' : "";
      item.innerHTML = `
        <div class="check" style="width:18px;height:18px;font-size:10px">&#10003;</div>
        <div class="album-track-name">${esc(track.name)} ${badge}</div>
        <div class="album-track-actions">
          ${openLink}
          ${track.preview_url ? `<button class="preview-btn" onclick="togglePreview(event, '${esc(track.preview_url)}')">&#9654;</button>` : ""}
        </div>
      `;
      item.addEventListener("click", (e) => {
        if (e.target.classList.contains("preview-btn") || e.target.classList.contains("open-spotify-link")) return;
        item.classList.toggle("selected");
        if (selectedTracks.has(track.uri)) {
          selectedTracks.delete(track.uri);
        } else {
          selectedTracks.set(track.uri, track);
        }
        updateSelectedCount();
      });
      tracksContainer.appendChild(item);
    });

    const expandBtn = row.querySelector(".album-expand-btn");
    expandBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const isHidden = tracksContainer.classList.contains("hidden");
      tracksContainer.classList.toggle("hidden");
      expandBtn.textContent = isHidden ? "▼ Hide" : "▶ Show";
    });

    grid.appendChild(row);
    grid.appendChild(tracksContainer);
  }
}

function toggleTrackSelection(card, track) {
  if (selectedTracks.has(track.uri)) {
    selectedTracks.delete(track.uri);
    card.classList.remove("selected");
  } else {
    selectedTracks.set(track.uri, track);
    card.classList.add("selected");
  }
  updateSelectedCount();
}

function updateSelectedCount() {
  const n = selectedTracks.size;
  document.getElementById("selected-count").textContent =
    n === 0 ? "0 tracks selected" : `${n} track${n === 1 ? "" : "s"} selected`;
}

function togglePreview(event, url) {
  event.stopPropagation();
  const btn = event.target;

  if (currentAudio && !currentAudio.paused) {
    currentAudio.pause();
    document.querySelectorAll(".preview-btn").forEach(b => {
      if (b.textContent.includes("Pause") || b.textContent === "⏸") b.textContent = b.textContent.length <= 2 ? "▶" : "▶ Preview";
    });
    if (currentAudio._url === url) {
      currentAudio = null;
      return;
    }
  }

  currentAudio = new Audio(url);
  currentAudio._url = url;
  currentAudio.play();
  btn.textContent = btn.textContent.length <= 2 ? "⏸" : "⏸ Pause";
  currentAudio.addEventListener("ended", () => {
    btn.textContent = btn.textContent.length <= 2 ? "▶" : "▶ Preview";
  });
}

/* ── Playlist Creation ─────────────────────────────────────── */
async function createPlaylist() {
  if (selectedTracks.size === 0) {
    showToast("Select at least one track first.", true);
    return;
  }

  const nameInput = document.getElementById("playlist-name");
  const name = nameInput.value.trim() || "My Discovery Playlist";
  const uris = [...selectedTracks.values()].map(t => t.uri);

  try {
    const res = await fetch("/playlists/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, track_uris: uris, description: "Created by Music Discovery app" }),
    });

    if (!res.ok) throw new Error();
    const data = await res.json();

    document.getElementById("playlist-link").href = data.url;
    showToast(`"${name}" saved to Spotify!`, false, true);
    nameInput.value = "";
    loadPlaylists(); // Refresh playlist history
  } catch {
    showToast("Failed to create playlist. Try again.", true);
  }
}

async function createDiscoveryPlaylist() {
  if (!allDiscoveryTracks.length) {
    showToast("No discovery tracks to save.", true);
    return;
  }

  const nameInput = document.getElementById("discovery-playlist-name");
  const name = nameInput.value.trim() || "Discovery Mix";
  const uris = allDiscoveryTracks.map(t => t.uri);

  try {
    const res = await fetch("/playlists/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, track_uris: uris, description: "Created by Music Discovery — genres outside your usual listening" }),
    });

    if (!res.ok) throw new Error();
    const data = await res.json();

    document.getElementById("discovery-playlist-link").href = data.url;
    const toast = document.getElementById("discovery-toast");
    toast.classList.remove("hidden");
    setTimeout(() => toast.classList.add("hidden"), 5000);
    nameInput.value = "";
    loadPlaylists();
  } catch {
    showToast("Failed to create playlist. Try again.", true);
  }
}

/* ── Local Library Recommendations ────────────────────────── */
function renderLocalLibraryTracks(tracks) {
  const grid = document.getElementById("local-rec-grid");
  grid.innerHTML = "";

  if (!tracks.length) {
    grid.innerHTML = '<p class="subtitle" style="padding:12px 0">No tracks found — try refreshing.</p>';
    return;
  }

  tracks.forEach(track => {
    const card = document.createElement("div");
    card.className = "track-card";
    card.dataset.uri = track.uri;
    card.innerHTML = trackCardHTML(track, '<span class="source-badge local-library" style="margin-top:6px;display:inline-block">Local</span>');
    card.addEventListener("click", (e) => {
      if (e.target.classList.contains("preview-btn") || e.target.classList.contains("open-spotify-link")) return;
      toggleTrackSelection(card, track);
    });
    grid.appendChild(card);
  });
}

/* ── Discovery Recommendations ─────────────────────────────── */
function renderDiscoveryTracks(tracks) {
  const grid = document.getElementById("discovery-grid");
  const sub  = document.getElementById("discovery-subtitle");
  grid.innerHTML = "";

  if (!tracks.length) {
    grid.innerHTML = '<p class="subtitle" style="padding:12px 0">No discovery tracks found — try refreshing.</p>';
    return;
  }

  const labels = [...new Set(tracks.map(t => t.genre_label).filter(Boolean))];
  if (labels.length) {
    sub.textContent = `Exploring: ${labels.join(" · ")}`;
    const nameInput = document.getElementById("discovery-playlist-name");
    if (!nameInput.value) nameInput.value = `Discover: ${labels.join(", ")}`;
  }
  document.getElementById("discovery-playlist-bar").classList.remove("hidden");

  tracks.forEach(track => {
    const card = document.createElement("div");
    card.className = "track-card";
    card.dataset.uri = track.uri;
    const badge = track.genre_label
      ? `<span class="source-badge discovery">${esc(track.genre_label)}</span>`
      : "";
    card.innerHTML = trackCardHTML(track, badge);
    card.addEventListener("click", (e) => {
      if (e.target.classList.contains("preview-btn") || e.target.classList.contains("open-spotify-link")) return;
      toggleTrackSelection(card, track);
    });
    grid.appendChild(card);
  });
}

/* ── Hemlok / Your Recordings ──────────────────────────────── */
async function loadHemlok() {
  try {
    const res = await fetch("/hemlok/");
    if (!res.ok) return;
    const data = await res.json();
    renderHemlok(data);
  } catch {
    // Silently skip — hemlok is optional
  }
}

function renderHemlok(data) {
  const section = document.getElementById("hemlok-section");
  const content = document.getElementById("hemlok-content");

  if (!data.available || !data.sections.length) {
    section.classList.add("hidden");
    return;
  }

  section.classList.remove("hidden");
  content.innerHTML = "";

  data.sections.forEach(sec => {
    const wrapper = document.createElement("div");
    wrapper.className = "hemlok-folder";

    const header = document.createElement("button");
    header.className = "hemlok-folder-header";
    header.innerHTML = `
      <span class="hemlok-folder-name">&#128193; ${esc(sec.name)}</span>
      <span class="hemlok-folder-count">${sec.tracks.length} track${sec.tracks.length !== 1 ? "s" : ""}</span>
      <span class="hemlok-toggle">&#9654;</span>
    `;

    const trackList = document.createElement("ul");
    trackList.className = "hemlok-track-list hidden";
    sec.tracks.forEach(name => {
      const li = document.createElement("li");
      li.className = "hemlok-track";
      li.textContent = name;
      trackList.appendChild(li);
    });

    header.addEventListener("click", () => {
      const isHidden = trackList.classList.contains("hidden");
      trackList.classList.toggle("hidden");
      header.querySelector(".hemlok-toggle").textContent = isHidden ? "▼" : "▶";
    });

    wrapper.appendChild(header);
    wrapper.appendChild(trackList);
    content.appendChild(wrapper);
  });
}

/* ── Playlist History ──────────────────────────────────────── */
async function loadPlaylists() {
  const loading = document.getElementById("playlists-loading");
  const grid = document.getElementById("playlists-grid");

  loading.classList.remove("hidden");
  grid.classList.add("hidden");

  try {
    const res = await fetch("/playlists/");
    if (!res.ok) throw new Error();
    const data = await res.json();
    renderPlaylists(data.playlists || []);
    loading.classList.add("hidden");
    grid.classList.remove("hidden");
  } catch {
    loading.textContent = "Could not load playlists.";
  }
}

function renderPlaylists(playlists) {
  const grid = document.getElementById("playlists-grid");
  grid.innerHTML = "";

  if (!playlists.length) {
    grid.innerHTML = '<p class="subtitle" style="padding:8px 0">No playlists yet.</p>';
    return;
  }

  playlists.forEach(pl => {
    const card = document.createElement("a");
    card.className = "playlist-history-card";
    card.href = pl.url;
    card.target = "_blank";
    card.innerHTML = `
      <img src="${pl.image || ""}" alt="${esc(pl.name)}" />
      <div class="playlist-history-info">
        <div class="playlist-history-name">${esc(pl.name)}</div>
        <div class="playlist-history-count">${pl.track_count} tracks</div>
      </div>
    `;
    grid.appendChild(card);
  });
}

/* ── Artists ───────────────────────────────────────────────── */
function renderArtists(artists) {
  const grid = document.getElementById("artists-grid");
  grid.innerHTML = "";

  if (!artists.length) {
    grid.innerHTML = '<p class="subtitle" style="padding:20px 0">No artist data found.</p>';
    return;
  }

  artists.forEach((artist, i) => {
    const card = document.createElement("div");
    card.className = "artist-card";
    const tag = i < 5 ? "top 5" : i < 10 ? "top 10" : "top 20";
    card.innerHTML = `
      <img src="${artist.image || ""}" alt="${esc(artist.name)}" loading="lazy" />
      <div class="artist-name">${esc(artist.name)}</div>
      <span class="artist-tag">${tag}</span>
    `;
    grid.appendChild(card);
  });
}

/* ── Concerts ──────────────────────────────────────────────── */
async function loadConcerts() {
  const loading = document.getElementById("concerts-loading");
  const content = document.getElementById("concerts-content");
  const empty   = document.getElementById("concerts-empty");
  const error   = document.getElementById("concerts-error");

  loading.classList.remove("hidden");
  content.classList.add("hidden");
  empty.classList.add("hidden");
  error.classList.add("hidden");

  try {
    const res = await fetch("/concerts/");
    if (!res.ok) throw new Error();
    const data = await res.json();

    loading.classList.add("hidden");

    if (!data.concerts.length) {
      empty.classList.remove("hidden");
      return;
    }

    document.getElementById("concerts-subtitle").textContent =
      `${data.concerts.length} upcoming show${data.concerts.length === 1 ? "" : "s"} found`;
    document.getElementById("concerts-source-subtitle").textContent =
      `Searched ${data.spotify_artists_checked} Spotify artists + ${data.local_artists_checked} local library artists`;

    renderConcerts(data.concerts);
    content.classList.remove("hidden");
  } catch {
    loading.classList.add("hidden");
    error.classList.remove("hidden");
  }
}

async function checkNewConcerts() {
  const btn = document.getElementById("check-new-btn");
  const result = document.getElementById("check-new-result");

  btn.disabled = true;
  btn.textContent = "Checking...";
  result.className = "check-new-result";
  result.textContent = "Fetching concerts and comparing with last check...";

  try {
    const res = await fetch("/concerts/check-new", { method: "POST" });
    if (!res.ok) throw new Error();
    const data = await res.json();

    if (data.new_count === 0) {
      result.textContent = `✓ No new concerts since last check (${data.total_concerts} total found).`;
      result.classList.add("check-new-result--ok");
    } else {
      let msg = `★ ${data.new_count} new concert${data.new_count !== 1 ? "s" : ""} found!`;
      if (data.email_sent) {
        msg += " Email sent to " + "ndilgard@gmail.com.";
      } else if (!data.email_configured) {
        msg += " Add SMTP_PASSWORD to .env to receive email alerts.";
      }
      result.textContent = msg;
      result.classList.add("check-new-result--new");

      // Refresh the concerts list to show updated data
      loadConcerts();
    }
  } catch {
    result.textContent = "Could not check for new concerts.";
    result.classList.add("check-new-result--error");
  } finally {
    btn.disabled = false;
    btn.textContent = "▶ Check for New";
  }
}

function renderConcerts(concerts) {
  const list = document.getElementById("concerts-list");
  list.innerHTML = "";

  concerts.forEach(c => {
    const card = document.createElement("div");
    card.className = "concert-card";

    const [month, day] = formatDate(c.date);
    const sourceClass = c.source === "Ticketmaster" ? "ticketmaster" : "bandsintown";
    const location = [c.venue, c.city, c.state].filter(Boolean).join(", ");
    const localBadge = c.artist_source === "local_library"
      ? '<span class="source-badge local-library">Local Collection</span>'
      : "";

    card.innerHTML = `
      <div class="concert-date">
        <div class="month">${month}</div>
        <div class="day">${day}</div>
      </div>
      <div class="concert-divider"></div>
      <div class="concert-info">
        <div class="event-name">${esc(c.event_name)}</div>
        <div class="concert-meta">${esc(location)}${c.time ? " &bull; " + formatTime(c.time) : ""}</div>
      </div>
      <div class="concert-right">
        <span class="source-badge ${sourceClass}">${esc(c.source)}</span>
        ${localBadge}
        ${c.url ? `<a class="concert-link" href="${esc(c.url)}" target="_blank">Get Tickets &#8599;</a>` : ""}
      </div>
    `;
    list.appendChild(card);
  });
}

/* ── Stats Tab ─────────────────────────────────────────────── */
async function loadStats() {
  const loading = document.getElementById("stats-loading");
  const content = document.getElementById("stats-content");
  const error   = document.getElementById("stats-error");

  statsLoaded = true;
  loading.classList.remove("hidden");
  content.classList.add("hidden");
  error.classList.add("hidden");

  try {
    const res = await fetch("/stats/");
    if (!res.ok) throw new Error();
    const data = await res.json();
    renderStats(data);
    loading.classList.add("hidden");
    content.classList.remove("hidden");
  } catch {
    loading.classList.add("hidden");
    error.classList.remove("hidden");
    statsLoaded = false;
  }
}

function renderStats(data) {
  renderGenreBreakdown(data.artists_by_range);
  renderListeningEras(data.artists_by_range);
  renderTopTracks(data.tracks_by_range.short_term || []);
}

function renderGenreBreakdown(artistsByRange) {
  const container = document.getElementById("stats-genres");
  container.innerHTML = "";

  // Collect all long-term artists (most comprehensive)
  const allArtists = artistsByRange.long_term || [];
  const groupCounts = {};
  let total = 0;

  for (const artist of allArtists) {
    const groups = getGenreGroups(artist.genres || []);
    if (!groups.length) continue;
    for (const g of groups) {
      groupCounts[g] = (groupCounts[g] || 0) + 1;
      total++;
    }
  }

  if (!total) {
    container.innerHTML = '<p class="subtitle">No genre data available.</p>';
    return;
  }

  const sorted = Object.entries(groupCounts).sort((a, b) => b[1] - a[1]);
  const max = sorted[0][1];

  const colors = {
    "Metal": "#ff4444", "Rock": "#ff8c00", "Jazz": "#ffd700", "Ambient": "#00bcd4",
    "Electronic": "#9c27b0", "Folk": "#4caf50", "Hip-Hop": "#ff5722", "R&B": "#e91e63",
    "Classical": "#795548",
  };

  for (const [group, count] of sorted) {
    const pct = Math.round((count / max) * 100);
    const color = colors[group] || "var(--green)";

    const row = document.createElement("div");
    row.className = "stats-genre-row";
    row.innerHTML = `
      <div class="stats-genre-label">${group}</div>
      <div class="stats-genre-bar-track">
        <div class="stats-genre-bar" style="width:${pct}%;background:${color}"></div>
      </div>
      <div class="stats-genre-count">${count} artist${count !== 1 ? "s" : ""}</div>
    `;
    container.appendChild(row);
  }
}

function renderListeningEras(artistsByRange) {
  const container = document.getElementById("stats-eras");
  container.innerHTML = "";

  const eras = [
    { key: "short_term",  label: "Last 4 Weeks",  desc: "What you're into right now" },
    { key: "medium_term", label: "Last 6 Months",  desc: "Your recent favorites" },
    { key: "long_term",   label: "All Time",       desc: "Your defining artists" },
  ];

  for (const era of eras) {
    const artists = (artistsByRange[era.key] || []).slice(0, 10);
    const col = document.createElement("div");
    col.className = "stats-era-col";

    let artistHTML = "";
    artists.forEach((a, i) => {
      artistHTML += `
        <div class="stats-era-artist">
          <span class="stats-era-rank">${i + 1}</span>
          <img src="${a.image || ""}" alt="${esc(a.name)}" class="stats-era-img" />
          <span class="stats-era-name">${esc(a.name)}</span>
        </div>`;
    });

    col.innerHTML = `
      <div class="stats-era-header">
        <div class="stats-era-title">${era.label}</div>
        <div class="stats-era-desc">${era.desc}</div>
      </div>
      <div class="stats-era-list">${artistHTML}</div>
    `;
    container.appendChild(col);
  }
}

function renderTopTracks(tracks) {
  const container = document.getElementById("stats-tracks");
  container.innerHTML = "";

  if (!tracks.length) {
    container.innerHTML = '<p class="subtitle">No track data available.</p>';
    return;
  }

  tracks.slice(0, 20).forEach((track, i) => {
    const item = document.createElement("div");
    item.className = "stats-track-item";
    item.innerHTML = `
      <span class="stats-track-rank">${i + 1}</span>
      <img src="${track.image || ""}" alt="${esc(track.name)}" class="stats-track-img" />
      <div class="stats-track-info">
        <div class="stats-track-name">${esc(track.name)}</div>
        <div class="stats-track-artist">${esc(track.artist)}</div>
      </div>
      <a class="open-spotify-link" href="https://open.spotify.com/track/${track.id}" target="_blank">Open &#8599;</a>
    `;
    container.appendChild(item);
  });
}

/* ── Helpers ───────────────────────────────────────────────── */
function formatDate(dateStr) {
  if (!dateStr || dateStr === "TBD") return ["TBD", "–"];
  const d = new Date(dateStr + "T00:00:00");
  return [
    d.toLocaleString("en-US", { month: "short" }).toUpperCase(),
    d.getDate(),
  ];
}

function formatTime(timeStr) {
  if (!timeStr) return "";
  const [h, m] = timeStr.split(":").map(Number);
  const period = h >= 12 ? "PM" : "AM";
  const hour = h % 12 || 12;
  return `${hour}:${String(m).padStart(2, "0")} ${period}`;
}

function esc(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(message, isError = false, usePlaylistToast = false) {
  if (usePlaylistToast) {
    const toast = document.getElementById("playlist-toast");
    toast.classList.remove("hidden");
    setTimeout(() => toast.classList.add("hidden"), 5000);
    return;
  }
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.style.borderColor = isError ? "#ff6b6b" : "var(--green)";
  toast.textContent = message;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}
