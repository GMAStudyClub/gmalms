#!/data/data/com.termux/files/usr/bin/bash
set -e

echo "=== 1. Wrangler ကို Android (Termux) နှင့် ကိုက်ညီအောင် တပ်ဆင်နေသည် ==="
npm install -g wrangler --ignore-scripts || true

mkdir -p src .github/workflows

echo "=== 2. .assetsignore ဖန်တီးနေသည် ==="
cat << 'IGNORE' > .assetsignore
app.py
app.py.bak
gma_lms.db
patch_pg.py
populate_bio.py
requirements.txt
runtime.txt
Procfile
__pycache__/
src/
.git/
.github/
setup_cf.sh
wrangler.toml
IGNORE

echo "=== 3. wrangler.toml ဖန်တီးနေသည် ==="
cat << 'TOML' > wrangler.toml
name = "g12-lms-bot"
main = "src/worker.js"
compatibility_date = "2025-01-01"

[assets]
directory = "."
binding = "ASSETS"
TOML

echo "=== 4. Telegram Serverless Worker (src/worker.js) ရေးနေသည် ==="
cat << 'JS' > src/worker.js
export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === "/webhook" && request.method === "POST") {
      try {
        const update = await request.json();
        const message = update.message;

        if (message && message.chat) {
          const chatId = message.chat.id;
          const text = message.text || "";
          const lmsUrl = url.origin;

          if (text.startsWith("/start")) {
            await sendTelegramMessage(env.TELEGRAM_BOT_TOKEN, chatId, {
              text: "မင်္ဂလာပါ 🎓 *G12 LMS (STEAMS-1)* မှ ကြိုဆိုပါတယ်။\nအောက်ပါခလုတ်ကိုနှိပ်ပြီး သင်ခန်းစာများကို လေ့လာနိုင်ပါပြီ။",
              parse_mode: "Markdown",
              reply_markup: {
                inline_keyboard: [
                  [
                    {
                      text: "📚 G12 LMS ဖွင့်ရန်",
                      web_app: { url: lmsUrl }
                    }
                  ]
                ]
              }
            });
          } else {
            await sendTelegramMessage(env.TELEGRAM_BOT_TOKEN, chatId, {
              text: "G12 LMS ကို ဖွင့်ရန် /start ကို နှိပ်ပါ။"
            });
          }
        }
        return new Response("OK", { status: 200 });
      } catch (err) {
        return new Response("Error: " + err.message, { status: 500 });
      }
    }

    return env.ASSETS.fetch(request);
  }
};

async function sendTelegramMessage(token, chatId, payload) {
  const endpoint = `https://api.telegram.org/bot${token}/sendMessage`;
  await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chatId, ...payload })
  });
}
JS

echo "=== 5. GitHub Actions Auto-Deploy (.github/workflows/deploy.yml) ဖန်တီးနေသည် ==="
cat << 'YML' > .github/workflows/deploy.yml
name: Deploy G12 LMS to Cloudflare

on:
  push:
    branches:
      - main

jobs:
  deploy:
    runs-on: ubuntu-latest
    name: Deploy to Cloudflare Workers
    steps:
      - uses: actions/checkout@v4
      - name: Deploy Worker
        uses: cloudflare/wrangler-action@v3
        with:
          apiToken: ${{ secrets.CLOUDFLARE_API_TOKEN }}
          accountId: ${{ secrets.CLOUDFLARE_ACCOUNT_ID }}
YML

echo "✅ ဖိုင်များအားလုံး ဖန်တီးပြီးပါပြီ!"
