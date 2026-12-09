export async function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
    },
  });
}

export async function onRequestPost(context) {
  const { request, env } = context;
  const headers = {
    "Access-Control-Allow-Origin": "*",
    "Content-Type": "application/json",
  };

  try {
    if (!env.TG_BOT_TOKEN || !env.TG_ADMIN_CHAT_ID) {
      return new Response(
        JSON.stringify({ ok: false, error: "Missing TG_BOT_TOKEN or TG_ADMIN_CHAT_ID" }),
        { status: 500, headers }
      );
    }

    const body = await request.json();
    const eventType = (body.event || "LMS Update").toString().trim();
    const studentId = (body.studentId || "-").toString().trim();
    const studentName = (body.studentName || "-").toString().trim();
    const detail = (body.detail || "").toString().trim();

    if (!detail) {
      return new Response(
        JSON.stringify({ ok: false, error: "Detail is required" }),
        { status: 400, headers }
      );
    }

    const text = [
      "🎓 *Grade 12 LMS (gmalms) Alert*",
      `• *Event:* ${escapeMd(eventType)}`,
      `• *Student ID:* ${escapeMd(studentId)}`,
      `• *Name:* ${escapeMd(studentName)}`,
      `• *Detail:* ${escapeMd(detail)}`,
    ].join("\n");

    const tgRes = await fetch(
      `https://api.telegram.org/bot${env.TG_BOT_TOKEN}/sendMessage`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          chat_id: env.TG_ADMIN_CHAT_ID,
          text,
          parse_mode: "MarkdownV2",
        }),
      }
    );

    const tgJson = await tgRes.json();
    if (!tgRes.ok || !tgJson.ok) {
      return new Response(
        JSON.stringify({ ok: false, error: "Telegram send failed", detail: tgJson }),
        { status: 502, headers }
      );
    }

    return new Response(JSON.stringify({ ok: true }), { status: 200, headers });
  } catch (err) {
    return new Response(
      JSON.stringify({ ok: false, error: "Invalid JSON or server error" }),
      { status: 400, headers }
    );
  }
}

function escapeMd(value) {
  return String(value).replace(/([_*\[\]()~`>#+\-=|{}.!\\])/g, "\\$1");
}
