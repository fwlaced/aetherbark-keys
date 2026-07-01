from flask import Flask, request, jsonify, render_template_string, session, redirect, url_for
from flask_cors import CORS
import sqlite3
import secrets
import time
import json
import os
from functools import wraps

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)  # Secret key for sessions
CORS(app)

# ==================== DASHBOARD PASSWORD ====================
DASHBOARD_PASSWORD = "loner111"

# ==================== LOGIN REQUIRED DECORATOR ====================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== HTML TEMPLATES ====================

LOGIN_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>AetherBark - Login</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #14161c;
            color: #dcdce6;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
            margin: 0;
        }
        .login-box {
            background: #1e212a;
            padding: 40px;
            border-radius: 12px;
            border: 1px solid #2a2e3a;
            width: 350px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.5);
        }
        h1 {
            color: #64b4ff;
            text-align: center;
            margin-bottom: 30px;
            font-weight: 300;
        }
        input {
            width: 100%;
            padding: 12px 15px;
            border: 1px solid #3a3e4a;
            border-radius: 6px;
            background: #2a2e3a;
            color: #dcdce6;
            font-size: 16px;
            margin-bottom: 15px;
            box-sizing: border-box;
        }
        button {
            width: 100%;
            padding: 12px;
            border: none;
            border-radius: 6px;
            background: #64b4ff;
            color: #14161c;
            font-weight: bold;
            font-size: 16px;
            cursor: pointer;
            transition: background 0.3s;
        }
        button:hover { background: #4a8fd0; }
        .error {
            color: #ff6b6b;
            text-align: center;
            margin-bottom: 15px;
        }
        .logo {
            text-align: center;
            font-size: 48px;
            margin-bottom: 10px;
        }
        .sub {
            text-align: center;
            color: #888;
            font-size: 14px;
            margin-bottom: 20px;
        }
    </style>
</head>
<body>
    <div class="login-box">
        <div class="logo">🔑</div>
        <h1>AetherBark</h1>
        <div class="sub">Key Management System</div>
        {% if error %}
        <div class="error">❌ {{ error }}</div>
        {% endif %}
        <form method="POST">
            <input type="password" name="password" placeholder="Enter dashboard password..." autofocus>
            <button type="submit">Unlock Dashboard</button>
        </form>
    </div>
</body>
</html>
'''

DASHBOARD_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>AetherBark Key Manager</title>
    <style>
        * { box-sizing: border-box; }
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #14161c;
            color: #dcdce6;
            padding: 20px;
            max-width: 1200px;
            margin: 0 auto;
        }
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 2px solid #64b4ff;
            padding-bottom: 10px;
            margin-bottom: 20px;
        }
        h1 { color: #64b4ff; margin: 0; }
        .logout-btn {
            background: #ff6b6b;
            padding: 8px 20px;
            border: none;
            border-radius: 6px;
            color: white;
            font-weight: bold;
            cursor: pointer;
        }
        .logout-btn:hover { background: #cc5555; }
        .panel {
            background: #1e212a;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            border: 1px solid #2a2e3a;
        }
        h2 { color: #64b4ff; margin-top: 0; }
        input, button {
            padding: 10px 15px;
            border: 1px solid #3a3e4a;
            border-radius: 5px;
            background: #2a2e3a;
            color: #dcdce6;
            font-size: 14px;
        }
        button {
            background: #64b4ff;
            color: #14161c;
            font-weight: bold;
            cursor: pointer;
            border: none;
            transition: background 0.3s;
        }
        button:hover { background: #4a8fd0; }
        button.danger { background: #ff6b6b; }
        button.danger:hover { background: #cc5555; }
        button.success { background: #4ade80; }
        button.success:hover { background: #3ab86a; }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }
        th, td {
            padding: 10px;
            text-align: left;
            border-bottom: 1px solid #2a2e3a;
        }
        th { color: #64b4ff; }
        .status-active { color: #4ade80; }
        .status-inactive { color: #ff6b6b; }
        .status-locked { color: #fbbf24; }
        .key-input { min-width: 250px; }
        .response-box {
            background: #2a2e3a;
            padding: 15px;
            border-radius: 5px;
            margin-top: 10px;
            border-left: 4px solid #64b4ff;
        }
        .flex { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
        .hwid-display {
            background: #0a0c12;
            padding: 5px 10px;
            border-radius: 4px;
            font-family: monospace;
            color: #64b4ff;
            border: 1px solid #2a2e3a;
        }
        .status-online {
            color: #4ade80;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🔑 AetherBark Key Management</h1>
        <div>
            <span class="status-online">● Online</span>
            <a href="/logout"><button class="logout-btn">Logout</button></a>
        </div>
    </div>
    
    <!-- Generate Key Panel -->
    <div class="panel">
        <h2>📝 Generate New Key</h2>
        <div class="flex">
            <label>Expiry Days:</label>
            <input type="number" id="expiryDays" value="30" style="width:80px;">
            <button onclick="generateKey()" class="success">Generate Key</button>
        </div>
        <div id="generateResult" class="response-box" style="display:none;"></div>
    </div>

    <!-- Validate Key Panel -->
    <div class="panel">
        <h2>🔍 Validate Key</h2>
        <div class="flex">
            <input type="text" id="validateKey" placeholder="Enter key (e.g., AB-XXXX-XXXX-XXXX)" class="key-input">
            <input type="text" id="validateHwid" placeholder="Enter HWID to test" class="key-input">
            <button onclick="validateKey()">Validate</button>
        </div>
        <div id="validateResult" class="response-box" style="display:none;"></div>
    </div>

    <!-- Key List Panel -->
    <div class="panel">
        <h2>📋 All Keys</h2>
        <button onclick="listKeys()" style="margin-bottom:10px;">🔄 Refresh List</button>
        <div id="keyList"><p>Loading keys...</p></div>
    </div>

    <!-- Admin Panel -->
    <div class="panel">
        <h2>⚙️ Admin Actions</h2>
        <div class="flex">
            <input type="text" id="adminKey" placeholder="Enter key..." class="key-input">
            <button onclick="blacklistKey()" class="danger">🚫 Blacklist</button>
            <button onclick="resetHwid()" class="">🔄 Reset HWID</button>
            <button onclick="deleteKey()" class="danger">🗑️ Delete</button>
        </div>
        <div id="adminResult" class="response-box" style="display:none;"></div>
    </div>

    <script>
        const API_BASE = window.location.origin;

        function showResult(elementId, message, isError = false) {
            const el = document.getElementById(elementId);
            el.style.display = 'block';
            el.style.borderLeftColor = isError ? '#ff6b6b' : '#4ade80';
            el.innerHTML = '<strong>' + (isError ? '❌' : '✅') + '</strong> ' + message;
        }

        async function fetchAPI(endpoint, data) {
            try {
                const response = await fetch(API_BASE + endpoint, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                return await response.json();
            } catch (e) {
                return { status: 'error', message: 'Connection failed: ' + e.message };
            }
        }

        async function generateKey() {
            const days = document.getElementById('expiryDays').value;
            const result = await fetchAPI('/generate', { expiry_days: parseInt(days) || 30 });
            if (result.status === 'success') {
                showResult('generateResult', '✅ Generated: <strong style="color:#64b4ff;">' + result.key + '</strong> (' + result.expiry_days + ' days)');
            } else {
                showResult('generateResult', '❌ Error: ' + result.message, true);
            }
            listKeys();
        }

        async function validateKey() {
            const key = document.getElementById('validateKey').value.trim();
            const hwid = document.getElementById('validateHwid').value.trim();
            if (!key || !hwid) {
                showResult('validateResult', '⚠️ Please enter both key and HWID', true);
                return;
            }
            const result = await fetchAPI('/validate', { key: key, hwid: hwid });
            if (result.status === 'success') {
                showResult('validateResult', '✅ ' + result.message);
            } else {
                showResult('validateResult', '❌ ' + (result.message || 'Invalid key'), true);
            }
        }

        async function listKeys() {
            try {
                const response = await fetch(API_BASE + '/list_keys');
                const data = await response.json();
                if (!data.keys || data.keys.length === 0) {
                    document.getElementById('keyList').innerHTML = '<p>No keys found. Generate one above!</p>';
                    return;
                }
                let html = `<table>
                    <tr>
                        <th>Key</th>
                        <th>HWID (Locked)</th>
                        <th>Expiry</th>
                        <th>Status</th>
                        <th>Created</th>
                    </tr>`;
                for (const k of data.keys) {
                    let status = 'Active';
                    let color = 'status-active';
                    if (k.blacklisted) { status = 'Blacklisted'; color = 'status-inactive'; }
                    else if (k.hwid) { status = 'Locked'; color = 'status-locked'; }
                    
                    const expiryDate = k.expiry ? new Date(k.expiry * 1000).toLocaleDateString() : '—';
                    const createdDate = k.created ? new Date(k.created * 1000).toLocaleDateString() : '—';
                    
                    html += `<tr>
                        <td><strong style="color:#64b4ff;">${k.key}</strong></td>
                        <td>${k.hwid || '—'}</td>
                        <td>${expiryDate}</td>
                        <td class="${color}">${status}</td>
                        <td>${createdDate}</td>
                    </tr>`;
                }
                html += '</table>';
                document.getElementById('keyList').innerHTML = html;
            } catch(e) {
                document.getElementById('keyList').innerHTML = '<p style="color:#ff6b6b;">❌ Failed to load keys</p>';
            }
        }

        async function blacklistKey() {
            const key = document.getElementById('adminKey').value.trim();
            if (!key) { showResult('adminResult', '⚠️ Please enter a key', true); return; }
            const result = await fetchAPI('/blacklist', { key: key });
            if (result.status === 'success') {
                showResult('adminResult', '✅ Blacklisted: ' + key);
            } else {
                showResult('adminResult', '❌ Error: ' + result.message, true);
            }
            listKeys();
        }

        async function resetHwid() {
            const key = document.getElementById('adminKey').value.trim();
            if (!key) { showResult('adminResult', '⚠️ Please enter a key', true); return; }
            const result = await fetchAPI('/reset_hwid', { key: key });
            if (result.status === 'success') {
                showResult('adminResult', '✅ HWID reset for: ' + key);
            } else {
                showResult('adminResult', '❌ Error: ' + result.message, true);
            }
            listKeys();
        }

        async function deleteKey() {
            const key = document.getElementById('adminKey').value.trim();
            if (!key) { showResult('adminResult', '⚠️ Please enter a key', true); return; }
            if (!confirm('Are you sure you want to DELETE key: ' + key + '?')) return;
            const result = await fetchAPI('/delete_key', { key: key });
            if (result.status === 'success') {
                showResult('adminResult', '✅ Deleted: ' + key);
            } else {
                showResult('adminResult', '❌ Error: ' + result.message, true);
            }
            listKeys();
        }

        // Load keys on page load
        listKeys();
    </script>
</body>
</html>
'''

# ==================== DATABASE ====================
def init_db():
    conn = sqlite3.connect('keys.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS licenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            hwid TEXT DEFAULT NULL,
            expiry INTEGER DEFAULT NULL,
            blacklisted INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT (strftime('%s', 'now'))
        )
    ''')
    c.execute('CREATE INDEX IF NOT EXISTS idx_key ON licenses(key)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_hwid ON licenses(hwid)')
    conn.commit()
    conn.close()

# ==================== ROUTES ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        password = request.form.get('password', '')
        if password == DASHBOARD_PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('dashboard'))
        return render_template_string(LOGIN_TEMPLATE, error='Invalid password. Try again.')
    return render_template_string(LOGIN_TEMPLATE, error=None)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def home():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template_string(DASHBOARD_TEMPLATE)

@app.route('/generate', methods=['POST'])
@login_required
def generate_key():
    data = request.get_json()
    expiry_days = data.get('expiry_days', 30)
    
    parts = []
    for i in range(3):
        parts.append(secrets.token_hex(4).upper())
    key = 'AB-' + '-'.join(parts)
    
    conn = sqlite3.connect('keys.db')
    c = conn.cursor()
    expiry_time = int(time.time()) + (expiry_days * 86400)
    c.execute('INSERT INTO licenses (key, expiry) VALUES (?, ?)', (key, expiry_time))
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'success', 'key': key, 'expiry_days': expiry_days})

@app.route('/validate', methods=['POST'])
def validate_key():
    data = request.get_json()
    if not data or 'key' not in data or 'hwid' not in data:
        return jsonify({'status': 'error', 'message': 'Missing key or hwid'}), 400
    
    key = data['key'].strip().upper()
    hwid = data['hwid'].strip()
    current_time = int(time.time())
    
    conn = sqlite3.connect('keys.db')
    c = conn.cursor()
    c.execute('SELECT hwid, expiry, blacklisted FROM licenses WHERE key = ?', (key,))
    row = c.fetchone()
    
    if not row:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Key not found'}), 404
    
    stored_hwid, expiry, blacklisted = row
    
    if blacklisted == 1:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Key is blacklisted'}), 403
    
    if expiry and current_time > expiry:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Key expired'}), 403
    
    if stored_hwid is None:
        c.execute('UPDATE licenses SET hwid = ? WHERE key = ?', (hwid, key))
        conn.commit()
        conn.close()
        return jsonify({'status': 'success', 'message': 'Key activated and locked to this HWID'})
    
    elif stored_hwid == hwid:
        conn.close()
        return jsonify({'status': 'success', 'message': 'Key valid'})
    
    else:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Key is locked to another HWID'}), 403

@app.route('/blacklist', methods=['POST'])
@login_required
def blacklist_key():
    data = request.get_json()
    key = data.get('key', '').strip().upper()
    if not key:
        return jsonify({'status': 'error', 'message': 'Missing key'}), 400
    
    conn = sqlite3.connect('keys.db')
    c = conn.cursor()
    c.execute('UPDATE licenses SET blacklisted = 1 WHERE key = ?', (key,))
    if c.rowcount == 0:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Key not found'}), 404
    conn.commit()
    conn.close()
    return jsonify({'status': 'success', 'message': f'Key {key} blacklisted'})

@app.route('/reset_hwid', methods=['POST'])
@login_required
def reset_hwid():
    data = request.get_json()
    key = data.get('key', '').strip().upper()
    if not key:
        return jsonify({'status': 'error', 'message': 'Missing key'}), 400
    
    conn = sqlite3.connect('keys.db')
    c = conn.cursor()
    c.execute('UPDATE licenses SET hwid = NULL WHERE key = ?', (key,))
    if c.rowcount == 0:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Key not found'}), 404
    conn.commit()
    conn.close()
    return jsonify({'status': 'success', 'message': f'HWID reset for {key}'})

@app.route('/delete_key', methods=['POST'])
@login_required
def delete_key():
    data = request.get_json()
    key = data.get('key', '').strip().upper()
    if not key:
        return jsonify({'status': 'error', 'message': 'Missing key'}), 400
    
    conn = sqlite3.connect('keys.db')
    c = conn.cursor()
    c.execute('DELETE FROM licenses WHERE key = ?', (key,))
    if c.rowcount == 0:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Key not found'}), 404
    conn.commit()
    conn.close()
    return jsonify({'status': 'success', 'message': f'Key {key} deleted'})

@app.route('/list_keys', methods=['GET'])
@login_required
def list_keys():
    conn = sqlite3.connect('keys.db')
    c = conn.cursor()
    c.execute('SELECT key, hwid, expiry, blacklisted, created_at FROM licenses ORDER BY created_at DESC')
    rows = c.fetchall()
    conn.close()
    
    keys = [{'key': r[0], 'hwid': r[1], 'expiry': r[2], 'blacklisted': r[3], 'created': r[4]} for r in rows]
    return jsonify({'keys': keys})

# ==================== MAIN ====================
if __name__ == '__main__':
    init_db()
    print("=" * 50)
    print("🔑 AetherBark Key Management System")
    print("=" * 50)
    print("📱 Open your browser and go to:")
    print("   ➜ http://127.0.0.1:5000")
    print("   ➜ http://localhost:5000")
    print("")
    print("🔐 Dashboard Password: loner111")
    print("=" * 50)
    print("⚠️  Press CTRL+C to stop the server")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=True)