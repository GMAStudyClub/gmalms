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
