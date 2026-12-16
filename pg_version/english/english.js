
const EN_ORDER = ["unit01", "unit02", "unit03", "review01", "poem01", "unit04", "unit05", "unit06", "review02", "poem02", "unit07", "unit08", "unit09", "review03", "poem03", "unit10", "unit11", "unit12", "review04", "poem04"];
const STORAGE_KEY = "gmalms_en_done_v1";

function getDoneSet() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return new Set(raw ? JSON.parse(raw) : []);
  } catch (e) {
    return new Set();
  }
}

function saveDoneSet(setObj) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(setObj)));
}

function isUnlocked(lessonId) {
  const idx = EN_ORDER.indexOf(lessonId);
  if (idx <= 0) return true;
  const done = getDoneSet();
  return done.has(EN_ORDER[idx - 1]);
}

function initIndexPage() {
  const done = getDoneSet();
  const total = EN_ORDER.length;
  const pct = Math.round((done.size / total) * 100);
  const bar = document.getElementById("en-progress-bar");
  const txt = document.getElementById("en-progress-text");
  if (bar) bar.style.width = pct + "%";
  if (txt) txt.textContent = `ပြီးဆုံးမှု: ${done.size} / ${total} (${pct}%)`;

  EN_ORDER.forEach((id, idx) => {
    const el = document.getElementById("card-" + id);
    const badge = document.getElementById("badge-" + id);
    if (!el || !badge) return;
    if (done.has(id)) {
      el.classList.add("done");
      badge.className = "badge badge-done";
      badge.textContent = "✅ ပြီးပါပြီ";
    } else if (isUnlocked(id)) {
      el.classList.add("current");
      badge.className = "badge badge-open";
      badge.textContent = "📖 ဖတ်ရန်";
    } else {
      el.classList.add("locked");
      badge.className = "badge badge-lock";
      badge.textContent = "🔒 Lock";
      el.addEventListener("click", (e) => {
        e.preventDefault();
        alert("ရှေ့သင်ခန်းစာကို အရင်ပြီးဆုံးအောင် လေ့လာပါခင်ဗျာ။");
      });
    }
  });
}

function initLessonPage(lessonId, nextUrl) {
  if (!isUnlocked(lessonId)) {
    const main = document.getElementById("lesson-content");
    if (main) {
      main.innerHTML = `
        <div class="lock-wall">
          <h2>🔒 ဤသင်ခန်းစာကို ယာယီပိတ်ထားပါသည်</h2>
          <p>ရှေ့သင်ခန်းစာကို အရင်ပြီးဆုံးအောင် ဖတ်ရှုပြီး "ပြီးဆုံးပြီ" ခလုတ်ကို နှိပ်ပေးပါ။</p>
          <a href="index.html" class="nav-btn btn-next" style="display:inline-block;margin-top:10px;">မာတိကာသို့ ပြန်သွားမည်</a>
        </div>`;
    }
    return;
  }
  const done = getDoneSet();
  const btn = document.getElementById("btn-complete-next");
  if (btn) {
    if (done.has(lessonId)) {
      btn.classList.add("done");
      btn.textContent = nextUrl ? "✅ ပြီးပါပြီ · နောက်သင်ခန်းစာသို့ →" : "✅ အားလုံးပြီးဆုံးပါပြီ";
    }
    btn.addEventListener("click", () => {
      const s = getDoneSet();
      s.add(lessonId);
      saveDoneSet(s);
      if (nextUrl) {
        window.location.href = nextUrl;
      } else {
        alert("ဂုဏ်ယူပါတယ်! Grade 12 English Textbook တစ်အုပ်လုံး ပြီးဆုံးပါပြီ 🎉");
        window.location.href = "index.html";
      }
    });
  }
}

function toggleAns(id) {
  const box = document.getElementById(id);
  if (box) box.classList.toggle("open");
}

function resetEnProgress() {
  if (confirm("English သင်ခန်းစာ ပြီးဆုံးမှုမှတ်တမ်းကို အစမှပြန်စမလား?")) {
    localStorage.removeItem(STORAGE_KEY);
    location.reload();
  }
}
