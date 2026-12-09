async function sendTelegramNotification({ event, studentId, studentName, detail }) {
  try {
    const res = await fetch("/api/notify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ event, studentId, studentName, detail }),
    });
    if (!res.ok) return false;
    const data = await res.json();
    return Boolean(data.ok);
  } catch (_) {
    return false;
  }
}
