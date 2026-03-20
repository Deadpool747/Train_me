function resolveDefaultApiBase() {
  const fromWindow = window.__TRAINME_CONFIG__?.apiBase;
  if (fromWindow && typeof fromWindow === 'string') return fromWindow.replace(/\/$/, '');
  const host = window.location.hostname;
  if (host === 'localhost' || host === '127.0.0.1') return 'http://localhost:8000/api/v1';
  return `${window.location.origin}/api/v1`;
}

const state = {
  apiBase: localStorage.getItem('apiBase') || resolveDefaultApiBase(),
  token: localStorage.getItem('token') || '',
  role: localStorage.getItem('role') || '',
  userId: Number(localStorage.getItem('userId') || 0) || null,
  dailySession: null,
  currentScenarioIndex: 0,
  selectedOptionId: null,
  answeredScenarioIds: [],
  profile: null,
};

const byId = (id) => document.getElementById(id);
const pages = [...document.querySelectorAll('.page')];
const navButtons = [...document.querySelectorAll('.nav-link')];
const navJumps = [...document.querySelectorAll('.nav-jump')];

function showMessage(message) {
  window.alert(message);
}

function setPage(pageId) {
  pages.forEach((p) => p.classList.toggle('active', p.id === `page-${pageId}`));
  navButtons.forEach((btn) => btn.classList.toggle('active', btn.dataset.page === pageId));
  byId('pageTitle').textContent = pageId.replace('-', ' ').replace(/\b\w/g, (c) => c.toUpperCase());
  if (window.innerWidth <= 860) byId('sidenav').classList.remove('open');
}

function setIdentityUi() {
  const badge = byId('identityBadge');
  const logoutBtn = byId('logoutBtn');
  const loggedIn = Boolean(state.token && state.userId);
  badge.classList.toggle('hidden', !loggedIn);
  logoutBtn.classList.toggle('hidden', !loggedIn);
  badge.textContent = loggedIn ? `User #${state.userId} (${state.role || 'user'})` : '';

  document.querySelectorAll('.admin-only').forEach((el) => {
    el.classList.toggle('hidden', state.role !== 'admin');
  });
}

async function api(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (!(opts.body instanceof FormData)) headers['Content-Type'] = headers['Content-Type'] || 'application/json';
  if (state.token) headers.Authorization = `Bearer ${state.token}`;

  const response = await fetch(`${state.apiBase}${path}`, { ...opts, headers });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(`API ${response.status}: ${text}`);
  }
  return response.json();
}

function requireAuth() {
  if (!state.token) {
    showMessage('Please login first.');
    setPage('auth');
    return false;
  }
  return true;
}

function requireAdmin() {
  if (state.role !== 'admin') {
    showMessage('Admin access required.');
    return false;
  }
  return true;
}

function saveAuth(auth) {
  state.token = auth.access_token;
  state.userId = auth.user_id;
  state.role = auth.role;
  localStorage.setItem('token', state.token);
  localStorage.setItem('userId', String(state.userId));
  localStorage.setItem('role', state.role);
  setIdentityUi();
}

function clearAuth() {
  state.token = '';
  state.userId = null;
  state.role = '';
  state.dailySession = null;
  state.currentScenarioIndex = 0;
  state.selectedOptionId = null;
  state.answeredScenarioIds = [];
  state.profile = null;

  localStorage.removeItem('token');
  localStorage.removeItem('userId');
  localStorage.removeItem('role');

  setIdentityUi();
  hideOnboarding();
  setPage('landing');
}

function renderMetrics(containerId, rows) {
  const root = byId(containerId);
  root.innerHTML = '';
  rows.forEach((row) => {
    const card = document.createElement('div');
    card.className = 'metric';
    card.innerHTML = `<h4>${row.label}</h4><p>${row.value}</p>`;
    root.appendChild(card);
  });
}

function currentScenario() {
  if (!state.dailySession?.scenarios?.length) return null;
  return state.dailySession.scenarios[state.currentScenarioIndex] || null;
}

function renderScenario() {
  const scenario = currentScenario();
  const wrap = byId('sessionWrap');
  if (!scenario) {
    wrap.classList.add('hidden');
    return;
  }

  wrap.classList.remove('hidden');
  byId('sessionBadge').textContent = `Session #${state.dailySession.session_id}`;
  byId('scenarioBadge').textContent = `Scenario ${state.currentScenarioIndex + 1} / ${state.dailySession.scenarios.length}`;
  byId('scenarioTitle').textContent = scenario.title;
  byId('scenarioText').textContent = scenario.scenario_text;

  const optionsRoot = byId('scenarioOptions');
  optionsRoot.innerHTML = '';
  state.selectedOptionId = null;

  scenario.options.forEach((opt) => {
    const option = document.createElement('label');
    option.className = 'option';
    option.innerHTML = `
      <input type="radio" name="scenarioOption" value="${opt.id}" />
      <strong>${opt.option_label}</strong> ${opt.option_text}
    `;
    option.querySelector('input').addEventListener('change', () => {
      state.selectedOptionId = opt.id;
    });
    optionsRoot.appendChild(option);
  });

  byId('sessionFeedback').textContent = '';
}

function extractProfileMeta(profile) {
  const goals = profile?.goals_json || {};
  const traits = profile?.personality_traits_json || {};
  return {
    primary_goal: goals.primary_goal || 'communication',
    experience_level: goals.experience_level || 'mid',
    stress_level: traits.stress_level || 'medium',
  };
}

function isOnboardingComplete(profile) {
  if (!profile) return false;
  const meta = extractProfileMeta(profile);
  return Boolean(profile.onboarding_complete && profile.age && profile.country_code && profile.profession && meta.primary_goal);
}

function populateProfileForm(profile) {
  const meta = extractProfileMeta(profile);
  byId('profileDisplayName').value = profile.display_name || '';
  byId('profileAge').value = profile.age || '';
  byId('profileGender').value = profile.gender || '';
  byId('profileCountry').value = profile.country_code || 'GB';
  byId('profileProfession').value = profile.profession || '';
  byId('profileGoal').value = meta.primary_goal;
  byId('profileExperience').value = meta.experience_level;
  byId('profileStress').value = meta.stress_level;
}

function showOnboarding(profile) {
  if (profile) {
    const meta = extractProfileMeta(profile);
    byId('onboardingAge').value = profile.age || '';
    byId('onboardingGender').value = profile.gender || '';
    byId('onboardingCountry').value = profile.country_code || 'GB';
    byId('onboardingProfession').value = profile.profession || '';
    byId('onboardingGoal').value = meta.primary_goal;
    byId('onboardingExperience').value = meta.experience_level;
    byId('onboardingStress').value = meta.stress_level;
  }
  byId('onboardingModal').classList.remove('hidden');
}

function hideOnboarding() {
  byId('onboardingModal').classList.add('hidden');
}

function buildSignupProfilePayload() {
  return {
    display_name: byId('signupDisplayName').value.trim() || null,
    age: Number(byId('signupAge').value || 0) || null,
    gender: byId('signupGender').value || null,
    country_code: byId('signupCountry').value.trim().toUpperCase() || null,
    profession: byId('signupProfession').value.trim() || null,
    goals_json: {
      primary_goal: byId('signupGoal').value || 'communication',
      experience_level: byId('signupExperience').value || 'junior',
    },
    personality_traits_json: {
      stress_level: byId('signupStress').value || 'medium',
    },
    language: 'en',
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'Europe/London',
  };
}

async function saveOnboardingProfile() {
  if (!requireAuth()) return;

  const age = Number(byId('onboardingAge').value || 0) || null;
  const country = byId('onboardingCountry').value.trim().toUpperCase();
  const profession = byId('onboardingProfession').value.trim();

  if (!age || !country || !profession) {
    showMessage('Please fill age, country, and profession to continue.');
    return;
  }

  const profilePayload = {
    display_name: state.profile?.display_name || null,
    age,
    gender: byId('onboardingGender').value || null,
    country_code: country,
    profession,
    goals_json: {
      ...(state.profile?.goals_json || {}),
      primary_goal: byId('onboardingGoal').value,
      experience_level: byId('onboardingExperience').value,
    },
    personality_traits_json: {
      ...(state.profile?.personality_traits_json || {}),
      stress_level: byId('onboardingStress').value,
    },
    language: state.profile?.language || 'en',
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'Europe/London',
  };

  const updated = await api('/users/me/profile', {
    method: 'PUT',
    body: JSON.stringify(profilePayload),
  });
  state.profile = updated;
  populateProfileForm(updated);
  hideOnboarding();
  showMessage('Profile saved. Daily scenarios will now be more personalized.');
}

async function ensureProfileAfterAuth() {
  if (!requireAuth()) return;
  const profile = await api('/users/me/profile');
  state.profile = profile;
  populateProfileForm(profile);
  if (!isOnboardingComplete(profile) && state.role !== 'admin') {
    showOnboarding(profile);
  }
}

async function loadDashboard() {
  if (!requireAuth()) return;
  const data = await api('/progress/dashboard/me');
  renderMetrics('dashboardMetrics', [
    { label: 'Streak', value: `${data.streak_days} days` },
    { label: 'Completion 7d', value: `${data.completion_rate_7d}%` },
    { label: 'Total Sessions', value: data.total_sessions },
    { label: 'Traits Tracked', value: data.traits_tracked },
    { label: 'Achievements', value: data.achievement_count },
  ]);
}

async function loadProgress() {
  if (!requireAuth()) return;
  const progress = await api('/progress/me');
  const behavior = await api('/progress/behavioral-scores/me');
  renderMetrics('progressSummary', [
    { label: 'Streak Days', value: progress.streak_days },
    { label: 'Completion 7d', value: `${progress.completion_rate_7d}%` },
    { label: 'Total Sessions', value: progress.total_sessions },
    { label: 'Average Trait', value: behavior.average_score },
  ]);

  const traitList = byId('traitList');
  traitList.innerHTML = '';
  behavior.traits.forEach((t) => {
    const li = document.createElement('li');
    li.textContent = `${t.trait}: ${t.score}`;
    traitList.appendChild(li);
  });
}

async function loadAchievements() {
  if (!requireAuth()) return;
  const items = await api('/progress/achievements/me');
  const root = byId('achievementsList');
  root.innerHTML = '';
  if (!items.length) {
    root.innerHTML = '<article class="card">No achievements unlocked yet.</article>';
    return;
  }

  items.forEach((item) => {
    const card = document.createElement('article');
    card.className = 'card';
    card.innerHTML = `
      <h3>${item.name}</h3>
      <p>${item.description}</p>
      <p class="small">Points: ${item.points} | Unlocked: ${new Date(item.unlocked_at).toLocaleString()}</p>
    `;
    root.appendChild(card);
  });
}

async function loadLeaderboard() {
  if (!requireAuth()) return;
  const rows = await api('/progress/leaderboard?period=all_time&limit=25');
  const body = byId('leaderboardBody');
  body.innerHTML = '';
  rows.forEach((row) => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${row.rank}</td><td>${row.display_name}</td><td>${row.score}</td>`;
    body.appendChild(tr);
  });
}

async function loadProfile() {
  if (!requireAuth()) return;
  const profile = await api('/users/me/profile');
  state.profile = profile;
  populateProfileForm(profile);
}

async function saveProfile() {
  if (!requireAuth()) return;

  const updated = await api('/users/me/profile', {
    method: 'PUT',
    body: JSON.stringify({
      display_name: byId('profileDisplayName').value.trim() || null,
      age: Number(byId('profileAge').value || 0) || null,
      gender: byId('profileGender').value || null,
      country_code: byId('profileCountry').value.trim().toUpperCase() || null,
      profession: byId('profileProfession').value.trim() || null,
      goals_json: {
        ...(state.profile?.goals_json || {}),
        primary_goal: byId('profileGoal').value,
        experience_level: byId('profileExperience').value,
      },
      personality_traits_json: {
        ...(state.profile?.personality_traits_json || {}),
        stress_level: byId('profileStress').value,
      },
      language: 'en',
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'Europe/London',
    }),
  });

  state.profile = updated;
  state.dailySession = null;
  state.currentScenarioIndex = 0;
  state.selectedOptionId = null;
  state.answeredScenarioIds = [];
  showMessage('Profile saved. Reload Daily Session to get updated LLM scenarios.');
}

async function loadDailySession() {
  if (!requireAuth()) return;

  state.dailySession = await api('/scenarios/daily');
  state.currentScenarioIndex = 0;
  state.answeredScenarioIds = [];
  byId('freeTextResponse').value = '';
  renderScenario();
}

async function submitAnswer() {
  if (!requireAuth()) return;
  const scenario = currentScenario();
  if (!scenario) {
    showMessage('Load your daily session first.');
    return;
  }
  if (!state.selectedOptionId) {
    showMessage('Please select an option.');
    return;
  }

  const feedback = await api(`/sessions/${state.dailySession.session_id}/answers`, {
    method: 'POST',
    body: JSON.stringify({
      scenario_id: scenario.id,
      selected_option_id: state.selectedOptionId,
      free_text_response: byId('freeTextResponse').value.trim() || null,
      confidence: 3,
      response_time_ms: 0,
    }),
  });

  state.answeredScenarioIds.push(scenario.id);
  byId('sessionFeedback').textContent = feedback.explanation;
  await Promise.all([loadDashboard(), loadProgress(), loadAchievements(), loadLeaderboard()]);
}

function nextScenario() {
  if (!state.dailySession) return;
  if (state.currentScenarioIndex < state.dailySession.scenarios.length - 1) {
    state.currentScenarioIndex += 1;
    byId('freeTextResponse').value = '';
    renderScenario();
  } else {
    showMessage('All scenarios for today are done.');
  }
}

async function completeSession() {
  if (!requireAuth() || !state.dailySession) return;
  await api(`/sessions/${state.dailySession.session_id}/complete`, { method: 'POST' });
  showMessage('Session marked complete.');
}

async function loadResults() {
  if (!requireAuth()) {
    return;
  }

  if (!state.dailySession) {
    state.dailySession = await api('/sessions', {
      method: 'POST',
      body: JSON.stringify({}),
    });
  }

  const root = byId('resultsList');
  root.innerHTML = '';

  let scenarioIds = [...state.answeredScenarioIds];
  if (!scenarioIds.length) {
    const sessionData = await api(`/sessions/${state.dailySession.session_id}`);
    scenarioIds = [...new Set((sessionData.responses || []).map((r) => r.scenario_id).filter(Boolean))];
  }

  if (!scenarioIds.length) {
    root.innerHTML = '<article class="card">No answered scenarios yet.</article>';
    return;
  }

  for (const scenarioId of scenarioIds) {
    const explanation = await api(`/sessions/${state.dailySession.session_id}/explanations/${scenarioId}`);
    const card = document.createElement('article');
    card.className = 'card';
    card.innerHTML = `
      <h3>Scenario #${scenarioId}</h3>
      <p>${explanation.explanation}</p>
      <p class="small">LLM: ${explanation.llm_used ? 'enabled' : 'fallback'} | Trait deltas: ${JSON.stringify(explanation.trait_deltas)}</p>
    `;
    root.appendChild(card);
  }
}

async function loadAdminHealth() {
  if (!requireAuth() || !requireAdmin()) return;
  const data = await api('/admin/health');
  renderMetrics('adminHealth', [
    { label: 'Scenarios', value: data.scenario_count },
    { label: 'Review Queue', value: data.moderation_review_queue },
    { label: 'Active Sessions', value: data.active_sessions },
  ]);
}

async function createCategory() {
  if (!requireAuth() || !requireAdmin()) return;
  await api('/admin/categories', {
    method: 'POST',
    body: JSON.stringify({
      name: byId('categoryName').value.trim(),
      description: byId('categoryDescription').value.trim(),
    }),
  });
  showMessage('Category created.');
}

async function createScenario() {
  if (!requireAuth() || !requireAdmin()) return;
  await api('/admin/scenarios', {
    method: 'POST',
    body: JSON.stringify({
      category_id: Number(byId('scenarioCategoryId').value || 0),
      title: byId('scenarioTitleInput').value.trim(),
      scenario_text: byId('scenarioTextInput').value.trim(),
      difficulty: 3,
      culture_tags_json: ['GB'],
      profession_tags_json: [],
      options: [
        { option_label: 'A', option_text: 'Respond impulsively and escalate.', is_correct: false, rubric_vector_json: { communication: -1.0 } },
        { option_label: 'B', option_text: 'Pause, clarify goals, and de-escalate constructively.', is_correct: true, rubric_vector_json: { communication: 1.0, emotional_intelligence: 1.0 } },
        { option_label: 'C', option_text: 'Avoid the discussion entirely.', is_correct: false, rubric_vector_json: { decision_making: -0.8 } },
        { option_label: 'D', option_text: 'Delegate without context.', is_correct: false, rubric_vector_json: { leadership: -0.6 } },
      ],
    }),
  });
  showMessage('Scenario created.');
}

async function loadAdminScenarios() {
  if (!requireAuth() || !requireAdmin()) return;
  const rows = await api('/admin/scenarios?limit=100');
  const list = byId('scenarioList');
  list.innerHTML = '';
  rows.forEach((s) => {
    const li = document.createElement('li');
    li.textContent = `#${s.id} | ${s.title} | category ${s.category_id} | difficulty ${s.difficulty}`;
    list.appendChild(li);
  });
}

async function loadAdminAnalytics() {
  if (!requireAuth() || !requireAdmin()) return;
  const data = await api('/admin/analytics/overview');
  renderMetrics('adminAnalytics', [
    { label: 'Total Users', value: data.total_users },
    { label: 'Total Scenarios', value: data.total_scenarios },
    { label: 'Completed Sessions 7d', value: data.completed_sessions_7d },
    { label: 'Pending Review', value: data.pending_review },
  ]);
}

async function loadAdminUsers() {
  if (!requireAuth() || !requireAdmin()) return;
  const users = await api('/admin/users');
  const body = byId('adminUsersBody');
  body.innerHTML = '';
  users.forEach((u) => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${u.id}</td><td>${u.email}</td><td>${u.role}</td><td>${u.status}</td>`;
    body.appendChild(tr);
  });
}

function attachEvents() {
  byId('apiBase').value = state.apiBase;

  byId('menuToggleBtn').addEventListener('click', () => byId('sidenav').classList.toggle('open'));

  byId('saveApiBtn').addEventListener('click', () => {
    state.apiBase = byId('apiBase').value.trim().replace(/\/$/, '');
    localStorage.setItem('apiBase', state.apiBase);
    showMessage('API base URL saved.');
  });

  byId('logoutBtn').addEventListener('click', clearAuth);

  navButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const page = btn.dataset.page;
      if (!page) return;
      if (page.startsWith('admin') && state.role !== 'admin') {
        showMessage('Admin access required.');
        return;
      }
      setPage(page);
      if (page === 'profile' && state.token) loadProfile().catch((e) => showMessage(e.message));
    });
  });

  navJumps.forEach((btn) => {
    btn.addEventListener('click', () => {
      const page = btn.dataset.page;
      if (page) setPage(page);
    });
  });

  byId('onboardingSaveBtn').addEventListener('click', () => saveOnboardingProfile().catch((e) => showMessage(e.message)));
  byId('onboardingSkipBtn').addEventListener('click', () => hideOnboarding());

  byId('signupBtn').addEventListener('click', async () => {
    try {
      const signupRole = byId('signupRole').value;
      const signupProfile = buildSignupProfilePayload();
      if (signupRole === 'user' && (!signupProfile.age || !signupProfile.country_code || !signupProfile.profession)) {
        showMessage('For first-time signup, please fill age, country, and profession.');
        return;
      }

      const auth = await api('/auth/signup', {
        method: 'POST',
        body: JSON.stringify({
          email: byId('signupEmail').value.trim(),
          password: byId('signupPassword').value,
          role: signupRole,
        }),
      });
      saveAuth(auth);

      if (signupRole !== 'admin') {
        const updated = await api('/users/me/profile', {
          method: 'PUT',
          body: JSON.stringify(signupProfile),
        });
        state.profile = updated;
      }

      setPage('dashboard');
      await Promise.all([loadDashboard(), ensureProfileAfterAuth()]);
      showMessage('Account created and logged in.');
    } catch (error) {
      showMessage(error.message);
    }
  });

  byId('loginBtn').addEventListener('click', async () => {
    try {
      const auth = await api('/auth/login', {
        method: 'POST',
        body: JSON.stringify({
          email: byId('loginEmail').value.trim(),
          password: byId('loginPassword').value,
        }),
      });
      saveAuth(auth);
      setPage('dashboard');
      await Promise.all([loadDashboard(), loadLeaderboard(), ensureProfileAfterAuth()]);
      showMessage('Logged in successfully.');
    } catch (error) {
      showMessage(error.message);
    }
  });

  byId('refreshDashboardBtn').addEventListener('click', () => loadDashboard().catch((e) => showMessage(e.message)));
  byId('loadDailyBtn').addEventListener('click', () => loadDailySession().catch((e) => showMessage(e.message)));
  byId('submitAnswerBtn').addEventListener('click', () => submitAnswer().catch((e) => showMessage(e.message)));
  byId('nextScenarioBtn').addEventListener('click', nextScenario);
  byId('completeSessionBtn').addEventListener('click', () => completeSession().catch((e) => showMessage(e.message)));

  byId('loadResultsBtn').addEventListener('click', () => loadResults().catch((e) => showMessage(e.message)));
  byId('loadProgressBtn').addEventListener('click', () => loadProgress().catch((e) => showMessage(e.message)));
  byId('loadAchievementsBtn').addEventListener('click', () => loadAchievements().catch((e) => showMessage(e.message)));
  byId('loadLeaderboardBtn').addEventListener('click', () => loadLeaderboard().catch((e) => showMessage(e.message)));
  byId('saveProfileBtn').addEventListener('click', () => saveProfile().catch((e) => showMessage(e.message)));

  byId('loadAdminHealthBtn').addEventListener('click', () => loadAdminHealth().catch((e) => showMessage(e.message)));
  byId('createCategoryBtn').addEventListener('click', () => createCategory().catch((e) => showMessage(e.message)));
  byId('createScenarioBtn').addEventListener('click', () => createScenario().catch((e) => showMessage(e.message)));
  byId('loadScenariosBtn').addEventListener('click', () => loadAdminScenarios().catch((e) => showMessage(e.message)));
  byId('loadAdminAnalyticsBtn').addEventListener('click', () => loadAdminAnalytics().catch((e) => showMessage(e.message)));
  byId('loadAdminUsersBtn').addEventListener('click', () => loadAdminUsers().catch((e) => showMessage(e.message)));
}

function bootstrap() {
  attachEvents();
  setIdentityUi();
  setPage('landing');

  if (state.token) {
    Promise.all([loadDashboard(), loadLeaderboard(), ensureProfileAfterAuth()]).catch(() => undefined);
  }
}

bootstrap();
