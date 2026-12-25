// OpenVideoEngine Showcase — Zero-build ES Module

const state = {
  catalog: null,
  skills: [],
  search: '',
  category: 'All',
  license: 'all',
  sort: 'rank',
  compareSlotsCount: 3,
  compareSlugs: ['vello-dsl-video', 'shader-takumi-hybrid', 'godot-movie-renderer'],
  comparePlaying: false,
  compareRaf: null,
  chartMetric: 'score',
  tableSort: { key: 'rank', dir: 'asc' },
  installMethod: 'npx',
  modalSlug: null,
  modalTab: 'npx',
  trayVisible: false,
};

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

const escapeHtml = (str) =>
  String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

function showToast(msg) {
  const region = $('#toastRegion');
  const el = document.createElement('div');
  el.className = 'toast';
  el.textContent = msg;
  region.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    setTimeout(() => el.remove(), 220);
  }, 2200);
}

async function copyText(text, label = 'Copied to clipboard') {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
    } else {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }
    showToast(label);
  } catch {
    showToast('Copy failed — select text manually');
  }
}

function getSkill(slug) {
  return state.skills.find((s) => s.slug === slug);
}

// Theme toggle
function initTheme() {
  const btn = $('#themeToggle');
  btn.addEventListener('click', () => {
    const next = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', next);
    try { localStorage.setItem('ove-theme', next); } catch {}
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', next === 'dark' ? '#07090e' : '#f8fafc');
  });

  const menuBtn = $('#mobileMenuBtn');
  const mobileNav = $('#mobileNav');
  menuBtn.addEventListener('click', () => {
    const open = mobileNav.hidden;
    mobileNav.hidden = !open;
    menuBtn.setAttribute('aria-expanded', String(open));
  });
  $$('a', mobileNav).forEach((a) =>
    a.addEventListener('click', () => {
      mobileNav.hidden = true;
      menuBtn.setAttribute('aria-expanded', 'false');
    })
  );
}

// Hero stats & Quick Picker
function renderHeroAndPicker() {
  const c = state.catalog;
  $('#statCount').textContent = String(c.totalSkills);
  $('#statFastest').textContent = `${c.fastestRenderSeconds.toFixed(2)}s`;
  $('#statSmallest').textContent = `${c.smallestMp4Mb.toFixed(2)} MB`;

  const featured = state.skills.filter((s) => s.recommendedFor).slice(0, 6);
  $('#pickerGrid').innerHTML = featured
    .map(
      (s) => `
      <button type="button" class="picker-card" data-open="${escapeHtml(s.slug)}">
        <span class="picker-label">${escapeHtml(s.recommendedFor)}</span>
        <span class="picker-title">${escapeHtml(s.title)}</span>
        <span class="picker-meta">#${s.rank} · ${s.renderSeconds.toFixed(2)}s · ${s.score.toFixed(2)}/5</span>
      </button>`
    )
    .join('');

  $$('.picker-card').forEach((btn) =>
    btn.addEventListener('click', () => openModal(btn.dataset.open))
  );
}

// Gallery Filters & Rendering
function renderCategoryPills() {
  const counts = new Map();
  counts.set('All', state.skills.length);
  for (const s of state.skills) {
    counts.set(s.group, (counts.get(s.group) || 0) + 1);
  }
  const order = ['All', 'GPU Compute', 'Hybrid', '3D PBR', 'Web / Chrome', 'Browserless', 'Typography / Math', 'Physics / VFX'];
  const cats = order.filter((k) => counts.has(k));
  $('#categoryPills').innerHTML = cats
    .map(
      (cat) => `
      <button type="button" class="pill-btn ${state.category === cat ? 'active' : ''}" role="tab" aria-selected="${state.category === cat}" data-cat="${escapeHtml(cat)}">
        ${escapeHtml(cat)} <span class="pill-count">${counts.get(cat)}</span>
      </button>`
    )
    .join('');

  $$('#categoryPills .pill-btn').forEach((btn) =>
    btn.addEventListener('click', () => {
      state.category = btn.dataset.cat;
      renderCategoryPills();
      renderGallery();
    })
  );
}

function getFilteredSkills() {
  const q = state.search.trim().toLowerCase();
  let list = state.skills.filter((s) => {
    if (state.category !== 'All' && s.group !== state.category) return false;
    if (state.license === 'permissive' && s.isGpl) return false;
    if (state.license === 'gpl' && !s.isGpl) return false;
    if (q) {
      const hay = `${s.slug} ${s.title} ${s.stackSummary} ${s.group} ${s.license} ${s.useCase} ${s.pinnedStack.join(' ')}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (state.sort === 'fastest') list.sort((a, b) => a.renderSeconds - b.renderSeconds);
  else if (state.sort === 'smallest') list.sort((a, b) => a.sizeMb - b.sizeMb);
  else if (state.sort === 'name') list.sort((a, b) => a.slug.localeCompare(b.slug));
  else list.sort((a, b) => a.rank - b.rank);
  return list;
}

function renderGallery() {
  const list = getFilteredSkills();
  const hasFilter = state.search.trim() !== '' || state.category !== 'All' || state.license !== 'all';
  $('#resultsCount').textContent = `Showing ${list.length} of ${state.skills.length} engines`;
  $('#resetFiltersBtn').hidden = !hasFilter;
  $('#searchClear').hidden = state.search === '';

  const grid = $('#galleryGrid');
  if (!list.length) {
    grid.innerHTML = `<div class="empty-state">No engines match your filters. <button type="button" class="link-btn" id="emptyResetBtn">Reset filters</button></div>`;
    $('#emptyResetBtn').addEventListener('click', resetFilters);
    return;
  }

  grid.innerHTML = list
    .map((s) => {
      const inCmp = state.compareSlugs.slice(0, state.compareSlotsCount).includes(s.slug);
      return `
      <article class="clip-card ${inCmp ? 'selected-compare' : ''}" data-slug="${escapeHtml(s.slug)}">
        <div class="clip-stage" data-open="${escapeHtml(s.slug)}" data-video="${escapeHtml(s.videoUrl)}" role="button" tabindex="0" aria-label="Watch ${escapeHtml(s.title)} sample clip">
          <img class="clip-poster" src="${escapeHtml(s.posterUrl)}" alt="${escapeHtml(s.title)} sample frame" loading="lazy" width="540" height="960" />
          <video class="clip-preview" muted loop playsinline preload="none"></video>
          <div class="clip-scrim"></div>
          <div class="clip-top-badges">
            <span class="rank-badge ${s.rank <= 3 ? 'top3' : ''}">#${s.rank}</span>
            <span class="score-badge">${s.score.toFixed(2)}/5</span>
          </div>
          <div class="clip-play-btn" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor"><path d="M8 5.5v13l10-6.5L8 5.5Z"/></svg>
          </div>
          <div class="clip-bottom-meta">
            <span>${s.renderSeconds.toFixed(2)}s</span>
            <span>${s.sizeMb.toFixed(2)} MB</span>
          </div>
        </div>
        <div class="clip-body">
          <div class="clip-title-row">
            <h3 class="clip-title">${escapeHtml(s.title)}</h3>
            <span class="clip-group">${escapeHtml(s.group)}</span>
          </div>
          <p class="clip-slug">${escapeHtml(s.slug)}</p>
          <p class="clip-stack">${escapeHtml(s.stackSummary)}</p>
          <div class="clip-actions">
            <button type="button" class="card-btn ${inCmp ? 'active' : ''}" data-toggle-cmp="${escapeHtml(s.slug)}">${inCmp ? 'Comparing' : '+ Compare'}</button>
            <button type="button" class="card-btn" data-copy-install="${escapeHtml(s.slug)}">Copy Install</button>
          </div>
        </div>
      </article>`;
    })
    .join('');

  // Bind card events
  $$('.clip-stage', grid).forEach((stage) => {
    const open = () => openModal(stage.dataset.open);
    stage.addEventListener('click', open);
    stage.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        open();
      }
    });

    // Silent hover preview on pointer devices (loads only on hover)
    if (window.matchMedia('(hover: hover)').matches) {
      let timer = null;
      const vid = $('video', stage);
      stage.addEventListener('mouseenter', () => {
        timer = setTimeout(() => {
          if (!vid.src) vid.src = stage.dataset.video;
          vid.play().then(() => stage.classList.add('playing-preview')).catch(() => {});
        }, 260);
      });
      stage.addEventListener('mouseleave', () => {
        clearTimeout(timer);
        stage.classList.remove('playing-preview');
        vid.pause();
      });
    }
  });

  $$('[data-toggle-cmp]', grid).forEach((btn) =>
    btn.addEventListener('click', () => toggleCompareSlug(btn.dataset.toggleCmp))
  );

  $$('[data-copy-install]', grid).forEach((btn) =>
    btn.addEventListener('click', () => {
      const slug = btn.dataset.copyInstall;
      copyText(`npx skills add rutvij2811/OpenVideoEngine --skill ${slug}`, `Copied install for ${slug}`);
    })
  );
}

function resetFilters() {
  state.search = '';
  state.category = 'All';
  state.license = 'all';
  state.sort = 'rank';
  $('#searchInput').value = '';
  $('#licenseFilter').value = 'all';
  $('#sortSelect').value = 'rank';
  renderCategoryPills();
  renderGallery();
}

// Compare Player
function toggleCompareSlug(slug) {
  const active = state.compareSlugs.slice(0, state.compareSlotsCount);
  const idx = active.indexOf(slug);
  if (idx !== -1) {
    if (active.length <= 1) {
      showToast('Keep at least 1 engine in comparison');
      return;
    }
    // Replace with next unselected or pop
    const fallback = state.skills.find((s) => !active.includes(s.slug));
    if (fallback) active[idx] = fallback.slug;
    state.compareSlugs = [...active, ...state.compareSlugs.slice(state.compareSlotsCount)];
    showToast(`Removed ${slug} from Compare`);
  } else {
    // Rotate into last slot
    const next = [...state.compareSlugs];
    next[state.compareSlotsCount - 1] = slug;
    state.compareSlugs = next;
    showToast(`Added ${slug} to Compare slot ${state.compareSlotsCount}`);
  }
  state.trayVisible = true;
  updateCompareTray();
  renderGallery();
  renderCompareSlots();
}

function updateCompareTray() {
  const active = state.compareSlugs.slice(0, state.compareSlotsCount);
  const badge = $('#navCompareCount');
  badge.textContent = String(active.length);
  badge.hidden = false;
  const tray = $('#compareTray');
  tray.hidden = !state.trayVisible;
  $('#trayItems').textContent = active.map((sl) => getSkill(sl)?.title || sl).join(' · ');
}

function getCompareVideos() {
  return $$('#compareGrid video');
}

function renderCompareSlots() {
  pauseAllCompare();
  const grid = $('#compareGrid');
  grid.className = `compare-grid slots-${state.compareSlotsCount}`;
  const activeSlugs = state.compareSlugs.slice(0, state.compareSlotsCount);
  const optionsHtml = (selected) =>
    state.skills
      .map((s) => `<option value="${escapeHtml(s.slug)}" ${s.slug === selected ? 'selected' : ''}>#${s.rank} ${escapeHtml(s.title)} (${s.renderSeconds.toFixed(2)}s)</option>`)
      .join('');

  grid.innerHTML = activeSlugs
    .map((slug, idx) => {
      const s = getSkill(slug) || state.skills[idx];
      return `
      <div class="compare-slot">
        <select data-slot-idx="${idx}" aria-label="Comparison slot ${idx + 1} engine">
          ${optionsHtml(s.slug)}
        </select>
        <div class="compare-video-wrap">
          <video src="${escapeHtml(s.videoUrl)}" poster="${escapeHtml(s.posterUrl)}" playsinline loop preload="metadata" ${Number($('#cmpAudioSelect').value) === idx ? '' : 'muted'}></video>
        </div>
        <div class="compare-stats">
          <div class="cmp-stat"><strong>${s.renderSeconds.toFixed(2)}s</strong><span>Render</span></div>
          <div class="cmp-stat"><strong>${s.sizeMb.toFixed(2)} MB</strong><span>Size</span></div>
          <div class="cmp-stat"><strong>${s.score.toFixed(2)}/5</strong><span>Score</span></div>
        </div>
      </div>`;
    })
    .join('');

  $$('select[data-slot-idx]', grid).forEach((sel) =>
    sel.addEventListener('change', () => {
      const i = Number(sel.dataset.slotIdx);
      state.compareSlugs[i] = sel.value;
      renderCompareSlots();
      renderGallery();
      updateCompareTray();
    })
  );

  // Sync audio selector visibility
  const audioSel = $('#cmpAudioSelect');
  Array.from(audioSel.options).forEach((opt) => {
    const v = Number(opt.value);
    opt.disabled = v >= state.compareSlotsCount;
  });
  if (Number(audioSel.value) >= state.compareSlotsCount) audioSel.value = '-1';

  applyCompareSpeedAndAudio();
}

function applyCompareSpeedAndAudio() {
  const speed = Number($('#cmpSpeedSelect').value) || 1;
  const audioSlot = Number($('#cmpAudioSelect').value);
  getCompareVideos().forEach((v, idx) => {
    v.playbackRate = speed;
    v.muted = audioSlot !== idx;
  });
}

function playAllCompare() {
  const vids = getCompareVideos();
  if (!vids.length) return;
  applyCompareSpeedAndAudio();
  const targetTime = Number($('#cmpScrubber').value) || 0;
  vids.forEach((v) => {
    if (Math.abs(v.currentTime - targetTime) > 0.15) {
      try { v.currentTime = targetTime; } catch {}
    }
    v.play().catch(() => {});
  });
  state.comparePlaying = true;
  $('#cmpPlayLabel').textContent = 'Pause All';
  $('#cmpPlayIcon').innerHTML = '<path d="M7 5h4v14H7V5Zm6 0h4v14h-4V5Z"/>';
  startCompareLoop();
}

function pauseAllCompare() {
  getCompareVideos().forEach((v) => v.pause());
  state.comparePlaying = false;
  $('#cmpPlayLabel').textContent = 'Play All';
  $('#cmpPlayIcon').innerHTML = '<path d="M8 5.5v13l10-6.5L8 5.5Z"/>';
  if (state.compareRaf) {
    cancelAnimationFrame(state.compareRaf);
    state.compareRaf = null;
  }
}

function seekCompare(t) {
  const clamped = Math.max(0, Math.min(10, t));
  getCompareVideos().forEach((v) => {
    try { v.currentTime = clamped; } catch {}
  });
  $('#cmpScrubber').value = clamped.toFixed(2);
  $('#cmpTime').textContent = `${clamped.toFixed(2)}s / 10.00s`;
  highlightBeatButtons(clamped);
}

function highlightBeatButtons(t) {
  const beats = state.catalog?.beats || [];
  $$('#cmpBeatMarks .beat-jump').forEach((btn, i) => {
    const b = beats[i];
    if (!b) return;
    btn.classList.toggle('active', t >= b.start && t < b.end);
  });
}

function startCompareLoop() {
  if (state.compareRaf) cancelAnimationFrame(state.compareRaf);
  const tick = () => {
    if (!state.comparePlaying) return;
    const vids = getCompareVideos();
    const lead = vids[0];
    if (lead) {
      const t = lead.currentTime;
      $('#cmpScrubber').value = t.toFixed(2);
      $('#cmpTime').textContent = `${t.toFixed(2)}s / 10.00s`;
      highlightBeatButtons(t);
      // Drift correction (> 90ms)
      for (let i = 1; i < vids.length; i++) {
        if (Math.abs(vids[i].currentTime - t) > 0.09) {
          try { vids[i].currentTime = t; } catch {}
        }
      }
    }
    state.compareRaf = requestAnimationFrame(tick);
  };
  state.compareRaf = requestAnimationFrame(tick);
}

function initCompareControls() {
  // Beat markers
  $('#cmpBeatMarks').innerHTML = state.catalog.beats
    .map((b) => `<button type="button" class="beat-jump" data-seek="${b.start}">${b.id}: ${escapeHtml(b.label)}</button>`)
    .join('');

  $$('#cmpBeatMarks .beat-jump').forEach((btn) =>
    btn.addEventListener('click', () => seekCompare(Number(btn.dataset.seek)))
  );

  $('#cmpPlayBtn').addEventListener('click', () => {
    if (state.comparePlaying) pauseAllCompare();
    else playAllCompare();
  });

  $('#cmpRestartBtn').addEventListener('click', () => {
    seekCompare(0);
    if (state.comparePlaying) playAllCompare();
  });

  $('#cmpScrubber').addEventListener('input', (e) => seekCompare(Number(e.target.value)));
  $('#cmpAudioSelect').addEventListener('change', applyCompareSpeedAndAudio);
  $('#cmpSpeedSelect').addEventListener('change', applyCompareSpeedAndAudio);

  $$('.compare-mode-bar .seg-btn').forEach((btn) =>
    btn.addEventListener('click', () => {
      $$('.compare-mode-bar .seg-btn').forEach((b) => b.classList.toggle('active', b === btn));
      state.compareSlotsCount = Number(btn.dataset.slots);
      renderCompareSlots();
      renderGallery();
      updateCompareTray();
    })
  );

  const presets = {
    top3: ['vello-dsl-video', 'shader-takumi-hybrid', 'vello-vector-engine'],
    speed: ['vello-vector-engine', 'typst-diagram-video', 'manim-ce-explainer'],
    '3d': ['godot-movie-renderer', 'web3d-motion-studio', 'blender-bpy-studio'],
    math: ['typst-diagram-video', 'manimgx-animator', 'manim-ce-explainer'],
    hybrid: ['shader-takumi-hybrid', 'moderngl-shader-fx', 'taichi-physics-reel'],
  };
  $$('[data-preset]').forEach((btn) =>
    btn.addEventListener('click', () => {
      state.compareSlugs = [...presets[btn.dataset.preset]];
      renderCompareSlots();
      renderGallery();
      updateCompareTray();
      showToast(`Loaded preset: ${btn.textContent}`);
    })
  );

  $('#trayClearBtn').addEventListener('click', () => {
    state.trayVisible = false;
    $('#compareTray').hidden = true;
  });
}

// Install Builder
function initInstallBuilder() {
  const skillSel = $('#instSkill');
  skillSel.innerHTML = state.skills
    .map((s) => `<option value="${escapeHtml(s.slug)}">${escapeHtml(s.slug)} (#${s.rank} · ${s.renderSeconds.toFixed(2)}s)</option>`)
    .join('');

  const update = () => {
    const m = state.installMethod;
    const scope = $('#instScope').value;
    const skill = skillSel.value;
    const target = $('#instTarget').value;
    const ref = $('#instRef').value;
    const useRoot = $('#instToolsRoot').checked;

    $('#instSkillField').style.display = scope === 'single' ? '' : 'none';
    $('#instTargetField').style.display = m === 'ps1' || m === 'sh' ? '' : 'none';
    $('#instRefField').style.display = m === 'npx' ? '' : 'none';
    $('#instToolsRootWrap').style.display = m === 'local' ? '' : 'none';

    const repoRef = ref === 'v1.0.0' ? 'rutvij2811/OpenVideoEngine@v1.0.0' : 'rutvij2811/OpenVideoEngine';
    let title = '';
    let cmd = '';
    let note = '';

    if (m === 'npx') {
      title = 'npx skills add';
      if (scope === 'all') cmd = `npx skills add ${repoRef} --all`;
      else if (scope === 'interactive') cmd = `npx skills add ${repoRef}`;
      else cmd = `npx skills add ${repoRef} --skill ${skill}`;
      note = 'Works with Antigravity, Claude Code, Cursor, GitHub Copilot, Codex, and other skills-compatible agents.';
    } else if (m === 'ps1') {
      title = 'Windows PowerShell (Offline Installer)';
      const tgt = target === 'global' ? '"$HOME\\.agents\\skills"' : '".\\.agents\\skills"';
      const flag = scope === 'all' ? `-All -Target ${tgt}` : scope === 'interactive' ? '' : `-Skill ${skill} -Target ${tgt}`;
      cmd = `git clone https://github.com/rutvij2811/OpenVideoEngine.git\ncd OpenVideoEngine\n.\\install.ps1 ${flag}`.trim();
      note = 'Copies the self-contained skill bundle(s) with no global npm or pip pollution.';
    } else if (m === 'sh') {
      title = 'macOS / Linux Bash (Offline Installer)';
      const tgt = target === 'global' ? '~/.agents/skills' : './.agents/skills';
      const flag = scope === 'all' ? `--all --target ${tgt}` : scope === 'interactive' ? '' : `--skill ${skill} --target ${tgt}`;
      cmd = `git clone https://github.com/rutvij2811/OpenVideoEngine.git\ncd OpenVideoEngine\n./install.sh ${flag}`.trim();
      note = 'All shell scripts ship with LF line endings and respect optional VE_TOOLS_ROOT.';
    } else {
      title = 'Setup, Render & Verify';
      const s = skill || 'vello-dsl-video';
      const rootPs = useRoot ? '$env:VE_TOOLS_ROOT = "D:\\video-tools"\n' : '';
      const rootSh = useRoot ? 'export VE_TOOLS_ROOT="$HOME/video-tools"\n' : '';
      cmd = `# Windows (PowerShell)\ncd skills/${s}\n${rootPs}.\\scripts\\setup.ps1\n.\\scripts\\render.ps1\npython .\\scripts\\verify.py .\\out\\${s}.mp4 .\\out\\contact-sheet.png\n\n# macOS / Linux (Bash)\ncd skills/${s}\n${rootSh}./scripts/setup.sh\n./scripts/render.sh\npython3 ./scripts/verify.py ./out/${s}.mp4 ./out/contact-sheet.png`;
      if (s === 'vello-dsl-video') {
        cmd += '\n\n# Bonus: zero-GPU safe-zone & overflow lint\n.\\scripts\\render.ps1 -LintOnly   # or ./scripts/render.sh --lint';
      }
      note = 'Generates a deterministic 1080×1920 30 fps H.264/AAC MP4 plus a 5-frame verification contact sheet.';
    }

    $('#instTerminalTitle').textContent = title;
    $('#instCode').textContent = cmd;
    $('#instNote').textContent = note;
  };

  $$('.tab-bar .tab-btn').forEach((btn) =>
    btn.addEventListener('click', () => {
      $$('.tab-bar .tab-btn').forEach((b) => {
        const active = b === btn;
        b.classList.toggle('active', active);
        b.setAttribute('aria-selected', String(active));
      });
      state.installMethod = btn.dataset.method;
      update();
    })
  );

  ['#instScope', '#instSkill', '#instTarget', '#instRef', '#instToolsRoot'].forEach((sel) =>
    $(sel).addEventListener('change', update)
  );
  $('#instCopyBtn').addEventListener('click', () => copyText($('#instCode').textContent, 'Install command copied'));
  update();
}

// Benchmarks & Methodology
function renderBarChart() {
  const m = state.chartMetric;
  const sorted = [...state.skills].sort((a, b) => (m === 'score' ? b[m] - a[m] : a[m] - b[m]));
  const maxVal = Math.max(...sorted.map((s) => s[m]));

  const captions = {
    score: 'Higher is better — weighted composite score out of 5.00',
    renderSeconds: 'Lower is better — end-to-end wall-clock seconds to render 10s (300 frames) including audio mux',
    sizeMb: 'Lower is smaller — final H.264 yuv420p + 48 kHz AAC MP4 file size',
  };
  $('#chartCaption').textContent = captions[m];

  $('#barChart').innerHTML = sorted
    .map((s, idx) => {
      const val = s[m];
      const pct = m === 'score' ? (val / 5) * 100 : Math.max(4, (val / maxVal) * 100);
      const label = m === 'score' ? `${val.toFixed(2)}` : m === 'renderSeconds' ? `${val.toFixed(2)}s` : `${val.toFixed(2)} MB`;
      return `
      <div class="bar-row">
        <span class="bar-label" data-open="${escapeHtml(s.slug)}" title="Click to preview ${escapeHtml(s.slug)}">
          <span class="muted mono small">#${s.rank}</span> ${escapeHtml(s.title)}
        </span>
        <div class="bar-track"><div class="bar-fill ${idx === 0 ? 'best' : ''}" style="width:${pct.toFixed(1)}%"></div></div>
        <span class="bar-value">${label}</span>
      </div>`;
    })
    .join('');

  $$('#barChart [data-open]').forEach((el) => el.addEventListener('click', () => openModal(el.dataset.open)));
}

function renderLeaderboard() {
  const { key, dir } = state.tableSort;
  const list = [...state.skills].sort((a, b) => {
    const va = a[key];
    const vb = b[key];
    const cmp = typeof va === 'string' ? va.localeCompare(vb) : va - vb;
    return dir === 'asc' ? cmp : -cmp;
  });

  $('#leaderboardBody').innerHTML = list
    .map(
      (s) => `
      <tr>
        <td class="mono"><strong>#${s.rank}</strong></td>
        <td>
          <strong>${escapeHtml(s.title)}</strong>
          <div class="mono small muted">${escapeHtml(s.slug)}</div>
        </td>
        <td><span class="badge">${escapeHtml(s.group)}</span></td>
        <td class="num">${s.renderSeconds.toFixed(2)}s</td>
        <td class="num">${s.fpsEndToEnd.toFixed(1)}</td>
        <td class="num">${s.sizeMb.toFixed(2)} MB</td>
        <td class="num"><strong>${s.score.toFixed(2)}</strong></td>
        <td><span class="badge ${s.isGpl ? 'badge-warn' : 'badge-good'}">${escapeHtml(s.license)}</span></td>
        <td>
          <div class="table-actions">
            <button type="button" class="card-btn" data-open="${escapeHtml(s.slug)}">Watch</button>
            <button type="button" class="card-btn" data-cmp="${escapeHtml(s.slug)}">Compare</button>
          </div>
        </td>
      </tr>`
    )
    .join('');

  $$('#leaderboardBody [data-open]').forEach((b) => b.addEventListener('click', () => openModal(b.dataset.open)));
  $$('#leaderboardBody [data-cmp]').forEach((b) =>
    b.addEventListener('click', () => {
      toggleCompareSlug(b.dataset.cmp);
      document.querySelector('#compare').scrollIntoView({ behavior: 'smooth' });
    })
  );
}

function renderMethodology() {
  $('#beatList').innerHTML = state.catalog.beats
    .map((b) => `<li><strong>Beat ${b.id} (${b.start.toFixed(1)}–${b.end.toFixed(1)}s)</strong> — ${escapeHtml(b.label)}: ${escapeHtml(b.desc)}</li>`)
    .join('');

  $('#weightsList').innerHTML = state.catalog.weights
    .map(
      (w) => `
      <div class="weight-row">
        <span>${escapeHtml(w.name)}</span>
        <div class="weight-track"><div class="weight-fill" style="width:${w.pct * 5}%"></div></div>
        <span class="mono muted">${w.pct}%</span>
      </div>`
    )
    .join('');

  $('#hardwareInfo').textContent = state.catalog.benchmarkSpec.hardware;
}

function initBenchmarks() {
  $$('#benchmarks .seg-btn').forEach((btn) =>
    btn.addEventListener('click', () => {
      $$('#benchmarks .seg-btn').forEach((b) => {
        b.classList.toggle('active', b === btn);
        b.setAttribute('aria-selected', String(b === btn));
      });
      state.chartMetric = btn.dataset.metric;
      renderBarChart();
    })
  );

  $$('#leaderboardTable th.sortable').forEach((th) =>
    th.addEventListener('click', () => {
      const k = th.dataset.sort;
      if (state.tableSort.key === k) state.tableSort.dir = state.tableSort.dir === 'asc' ? 'desc' : 'asc';
      else state.tableSort = { key: k, dir: k === 'score' ? 'desc' : 'asc' };
      $$('#leaderboardTable th.sortable').forEach((h) => h.classList.toggle('active', h === th));
      renderLeaderboard();
    })
  );

  renderBarChart();
  renderLeaderboard();
  renderMethodology();
}

// Modal Lightbox
function updateModalCmd() {
  const slug = state.modalSlug;
  if (!slug) return;
  let cmd = `npx skills add rutvij2811/OpenVideoEngine --skill ${slug}`;
  if (state.modalTab === 'ps1') cmd = `.\\install.ps1 -Skill ${slug}`;
  else if (state.modalTab === 'sh') cmd = `./install.sh --skill ${slug}`;
  $('#modalCmd').textContent = cmd;
}

function openModal(slug) {
  const s = getSkill(slug);
  if (!s) return;
  pauseAllCompare();
  state.modalSlug = slug;
  state.modalTab = 'npx';

  const vid = $('#modalVideo');
  vid.poster = s.posterUrl;
  vid.src = s.videoUrl;
  vid.currentTime = 0;
  vid.play().catch(() => {});

  $('#modalSheet').src = s.sheetUrl;
  $('#modalTitle').textContent = s.title;
  $('#modalSlug').textContent = s.slug;
  $('#modalDesc').textContent = s.useCase || s.description;

  $('#modalBadges').innerHTML = `
    <span class="badge badge-accent">#${s.rank} Overall</span>
    <span class="badge">${escapeHtml(s.group)}</span>
    <span class="badge ${s.isGpl ? 'badge-warn' : 'badge-good'}">${escapeHtml(s.license)}</span>
    ${s.recommendedFor ? `<span class="badge badge-good">${escapeHtml(s.recommendedFor)}</span>` : ''}
  `;

  $('#modalMetrics').innerHTML = `
    <div class="m-metric"><strong>${s.score.toFixed(2)}/5</strong><span>Score</span></div>
    <div class="m-metric"><strong>${s.renderSeconds.toFixed(2)}s</strong><span>10s Render</span></div>
    <div class="m-metric"><strong>${s.fpsEndToEnd.toFixed(1)}</strong><span>Eff. FPS</span></div>
    <div class="m-metric"><strong>${s.sizeMb.toFixed(2)} MB</strong><span>MP4 Size</span></div>
  `;

  $('#modalBeats').innerHTML = state.catalog.beats
    .map((b) => `<button type="button" class="beat-jump" data-mseek="${b.start}">Beat ${b.id}: ${escapeHtml(b.label)} (${b.start}s)</button>`)
    .join('');
  $$('#modalBeats [data-mseek]').forEach((btn) =>
    btn.addEventListener('click', () => {
      vid.currentTime = Number(btn.dataset.mseek);
      vid.play().catch(() => {});
    })
  );

  $('#modalStack').innerHTML = s.pinnedStack.map((p) => `<span class="badge">${escapeHtml(p)}</span>`).join('');
  $('#modalPrereqs').innerHTML = s.prerequisites.map((p) => `<li>${escapeHtml(p)}</li>`).join('');
  $('#modalStrengths').innerHTML = s.strengths.map((x) => `<li>${escapeHtml(x)}</li>`).join('');
  $('#modalTradeoffs').innerHTML = s.tradeoffs.map((x) => `<li>${escapeHtml(x)}</li>`).join('');

  $('#modalSkillLink').href = s.skillMdUrl;
  $('#modalCheatsheetLink').href = s.cheatsheetUrl;
  $('#modalExamplesLink').href = s.examplesUrl;

  const inCmp = state.compareSlugs.slice(0, state.compareSlotsCount).includes(slug);
  $('#modalCompareBtn').textContent = inCmp ? 'In Compare Queue' : 'Add to Compare';

  $$('.mini-tab').forEach((t) => t.classList.toggle('active', t.dataset.mtab === 'npx'));
  updateModalCmd();

  $('#modalBackdrop').hidden = false;
  document.body.style.overflow = 'hidden';
}

function closeModal() {
  const vid = $('#modalVideo');
  vid.pause();
  vid.removeAttribute('src');
  vid.load();
  $('#modalBackdrop').hidden = true;
  document.body.style.overflow = '';
  state.modalSlug = null;
}

function initModal() {
  $('#modalClose').addEventListener('click', closeModal);
  $('#modalBackdrop').addEventListener('click', (e) => {
    if (e.target === $('#modalBackdrop')) closeModal();
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !$('#modalBackdrop').hidden) closeModal();
  });
  $$('.mini-tab').forEach((tab) =>
    tab.addEventListener('click', () => {
      state.modalTab = tab.dataset.mtab;
      $$('.mini-tab').forEach((t) => t.classList.toggle('active', t === tab));
      updateModalCmd();
    })
  );
  $('#modalCopyCmd').addEventListener('click', () => copyText($('#modalCmd').textContent, 'Skill install command copied'));
  $('#modalCompareBtn').addEventListener('click', () => {
    if (!state.modalSlug) return;
    toggleCompareSlug(state.modalSlug);
    closeModal();
    document.querySelector('#compare').scrollIntoView({ behavior: 'smooth' });
  });
}

// Global copy pills
function initQuickCopyButtons() {
  $$('[data-copy]').forEach((btn) =>
    btn.addEventListener('click', () => copyText(btn.dataset.copy, 'Command copied to clipboard'))
  );
}

// Boot
async function boot() {
  initTheme();
  initQuickCopyButtons();
  initModal();

  try {
    const res = await fetch('data/skills.json');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    state.catalog = await res.json();
    state.skills = state.catalog.skills;

    renderHeroAndPicker();
    renderCategoryPills();
    renderGallery();
    initCompareControls();
    renderCompareSlots();
    updateCompareTray();
    initInstallBuilder();
    initBenchmarks();

    $('#searchInput').addEventListener('input', (e) => {
      state.search = e.target.value;
      renderGallery();
    });
    $('#searchClear').addEventListener('click', () => {
      state.search = '';
      $('#searchInput').value = '';
      renderGallery();
    });
    $('#licenseFilter').addEventListener('change', (e) => {
      state.license = e.target.value;
      renderGallery();
    });
    $('#sortSelect').addEventListener('change', (e) => {
      state.sort = e.target.value;
      renderGallery();
    });
    $('#resetFiltersBtn').addEventListener('click', resetFilters);
  } catch (err) {
    $('#galleryGrid').innerHTML = `<div class="empty-state">Failed to load catalog (<code>data/skills.json</code>): ${escapeHtml(err.message)}</div>`;
  }
}

boot();
