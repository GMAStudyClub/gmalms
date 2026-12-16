#!/data/data/com.termux/files/usr/bin/bash
pkill -f "app.py" 2>/dev/null || true
pkill -f "cloudflared" 2>/dev/null || true

python3 app.py > flask.log 2>&1 &
sleep 2

cloudflared tunnel --url http://127.0.0.1:5000 > cf.log 2>&1 &

echo "⏳ Cloudflare Tunnel ချိတ်နေပါသည်..."
for i in $(seq 1 30); do
  URL=$(grep -oE 'https://[a-zA-Z0-9-]+\.trycloudflare\.com' cf.log | head -n 1)
  if [ -n "$URL" ]; then
    break
  fi
  sleep 1
done

if [ -z "$URL" ]; then
  echo "❌ Tunnel URL မရပါ:"
  cat cf.log
  exit 1
fi

echo "✅ Tunnel URL: $URL"
curl -s -X POST "https://api.telegram.org/bot8967467166:AAEkHGNqttvfaiVhthfPL78b97pUoy157i8/setChatMenuButton" \
  -H "Content-Type: application/json" \
  -d "{\"menu_button\":{\"type\":\"web_app\",\"text\":\"📚 G12 LMS\",\"web_app\":{\"url\":\"$URL\"}}}"
echo ""
echo "🎉 Telegram Bot မှာ 📚 G12 LMS ခလုတ် ချိတ်ပြီးပါပြီ! (သုံးနေတုန်း ဒီ Termux ကို မပိတ်ပါနဲ့)"
wait
