<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>BioLedger — Role-Based Carbon & E-Waste Portal</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: #F6F9F5; --surface: #FFFFFF; --sage: #3D6B4C; --sage-light: #E8F2EA;
      --text: #1F2D24; --muted: #5F7366; --border: #DCE6DE; --amber: #D98A2B; --danger: #B8423E;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', sans-serif; }
    body { background: var(--bg); color: var(--text); min-height: 100vh; }

    /* AUTH SCREEN */
    .auth-wrap {
      min-height: 100vh; display: grid; place-items: center; padding: 1.5rem;
    }
    .auth-card {
      width: 100%; max-width: 420px; background: var(--surface);
      border: 1px solid var(--border); border-radius: 16px; padding: 2rem;
      box-shadow: 0 10px 30px rgba(31,45,36,0.06);
    }
    .auth-logo { display: flex; align-items: center; gap: 0.7rem; margin-bottom: 1.2rem; }
    .brand-icon {
      width: 40px; height: 40px; border-radius: 10px; background: var(--sage);
      color: #fff; display: grid; place-items: center; font-size: 1.2rem;
    }
    .auth-tabs { display: flex; gap: 0.5rem; margin-bottom: 1.2rem; }
    .auth-tabs button {
      flex: 1; padding: 0.55rem; border-radius: 8px; border: 1px solid var(--border);
      background: #fff; cursor: pointer; font-weight: 600; font-size: 0.85rem;
    }
    .auth-tabs button.active { background: var(--sage); color: #fff; border-color: var(--sage); }

    /* MAIN APP */
    header {
      background: var(--surface); border-bottom: 1px solid var(--border);
      padding: 0.9rem 1.8rem; display: flex; justify-content: space-between;
      align-items: center; flex-wrap: wrap; gap: 0.8rem;
    }
    nav { display: flex; gap: 0.45rem; flex-wrap: wrap; align-items: center; }
    nav button {
      background: transparent; border: 1px solid var(--border); color: var(--text);
      padding: 0.45rem 0.9rem; border-radius: 8px; cursor: pointer; font-weight: 500; font-size: 0.85rem;
    }
    nav button.active, nav button:hover { background: var(--sage); color: #fff; border-color: var(--sage); }
    .logout-btn { border-color: #E8C5C4 !important; color: var(--danger) !important; }
    .logout-btn:hover { background: var(--danger) !important; color: #fff !important; }

    main { max-width: 1120px; margin: 1.6rem auto; padding: 0 1.2rem; }
    .tab { display: none; }
    .tab.active { display: block; }
    .hidden { display: none !important; }

    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 1rem; margin-bottom: 1.4rem; }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 1.25rem; }
    .kpi-label { font-size: 0.8rem; color: var(--muted); font-weight: 500; }
    .kpi-val { font-size: 1.75rem; font-weight: 700; color: var(--sage); margin-top: 0.3rem; }

    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem; }
    @media (max-width: 820px) { .grid-2 { grid-template-columns: 1fr; } }

    h2 { font-size: 1.05rem; margin-bottom: 0.9rem; }
    table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
    th, td { text-align: left; padding: 0.65rem 0.5rem; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); font-size: 0.76rem; text-transform: uppercase; }

    .badge { display: inline-block; padding: 0.2rem 0.55rem; border-radius: 999px; font-size: 0.72rem; font-weight: 600; background: var(--sage-light); color: var(--sage); }
    .badge.warn { background: #FDF3E3; color: var(--amber); }
    .badge.err { background: #FCEAEA; color: var(--danger); }

    form { display: grid; gap: 0.75rem; }
    label { font-size: 0.8rem; font-weight: 600; color: var(--muted); display: block; margin-bottom: 0.2rem; }
    input, select, textarea { width: 100%; padding: 0.55rem 0.7rem; border: 1px solid var(--border); border-radius: 8px; font-size: 0.88rem; }
    .btn { background: var(--sage); color: #fff; border: none; padding: 0.6rem 1rem; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 0.85rem; }
    .btn-sm { padding: 0.35rem 0.65rem; font-size: 0.78rem; border-radius: 6px; border: none; cursor: pointer; font-weight: 600; }
    .btn-approve { background: var(--sage); color: #fff; }
    .btn-reject { background: var(--danger); color: #fff; margin-left: 0.3rem; }

    .demo-box { margin-top: 1.1rem; padding: 0.75rem; background: var(--sage-light); border-radius: 8px; font-size: 0.78rem; color: var(--text); line-height: 1.5; }
    .toast { position: fixed; bottom: 1.2rem; right: 1.2rem; background: var(--sage); color: #fff; padding: 0.75rem 1.1rem; border-radius: 10px; font-size: 0.85rem; display: none; z-index: 999; }
    .toast.err { background: var(--danger); }
  </style>
</head>
<body>

  <!-- LOGIN / REGISTER SCREEN -->
  <div id="authScreen" class="auth-wrap">
    <div class="auth-card">
      <div class="auth-logo">
        <div class="brand-icon">🌱</div>
        <div>
          <h1 style="font-size:1.3rem; color:var(--sage);">BioLedger</h1>
          <p style="font-size:0.78rem; color:var(--muted);">Campus Carbon & E-Waste Portal</p>
        </div>
      </div>

      <div class="auth-tabs">
        <button id="tabLoginBtn" class="active" onclick="toggleAuth('login')">Sign In</button>
        <button id="tabRegBtn" onclick="toggleAuth('register')">New User Sign Up</button>
      </div>

      <form id="loginForm">
        <div><label>Username</label><input id="l_user" placeholder="e.g. student or admin" required /></div>
        <div><label>Password</label><input id="l_pass" type="password" placeholder="Enter password" required /></div>
        <button type="submit" class="btn">Log In to BioLedger</button>
      </form>

      <form id="registerForm" class="hidden">
        <div><label>Full Name</label><input id="r_name" placeholder="e.g. Ayesha Khan" required /></div>
        <div><label>Username</label><input id="r_user" placeholder="Choose a username" required /></div>
        <div><label>Password</label><input id="r_pass" type="password" placeholder="Min 4 characters" required /></div>
        <button type="submit" class="btn">Create User Account</button>
      </form>

      <div class="demo-box">
        <strong>Default Accounts:</strong><br/>
        • <strong>Admin:</strong> <code>admin</code> / <code>admin123</code><br/>
        • <strong>User:</strong> <code>student</code> / <code>student123</code>
      </div>
    </div>
  </div>

  <!-- MAIN PORTAL (SHOWN AFTER LOGIN) -->
  <div id="appScreen" class="hidden">
    <header>
      <div style="display:flex; align-items:center; gap:0.7rem;">
        <div class="brand-icon">🌱</div>
        <div>
          <h1 style="font-size:1.15rem; color:var(--sage);">BioLedger</h1>
          <p style="font-size:0.76rem; color:var(--muted);" id="userWelcome"></p>
        </div>
      </div>
      <nav>
        <button class="active" onclick="showTab('dashboard', this)">Dashboard</button>
        <button onclick="showTab('reports', this)" id="navReportsBtn">Submit Report</button>
        <button class="admin-only hidden" onclick="showTab('adminControl', this)">Admin Controls</button>
        <button class="admin-only hidden" onclick="showTab('timetravel', this)">Time-Travel Audit</button>
        <button class="logout-btn" onclick="logout()">Logout</button>
      </nav>
    </header>

    <main>
      <!-- TAB 1: DASHBOARD -->
      <section id="dashboard" class="tab active">
        <div class="kpi-grid">
          <div class="card"><div class="kpi-label">Total CO₂ Saved</div><div class="kpi-val" id="kpi-co2">0 kg</div></div>
          <div class="card"><div class="kpi-label">E-Waste Diverted</div><div class="kpi-val" id="kpi-ewaste">0 kg</div></div>
          <div class="card"><div class="kpi-label">Equivalent Trees</div><div class="kpi-val" id="kpi-trees">0</div></div>
          <div class="card"><div class="kpi-label">Pending Reports</div><div class="kpi-val" id="kpi-pending">0</div></div>
        </div>
        <div class="grid-2">
          <div class="card">
            <h2>Department Green Score (Materialized View)</h2>
            <canvas id="deptChart" height="190"></canvas>
          </div>
          <div class="card">
            <h2>Sustainability Leaderboard</h2>
            <table>
              <thead><tr><th>Department</th><th>Assets</th><th>E-Waste</th><th>CO₂ Saved</th></tr></thead>
              <tbody id="leaderboard-body"></tbody>
            </table>
          </div>
        </div>
      </section>

      <!-- TAB 2: USER DATA ENTRY & ADMIN APPROVALS -->
      <section id="reports" class="tab">
        <div class="grid-2">
          <div class="card">
            <h2>Submit Repair / E-Waste Report</h2>
            <form id="requestForm">
              <div><label>Select Campus Asset</label><select id="req_asset"></select></div>
              <div>
                <label>Recommended Action</label>
                <select id="req_action">
                  <option value="REPAIRED_REUSED">Repair & Reuse (Saves 70% CO₂)</option>
                  <option value="E_WASTE_RECYCLED">Send to Certified E-Waste Recycling (Saves 30% CO₂)</option>
                  <option value="UNDER_REPAIR">Mark Under Repair</option>
                </select>
              </div>
              <div><label>Issue / Reason</label><textarea id="req_reason" rows="3" placeholder="Describe the condition of the device..." required></textarea></div>
              <button type="submit" class="btn">Submit Report to Admin</button>
            </form>
          </div>

          <div class="card">
            <h2 id="reqTableTitle">Submitted Reports</h2>
            <table>
              <thead><tr><th>Asset</th><th>Action</th><th>By</th><th>Status / Control</th></tr></thead>
              <tbody id="requests-body"></tbody>
            </table>
          </div>
        </div>
      </section>

      <!-- TAB 3: ADMIN CONTROLS (ADMIN ONLY) -->
      <section id="adminControl" class="tab">
        <div class="grid-2">
          <div class="card">
            <h2>Register New Campus Asset</h2>
            <form id="assetForm">
              <div><label>Asset Tag</label><input id="a_tag" placeholder="e.g. CSE-PC-108" required /></div>
              <div><label>Asset Name</label><input id="a_name" placeholder="e.g. Dell Latitude 5420" required /></div>
              <div><label>Category</label><input id="a_cat" placeholder="e.g. Laptop / Lab PC" required /></div>
              <div><label>Weight (kg)</label><input id="a_weight" type="number" step="0.01" required /></div>
              <div><label>Embodied Carbon (kg CO₂e)</label><input id="a_carbon" type="number" step="0.01" required /></div>
              <div><label>Department</label><select id="a_dept"></select></div>
              <button type="submit" class="btn">Add Asset</button>
            </form>
          </div>

          <div class="card">
            <h2>Direct Lifecycle Override (Fires Trigger)</h2>
            <form id="lifecycleForm">
              <div><label>Select Asset</label><select id="l_asset"></select></div>
              <div>
                <label>New Status</label>
                <select id="l_status">
                  <option value="REPAIRED_REUSED">REPAIRED_REUSED</option>
                  <option value="E_WASTE_RECYCLED">E_WASTE_RECYCLED</option>
                  <option value="UNDER_REPAIR">UNDER_REPAIR</option>
                  <option value="DISPOSED">DISPOSED</option>
                </select>
              </div>
              <div><label>Effective Date</label><input id="l_date" type="date" required /></div>
              <div><label>Admin Notes</label><textarea id="l_notes" rows="2"></textarea></div>
              <button type="submit" class="btn">Update Lifecycle</button>
            </form>
          </div>
        </div>
      </section>

      <!-- TAB 4: TIME-TRAVEL AUDIT (ADMIN ONLY) -->
      <section id="timetravel" class="tab">
        <div class="card">
          <h2>Bitemporal "As-Of" Audit</h2>
          <p style="font-size:0.84rem; color:var(--muted); margin-bottom:1rem;">
            Pick any date to query PostgreSQL <code>tstzrange @> target_timestamp</code> and inspect historical asset states.
          </p>
          <div style="display:flex; gap:0.75rem; max-width:420px; margin-bottom:1.2rem;">
            <input type="date" id="tt-date" />
            <button class="btn" onclick="runTimeTravel()">Rewind DB</button>
          </div>
          <table>
            <thead><tr><th>Tag</th><th>Asset</th><th>Department</th><th>Status</th><th>Notes</th></tr></thead>
            <tbody id="tt-body"></tbody>
          </table>
        </div>
      </section>
    </main>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    let currentUser = null;
    let chartInstance = null;

    function notify(msg, isErr = false) {
      const t = document.getElementById('toast');
      t.textContent = msg;
      t.className = isErr ? 'toast err' : 'toast';
      t.style.display = 'block';
      setTimeout(() => t.style.display = 'none', 3500);
    }

    function toggleAuth(mode) {
      document.getElementById('loginForm').classList.toggle('hidden', mode !== 'login');
      document.getElementById('registerForm').classList.toggle('hidden', mode !== 'register');
      document.getElementById('tabLoginBtn').classList.toggle('active', mode === 'login');
      document.getElementById('tabRegBtn').classList.toggle('active', mode === 'register');
    }

    function showTab(id, btn) {
      document.querySelectorAll('.tab').forEach(el => el.classList.remove('active'));
      document.querySelectorAll('nav button').forEach(el => el.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      if (btn) btn.classList.add('active');
    }

    async function initApp(user) {
      currentUser = user;
      document.getElementById('authScreen').classList.add('hidden');
      document.getElementById('appScreen').classList.remove('hidden');
      document.getElementById('userWelcome').textContent = `${user.full_name} (${user.role.toUpperCase()})`;

      const isAdmin = user.role === 'admin';
      document.querySelectorAll('.admin-only').forEach(el => el.classList.toggle('hidden', !isAdmin));
      document.getElementById('navReportsBtn').textContent = isAdmin ? 'Approvals & Reports' : 'Submit Report';
      document.getElementById('reqTableTitle').textContent = isAdmin ? 'All User Reports (Admin Approval Queue)' : 'My Submitted Reports';

      const today = new Date().toISOString().split('T')[0];
      document.getElementById('l_date').value = today;
      document.getElementById('tt-date').value = today;

      await Promise.all([loadDashboard(), loadAssetsAndDepts(), loadRequests()]);
      if (isAdmin) runTimeTravel();
    }

    async function loadDashboard() {
      const res = await fetch('/api/dashboard');
      const data = await res.json();
      if (!res.ok) return notify(data.error, true);
      document.getElementById('kpi-co2').textContent = `${data.total_co2_saved_kg} kg`;
      document.getElementById('kpi-ewaste').textContent = `${data.total_ewaste_diverted_kg} kg`;
      document.getElementById('kpi-trees').textContent = data.trees_equivalent;
      document.getElementById('kpi-pending').textContent = data.pending_requests;

      document.getElementById('leaderboard-body').innerHTML = data.leaderboard.map(r => `
        <tr><td><strong>${r.dept_name}</strong></td><td>${r.total_assets}</td><td>${r.total_ewaste_diverted_kg} kg</td><td><span class="badge">${r.total_co2_saved_kg} kg</span></td></tr>
      `).join('');

      const ctx = document.getElementById('deptChart').getContext('2d');
      if (chartInstance) chartInstance.destroy();
      chartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: data.leaderboard.map(r => r.dept_name),
          datasets: [{ label: 'CO₂ Saved (kg)', data: data.leaderboard.map(r => r.total_co2_saved_kg), backgroundColor: '#3D6B4C', borderRadius: 6 }]
        },
        options: { responsive: true, plugins: { legend: { display: false } } }
      });
    }

    async function loadAssetsAndDepts() {
      const [dRes, aRes] = await Promise.all([fetch('/api/departments'), fetch('/api/assets')]);
      const depts = await dRes.json();
      const assets = await aRes.json();
      if (Array.isArray(depts)) {
        document.getElementById('a_dept').innerHTML = depts.map(d => `<option value="${d.dept_id}">${d.dept_name}</option>`).join('');
      }
      if (Array.isArray(assets)) {
        const opts = assets.map(a => `<option value="${a.asset_id}">${a.asset_tag} — ${a.asset_name}</option>`).join('');
        document.getElementById('req_asset').innerHTML = opts;
        document.getElementById('l_asset').innerHTML = opts;
      }
    }

    async function loadRequests() {
      const res = await fetch('/api/requests');
      const rows = await res.json();
      const body = document.getElementById('requests-body');
      if (!Array.isArray(rows) || !rows.length) {
        body.innerHTML = '<tr><td colspan="4" style="color:var(--muted);">No reports submitted yet.</td></tr>';
        return;
      }
      body.innerHTML = rows.map(r => {
        let control = `<span class="badge ${r.approval_status === 'PENDING' ? 'warn' : r.approval_status === 'REJECTED' ? 'err' : ''}">${r.approval_status}</span>`;
        if (currentUser.role === 'admin' && r.approval_status === 'PENDING') {
          control = `
            <button class="btn-sm btn-approve" onclick="decideReq(${r.request_id}, 'APPROVED')">Approve</button>
            <button class="btn-sm btn-reject" onclick="decideReq(${r.request_id}, 'REJECTED')">Reject</button>`;
        }
        return `<tr>
          <td><strong>${r.assets ? r.assets.asset_tag : r.asset_id}</strong><br/><span style="font-size:0.75rem;color:var(--muted);">${r.reason}</span></td>
          <td>${r.requested_action}</td>
          <td>${r.submitted_by}</td>
          <td>${control}</td>
        </tr>`;
      }).join('');
    }

    async function decideReq(id, decision) {
      const res = await fetch(`/api/admin/requests/${id}/${decision}`, { method: 'POST' });
      const out = await res.json();
      if (!res.ok) return notify(out.error, true);
      notify(out.message);
      loadRequests();
      loadDashboard();
    }

    async function runTimeTravel() {
      const date = document.getElementById('tt-date').value;
      const res = await fetch(`/api/time-travel?date=${date}`);
      const data = await res.json();
      if (!res.ok) return;
      const body = document.getElementById('tt-body');
      if (!data.records.length) {
        body.innerHTML = '<tr><td colspan="5" style="color:var(--muted);">No assets active on this date.</td></tr>';
        return;
      }
      body.innerHTML = data.records.map(r => `
        <tr><td><strong>${r.asset_tag}</strong></td><td>${r.asset_name}</td><td>${r.dept_name || '-'}</td><td><span class="badge">${r.status}</span></td><td>${r.notes || ''}</td></tr>
      `).join('');
    }

    document.getElementById('loginForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const res = await fetch('/api/login', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: document.getElementById('l_user').value, password: document.getElementById('l_pass').value })
      });
      const out = await res.json();
      if (!res.ok) return notify(out.error, true);
      notify(out.message);
      initApp(out.user);
    });

    document.getElementById('registerForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const res = await fetch('/api/register', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          full_name: document.getElementById('r_name').value,
          username: document.getElementById('r_user').value,
          password: document.getElementById('r_pass').value
        })
      });
      const out = await res.json();
      if (!res.ok) return notify(out.error, true);
      notify(out.message);
      e.target.reset();
      toggleAuth('login');
    });

    document.getElementById('requestForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const res = await fetch('/api/requests', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          asset_id: document.getElementById('req_asset').value,
          requested_action: document.getElementById('req_action').value,
          reason: document.getElementById('req_reason').value
        })
      });
      const out = await res.json();
      if (!res.ok) return notify(out.error, true);
      notify(out.message);
      e.target.reset();
      loadRequests();
      loadDashboard();
    });

    document.getElementById('assetForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const res = await fetch('/api/assets', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          asset_tag: document.getElementById('a_tag').value,
          asset_name: document.getElementById('a_name').value,
          category: document.getElementById('a_cat').value,
          weight_kg: document.getElementById('a_weight').value,
          embodied_carbon_kg: document.getElementById('a_carbon').value,
          dept_id: document.getElementById('a_dept').value
        })
      });
      const out = await res.json();
      if (!res.ok) return notify(out.error, true);
      notify(out.message);
      e.target.reset();
      loadAssetsAndDepts();
      loadDashboard();
    });

    document.getElementById('lifecycleForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const res = await fetch('/api/lifecycle', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          asset_id: document.getElementById('l_asset').value,
          status: document.getElementById('l_status').value,
          valid_from: document.getElementById('l_date').value,
          notes: document.getElementById('l_notes').value
        })
      });
      const out = await res.json();
      if (!res.ok) return notify(out.error, true);
      notify(out.message);
      loadDashboard();
    });

    async function logout() {
      await fetch('/api/logout', { method: 'POST' });
      location.reload();
    }

    // Auto-check session on page load
    fetch('/api/me').then(r => r.json()).then(d => { if (d.user) initApp(d.user); });
  </script>
</body>
</html>
