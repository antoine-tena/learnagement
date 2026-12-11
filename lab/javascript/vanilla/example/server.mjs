// Exemple complet : serveur Node vanilla branché sur l'API Learnagement.
import http from "node:http";

/** Décode la charge utile du jeton `X-Project-Token`. */
export function decodeProjectTokenPayload(token) {
  const parts = String(token || "").split(".");
  if (parts.length !== 3) return null;
  try {
    const json = Buffer.from(parts[1], "base64url").toString("utf8");
    const data = JSON.parse(json);
    return data && typeof data === "object" ? data : null;
  } catch {
    return null;
  }
}

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

const server = http.createServer(async (req, res) => {
  const token = String(req.headers["x-project-token"] || "");
  const payload = token ? decodeProjectTokenPayload(token) : null;
  if (!payload || !payload.id) {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end("<!doctype html><html lang='fr'><body><h1>Mes absences</h1><p>Session invité.</p></body></html>");
    return;
  }
  const apiUrl = (process.env.LEARNAGEMENT_API_URL || "http://localhost:4000").replace(/\/$/, "");
  const projectName = process.env.LEARNAGEMENT_PROJECT_NAME || "exemple-js";
  let absences = [];
  try {
    const resp = await fetch(`${apiUrl}/etudiants/${Number(payload.id)}/absences`, {
      headers: { Authorization: `Bearer ${token}`, "X-Project-Name": projectName },
    });
    if (resp.ok) {
      const data = await resp.json();
      if (Array.isArray(data)) absences = data;
    }
  } catch {
    absences = [];
  }
  const items = absences
    .map((r) => `<li>${escapeHtml(r.code_module || "")} — ${escapeHtml(r.schedule || "")}</li>`)
    .join("");
  const body = items ? `<ul>${items}</ul>` : "<p>Aucune absence enregistrée.</p>";
  res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
  res.end(`<!doctype html><html lang='fr'><body><h1>Mes absences (${escapeHtml(payload.login || "étudiant")})</h1>${body}</body></html>`);
});

server.listen(3000, "0.0.0.0");
