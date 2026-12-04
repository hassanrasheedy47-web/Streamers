// Vercel serverless function: /api/ai
// Keep GEMINI_API_KEY in Vercel Project Settings > Environment Variables.
module.exports = async function handler(req, res) {
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    return res.status(405).json({ error: "Method not allowed. Use POST." });
  }

  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) {
    return res.status(500).json({ error: "GEMINI_API_KEY is missing from Vercel Environment Variables." });
  }

  try {
    const { systemInstruction, contents, generationConfig } = req.body || {};
    if (!Array.isArray(contents) || contents.length === 0) {
      return res.status(400).json({ error: "Message contents are missing." });
    }

    const model = process.env.GEMINI_MODEL || "gemini-3.5-flash-lite";
    const upstream = await fetch(
      `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(apiKey)}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ systemInstruction, contents, generationConfig })
      }
    );

    const result = await upstream.json().catch(() => ({}));
    if (!upstream.ok) {
      const message = result?.error?.message || `Gemini returned HTTP ${upstream.status}.`;
      return res.status(upstream.status).json({ error: message });
    }

    return res.status(200).json(result);
  } catch (error) {
    console.error("BADBOY AI API error:", error);
    return res.status(500).json({ error: "The AI server encountered an unexpected error." });
  }
}
