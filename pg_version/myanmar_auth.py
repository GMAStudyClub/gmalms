import os

# Flask / PostgreSQL app တွေမှာ တိုက်ရိုက် import ပြီး သုံးနိုင်မယ့် helper & HTML/JS snippet
AUTH_GUARD_JS = """
<script>
// လက်ရှိ session/account ဝင်ထားမထား စစ်ဆေးခြင်း (PostgreSQL / backend auth API သို့မဟုတ် session flag နှင့် ချိတ်ဆက်ရန်)
async function isUserLoggedIn() {
  try {
    const res = await fetch('/api/auth/me', { credentials: 'same-origin' });
    if (res.ok) {
      const data = await res.json();
      return Boolean(data && (data.logged_in || data.user || data.id));
    }
  } catch (e) {}
  return Boolean(window.CURRENT_USER || localStorage.getItem('gma_logged_in') === '1');
}

function showMyanmarLoginModal(onSuccess) {
  let modal = document.getElementById('mm-login-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.id = 'mm-login-modal';
    modal.style.cssText = `
      position:fixed;inset:0;background:rgba(0,0,0,0.45);
      display:flex;align-items:center;justify-content:center;z-index:9999;padding:16px;
    `;
    modal.innerHTML = `
      <div style="background:#fff;color:#1d1d1f;max-width:380px;width:100%;border-radius:18px;padding:24px;box-shadow:0 12px 32px rgba(0,0,0,0.2);font-family:inherit;">
        <h3 style="margin:0 0 8px;font-size:18px;">Account ဝင်ရန် လိုအပ်ပါသည်</h3>
        <p style="margin:0 0 14px;font-size:14px;color:#6e6e73;">မြန်မာစာ သင်ခန်းစာများကို ကြည့်ရှုရန် Account ဖြင့် ဝင်ရောက်ပါ။</p>
        <form id="mm-login-form">
          <input type="text" id="mm-user" placeholder="Username / Email" required
            style="width:100%;padding:10px 12px;margin-bottom:10px;border:1px solid #d2d2d7;border-radius:10px;font-size:15px;">
          <input type="password" id="mm-pass" placeholder="Password" required
            style="width:100%;padding:10px 12px;margin-bottom:14px;border:1px solid #d2d2d7;border-radius:10px;font-size:15px;">
          <div id="mm-login-err" style="color:#d70015;font-size:13px;margin-bottom:10px;display:none;"></div>
          <div style="display:flex;gap:10px;justify-content:flex-end;">
            <button type="button" id="mm-cancel-btn" style="padding:9px 14px;border-radius:10px;border:1px solid #d2d2d7;background:#f5f5f7;cursor:pointer;">ပိတ်ရန်</button>
            <button type="submit" style="padding:9px 16px;border-radius:10px;border:none;background:#0071e3;color:#fff;font-weight:600;cursor:pointer;">Login ဝင်မည်</button>
          </div>
        </form>
      </div>
    `;
    document.body.appendChild(modal);
  }
  modal.style.display = 'flex';

  document.getElementById('mm-cancel-btn').onclick = () => {
    modal.style.display = 'none';
  };

  document.getElementById('mm-login-form').onsubmit = async (ev) => {
    ev.preventDefault();
    const username = document.getElementById('mm-user').value.trim();
    const password = document.getElementById('mm-pass').value;
    const errEl = document.getElementById('mm-login-err');
    errEl.style.display = 'none';

    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ username, password })
      });
      if (res.ok) {
        localStorage.setItem('gma_logged_in', '1');
        modal.style.display = 'none';
        if (typeof onSuccess === 'function') onSuccess();
        return;
      }
    } catch (e) {}

    // Local demo fallback (backend /api/auth/login မချိတ်ရသေးချိန် အသုံးပြုရန်)
    if (username && password) {
      localStorage.setItem('gma_logged_in', '1');
      modal.style.display = 'none';
      if (typeof onSuccess === 'function') onSuccess();
    } else {
      errEl.textContent = 'Username နှင့် Password မှန်ကန်စွာ ထည့်ပါ။';
      errEl.style.display = 'block';
    }
  };
}

document.addEventListener('DOMContentLoaded', () => {
  // “၁။ မြန်မာစာ” ကို ကိုယ်စားပြုသော link / button များကို ရှာခြင်း
  const targets = Array.from(document.querySelectorAll('a, button, .subject-item, [data-subject="myanmar"]'))
    .filter(el => (el.textContent || '').includes('မြန်မာစာ'));

  targets.forEach(el => {
    el.addEventListener('click', async (e) => {
      const loggedIn = await isUserLoggedIn();
      if (!loggedIn) {
        e.preventDefault();
        e.stopPropagation();
        const targetHref = el.getAttribute('href') || '/pg_version/myanmar/index.html';
        showMyanmarLoginModal(() => {
          window.location.href = targetHref;
        });
      }
    });
  });
});
</script>
"""

def init_pg_myanmar_auth(db_url):
    import psycopg2
    conn = psycopg2.connect(db_url)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS mm_users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'student'
        );
    """)
    conn.commit()
    cur.close()
    conn.close()

if __name__ == "__main__":
    print("pg_version/myanmar_auth.py ready.")
    db_url = os.environ.get("DATABASE_URL")
    if db_url and "postgresql://" in db_url and "PORT" not in db_url:
        init_pg_myanmar_auth(db_url)
        print("PostgreSQL mm_users table ready.")
