import os

base_dir = os.path.expanduser("~/gmalms/pg_version/myanmar")
os.makedirs(base_dir, exist_ok=True)

CSS = """
:root {
  --bg: #f5f5f7;
  --surface: #ffffff;
  --text: #1d1d1f;
  --muted: #6e6e73;
  --accent: #0071e3;
  --border: #d2d2d7;
  --soft: #f0f6ff;
  --done: #1b7f3b;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 24px 16px 96px;
  font-family: -apple-system, BlinkMacSystemFont, "Noto Sans Myanmar", "Padauk", sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.88;
  font-size: 16px;
}
.wrap { max-width: 880px; margin: 0 auto; }
.nav { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }
.nav a {
  text-decoration: none;
  color: var(--accent);
  background: var(--surface);
  border: 1px solid var(--border);
  padding: 8px 14px;
  border-radius: 999px;
  font-size: 14px;
  font-weight: 500;
}
.nav a.active {
  background: var(--accent);
  color: #ffffff;
  border-color: var(--accent);
}
.nav a.done-step::after { content: " ✓"; }
.nav a.locked-step { opacity: 0.55; }
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 20px;
  padding: 26px;
  margin-bottom: 20px;
}
.tag {
  display: inline-block;
  font-size: 12px;
  color: var(--muted);
  background: var(--bg);
  padding: 4px 10px;
  border-radius: 8px;
  margin-bottom: 10px;
}
h1 { font-size: 26px; margin: 0 0 10px; line-height: 1.4; }
h2 { font-size: 20px; margin: 24px 0 10px; line-height: 1.5; color: var(--accent); }
p { margin: 0 0 14px; }
ul, ol { margin: 0 0 16px; padding-left: 22px; }
li { margin-bottom: 7px; }
.box {
  background: var(--soft);
  border-left: 4px solid var(--accent);
  padding: 14px 16px;
  border-radius: 12px;
  margin: 14px 0;
}
.status-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px 14px;
  margin-top: 18px;
  font-size: 14px;
}
.complete-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}
.done-badge {
  color: var(--done);
  font-weight: 700;
}
.pager {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 22px;
}
.btn {
  display: inline-block;
  text-decoration: none;
  padding: 11px 18px;
  border-radius: 12px;
  font-weight: 600;
  font-size: 15px;
  border: 1px solid var(--border);
  cursor: pointer;
}
.btn-back {
  background: var(--surface);
  color: var(--text);
}
.btn-next {
  background: var(--accent);
  color: #ffffff;
  border-color: var(--accent);
  margin-left: auto;
}
.btn-next.disabled {
  background: #a1a1a6;
  border-color: #a1a1a6;
  cursor: not-allowed;
}
.warn-msg {
  color: #c41e1e;
  font-size: 14px;
  margin-top: 10px;
  min-height: 20px;
}
"""

ORDER = [
    ("index.html", "မာတိကာ"),
    ("part1-speaking.html", "အပိုင်း-၁ အပြော"),
    ("part2-reading.html", "အပိုင်း-၂ အဖတ်အရွတ်"),
    ("part3-writing.html", "အပိုင်း-၃ အရေး"),
]

def build_html(step_idx, title, tag, content):
    prev_file = ORDER[step_idx - 1][0] if step_idx > 0 else None
    next_file = ORDER[step_idx + 1][0] if step_idx < len(ORDER) - 1 else None
    fname = ORDER[step_idx][0]

    nav_links = []
    for i, (href, label) in enumerate(ORDER):
        cls = "active" if i == step_idx else ""
        nav_links.append(f'<a href="{href}" data-step="{i}" class="{cls}">{i + 1}. {label}</a>')
    nav_html = "\n".join(nav_links)

    back_html = (
        f'<a id="btn-back" class="btn btn-back" href="{prev_file}">← Back</a>'
        if prev_file else
        '<span class="btn btn-back" style="opacity:0.45;pointer-events:none;">← Back</span>'
    )

    if next_file:
        next_html = f'<a id="btn-next" class="btn btn-next" href="{next_file}" data-next="{next_file}">Next →</a>'
    else:
        next_html = '<a id="btn-next" class="btn btn-next" href="index.html" data-finish="1">ပြီးဆုံးပါပြီ (မာတိကာ) ✓</a>'

    seq_script = f"""
<script>
(function() {{
  var STEP_IDX = {step_idx};
  var TOTAL_STEPS = {len(ORDER)};
  var STORAGE_KEY = 'gmalms_g12_mm_completed_step';

  function getCompletedStep() {{
    var v = parseInt(localStorage.getItem(STORAGE_KEY) || '-1', 10);
    return isNaN(v) ? -1 : v;
  }}

  function setCompletedStep(val) {{
    var cur = getCompletedStep();
    if (val > cur) {{
      localStorage.setItem(STORAGE_KEY, String(val));
    }}
  }}

  var chk = document.getElementById('chk-complete');
  var badge = document.getElementById('done-badge');
  var warn = document.getElementById('warn-msg');
  var nextBtn = document.getElementById('btn-next');

  function refreshUI() {{
    var comp = getCompletedStep();
    var isDone = (STEP_IDX <= comp);
    if (chk) chk.checked = isDone;
    if (badge) {{
      badge.textContent = isDone ? 'ပြီးမြောက်ပါပြီ ✓' : 'မပြီးသေးပါ (အမှန်ခြစ်ပါ)';
    }}

    // Top nav steps: ပြီးမြောက်ပြီးသား သို့မဟုတ် လက်ရှိ/နောက်တစ်ဆင့်သာ ဝင်ခွင့်ပြုမည် (မကျော်နိုင်)
    document.querySelectorAll('.nav a[data-step]').forEach(function(a) {{
      var s = parseInt(a.getAttribute('data-step'), 10);
      a.classList.remove('done-step', 'locked-step');
      if (s <= comp) {{
        a.classList.add('done-step');
      }}
      if (s > comp + 1 && s !== STEP_IDX) {{
        a.classList.add('locked-step');
      }}
    }});

    if (nextBtn && nextBtn.getAttribute('data-next')) {{
      if (!isDone) {{
        nextBtn.classList.add('disabled');
      }} else {{
        nextBtn.classList.remove('disabled');
      }}
    }}
  }}

  if (chk) {{
    chk.addEventListener('change', function() {{
      if (chk.checked) {{
        // ရှေ့သင်ခန်းစာ မပြီးသေးရင် ကျော်ပြီး ခြစ်လို့မရအောင် စစ်ခြင်း
        if (STEP_IDX > 0 && getCompletedStep() < STEP_IDX - 1) {{
          chk.checked = false;
          if (warn) warn.textContent = 'အရင် သင်ခန်းစာအမှတ် ' + STEP_IDX + ' ကို အစဉ်လိုက် ပြီးမြောက်အောင် အရင်လေ့လာပါ။';
          return;
        }}
        setCompletedStep(STEP_IDX);
        if (warn) warn.textContent = '';
      }} else {{
        // ပြီးမြောက်ပြီးသားကို ပြန်ဖြုတ်လိုပါက အဲဒီအဆင့်အထိ ပြန်ချိန်မည်
        localStorage.setItem(STORAGE_KEY, String(STEP_IDX - 1));
      }}
      refreshUI();
    }});
  }}

  // Top nav မှ သင်ခန်းစာကျော်နှိပ်ခြင်းကို တားဆီးခြင်း
  document.querySelectorAll('.nav a[data-step]').forEach(function(a) {{
    a.addEventListener('click', function(e) {{
      var targetStep = parseInt(a.getAttribute('data-step'), 10);
      var comp = getCompletedStep();
      if (targetStep > comp + 1) {{
        e.preventDefault();
        if (warn) {{
          warn.textContent = 'သင်ခန်းစာများကို ကျော်၍ မရပါ။ သင်ခန်းစာအမှတ် ' + (comp + 2) + ' ကို အစဉ်လိုက် ပြီးမြောက်အောင် အရင်လေ့လာပါ။';
        }}
      }}
    }});
  }});

  if (nextBtn) {{
    nextBtn.addEventListener('click', function(e) {{
      var comp = getCompletedStep();
      if (STEP_IDX > comp) {{
        e.preventDefault();
        if (warn) {{
          warn.textContent = 'ဤသင်ခန်းစာကို လေ့လာပြီးကြောင်း အမှန်ခြစ် (✓) နှိပ်ပြီးမှ Next ဖြင့် ဆက်သွားနိုင်ပါမည်။';
        }}
      }}
    }});
  }}

  refreshUI();
}})();
</script>
"""

    return f"""<!DOCTYPE html>
<html lang="my">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <nav class="nav">{nav_html}</nav>
  <article class="card">
    <div class="tag">{tag}</div>
    <h1>{title}</h1>
    {content}

    <div class="status-bar">
      <label class="complete-row">
        <input type="checkbox" id="chk-complete">
        <span>ဤသင်ခန်းစာကို လေ့လာပြီးမြောက်ပါသည်</span>
      </label>
      <span id="done-badge" class="done-badge"></span>
    </div>
    <div id="warn-msg" class="warn-msg"></div>

    <div class="pager">
      {back_html}
      {next_html}
    </div>
  </article>
</div>
{seq_script}
</body>
</html>
"""

pages = [
    (
        0,
        "index.html",
        "ဒွါဒသမတန်း မြန်မာစာ (Grade 12 Myanmar)",
        "GMA EdTechMM • ကျောင်းသုံးစာအုပ်",
        """
        <p>ပြည်ထောင်စုသမ္မတမြန်မာနိုင်ငံတော် ပညာရေးဝန်ကြီးဌာန — ဒွါဒသမတန်း (Grade 12) မြန်မာစာ ကျောင်းသုံးစာအုပ်ကို သင်ခန်းစာအလိုက် အစဉ်လိုက် လေ့လာနိုင်ရန် စီစဉ်ထားပါသည်။</p>
        <div class="box">
          <strong>အစဉ်လိုက် လေ့လာမှု စည်းမျဉ်း:</strong> သင်ခန်းစာတစ်ခုစီကို ဖတ်ရှုလေ့လာပြီး <em>“ဤသင်ခန်းစာကို လေ့လာပြီးမြောက်ပါသည်”</em> ကို အမှန်ခြစ်ပြီးမှ <strong>Next</strong> ဖြင့် နောက်သင်ခန်းစာသို့ အစဉ်လိုက် ဆက်သွားနိုင်ပါမည်။
        </div>
        <h2>သင်ယူရမည့် အပိုင်းများ</h2>
        <ul>
          <li><strong>၁. မာတိကာ:</strong> သင်ရိုးဖွဲ့စည်းပုံနှင့် လေ့လာမှုအစီအစဉ်</li>
          <li><strong>၂. အပိုင်း-၁ အပြောသင်ခန်းစာ:</strong> မွမ်းမံသံများ၊ အပြောအဆိုနည်းလမ်းများနှင့် စကားပြောပရိယာယ်/ယဉ်ကျေးချေငံမှု လမ်းညွှန်များ</li>
          <li><strong>၃. အပိုင်း-၂ အဖတ်အရွတ်သင်ခန်းစာ:</strong> မြန်မာစကားပြေ (၈) ပုဒ်၊ မြန်မာကဗျာ (၈) ပုဒ်နှင့် ရေသည်ပြဇာတ်</li>
          <li><strong>၄. အပိုင်း-၃ အရေးသင်ခန်းစာ:</strong> အကြောင်းအရာရွေးချယ်မှုနှင့် နယ်နိမိတ်ကန့်သတ်မှု၊ အစီအစဉ်ဖွဲ့စည်းခြင်း၊ ရေးဟန်အမျိုးမျိုး အသုံးပြုခြင်း</li>
        </ul>
        """,
    ),
    (
        1,
        "part1-speaking.html",
        "အပိုင်း-၁: အပြောသင်ခန်းစာ",
        "Grade 12 Myanmar • အပိုင်း-၁",
        """
        <h2>အခန်း ၁။ စကားပြောရာတွင်ပါဝင်သောမွမ်းမံသံများ</h2>
        <ul>
          <li><strong>အသံအနိမ့်အမြင့်သဘောတရား:</strong> အသံကြိုး၏ အလျား၊ အထူအပါးနှင့် တင်းအားတို့အပေါ် မူတည်၍ နိမ့်မြင့်သံ ဖြစ်ပေါ်သည်။</li>
          <li><strong>အသံအလေးအပေါ့သဘောတရား:</strong> ဝဏ္ဏ သို့မဟုတ် အသံတစ်သံ ထုတ်လုပ်ရာတွင် အသုံးပြုသော အားထုတ်မှုပမာဏဖြစ်သည်။</li>
          <li><strong>အသံအနှေးအမြန်သဘောတရား:</strong> တစ်မိနစ်အတွင်း ပြောဆိုသော စကားလုံးအရေအတွက်ဖြင့် တိုင်းတာသည်။</li>
        </ul>
        <h2>အခန်း ၂။ အပြောအဆိုဆိုင်ရာနည်းလမ်းများ</h2>
        <p>ထိထိရောက်ရောက် စကားပြောဆိုခြင်း၊ အသံနေအသံထားနှင့် ကြားနိုင်မှု/ရှင်းလင်းပီသမှုတို့ကို ညှိနှိုင်းပြောဆိုခြင်းနှင့် စကားပြောကောင်းဖြစ်ရန် နည်းတိုများကို လေ့လာရသည်။</p>
        <h2>အခန်း ၃။ အပြောအဆိုဆိုင်ရာပရိယာယ်များ</h2>
        <p>ပေါင်းဖွဲ့စည်းလုံးမှုနည်းပရိယာယ်၊ လေးစားလိုက်လျောမှုနည်းပရိယာယ်၊ အကြိုလမ်းခင်းစကားများနှင့် ယဉ်ကျေးချေငံမှုလမ်းညွှန် (၆) ရပ်တို့ကို လေ့လာရသည်။</p>
        """,
    ),
    (
        2,
        "part2-reading.html",
        "အပိုင်း-၂: အဖတ်အရွတ်သင်ခန်းစာ",
        "Grade 12 Myanmar • အပိုင်း-၂",
        """
        <h2>အခန်း ၁။ မြန်မာစကားပြေရွေးချယ်ချက် (၈ ပုဒ်)</h2>
        <ol>
          <li>ညောင်ရမ်းကြီးသမီး (ပုဂံခေတ်)</li>
          <li>သစ္စာနှင့်ပညာ (အင်းဝခေတ် — ရှင်မဟာသီလဝံသ)</li>
          <li>ခေတ် (ကိုလိုနီခေတ် — တင်မောင်မြင့် / သိပ္ပံမောင်ဝ)</li>
          <li>မလုပ်မစား (ကိုလိုနီခေတ် — ပီမိုးနင်း)</li>
          <li>စာဘူးတောင်း (လွတ်လပ်ရေးခေတ် — ဒဂုန်ဦးစန်းငွေ)</li>
          <li>ဦးဖေမောင်တင် (လွတ်လပ်ရေးခေတ် — မင်းယုဝေ)</li>
          <li>အဖြူနှင့်အနက် (မျက်မှောက်ခေတ် — မောင်ခင်မင်/ဓနုဖြူ)</li>
          <li>စိတ်ဓာတ်ရင့်ကျက်တည်ငြိမ်ခြင်း (မျက်မှောက်ခေတ် — ဒေါက်တာကျော်စိန်)</li>
        </ol>
        <h2>အခန်း ၂။ မြန်မာကဗျာရွေးချယ်ချက် (၈ ပုဒ်)</h2>
        <p>ပေါ်နွေလလျှင်၊ ငါ့ကိုလွယ် အမယ်ကြီးနှင့်၊ ဩဝါဒထူးပျို့၊ ပေါင်းရှစ်ယောက် ကောက်စိုက်သူ၊ အညာမင်္ဂလာဆောင်၊ ကမ္ဗောဇသို့၊ လက်ဖက်ရည်ကြမ်းဝိုင်း၊ ပဒေသာလက်ရာ။</p>
        <h2>အခန်း ၃။ မြန်မာပြဇာတ်ရွေးချယ်ချက်</h2>
        <p>ရေသည်ပြဇာတ် (နောက်ခံ၊ အင်္ဂါရပ်၊ ဇာတ်စကား၊ ရသနှင့် အသိအမြင်)။</p>
        """,
    ),
    (
        3,
        "part3-writing.html",
        "အပိုင်း-၃: အရေးသင်ခန်းစာ",
        "Grade 12 Myanmar • အပိုင်း-၃",
        """
        <h2>အခန်း ၁။ စာရေးသားရန်အကြောင်းအရာရွေးချယ်မှု</h2>
        <p>အကြောင်းအရာရွေးချယ်မှုနှင့် မလုပ်မဖြစ် ပြုလုပ်ရသည့် အကြောင်းအရာ၏ နယ်နိမိတ်ကန့်သတ်မှုကို စနစ်တကျ သတ်မှတ်ရသည်။</p>
        <h2>အခန်း ၂။ စာရေးသားရန် အကြောင်းအရာစီစဉ်ဖွဲ့စည်းခြင်း</h2>
        <p>အချက်အလက်များကို စနစ်တကျ စီစဉ်ဖွဲ့စည်းခြင်းနှင့် အစီအစဉ်ကောင်း၏ သဘောလက္ခဏာ (၃) ရပ်တို့ကို လေ့လာရသည်။</p>
        <h2>အခန်း ၃။ ရေးဟန်အမျိုးမျိုးကို အသုံးပြုခြင်း</h2>
        <p>ရေးဟန်၏ သွင်ပြင် (၃) ရပ်နှင့် “စကားပြေရေးဟန်ကောင်း၏ အခြေခံလက္ခဏာများ” တို့ကို လေ့လာပြီး လက်တွေ့ရေးသား လေ့ကျင့်ရသည်။</p>
        """,
    ),
]

for step_idx, fname, title, tag, body_html in pages:
    html_out = build_html(step_idx, title, tag, body_html)
    with open(os.path.join(base_dir, fname), "w", encoding="utf-8") as f:
        f.write(html_out)

print("PostgreSQL စာသားမပါဘဲ Back/Next နှင့် အစဉ်လိုက်ပြီးမြောက်မှုစနစ်ပါ HTML ဖိုင်များ ထုတ်ပြီးပါပြီ။")
