import http from "node:http";
import { fileURLToPath } from "node:url";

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

export function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

export function renderAbsencesHtml(absences, login) {
  const items = absences
    .map((r) => `<li>${escapeHtml(r.code_module || "")} — ${escapeHtml(r.schedule || "")}</li>`)
    .join("");
  const body = items ? `<ul>${items}</ul>` : "<p>Aucune absence enregistrée.</p>";
  return `<!doctype html><html lang='fr'><body><h1>Mes absences (${escapeHtml(login)})</h1>${body}</body></html>`;
}

export async function fetchStudentAbsences(studentId, token, apiUrl, projectName) {
  const url = `${apiUrl.replace(/\/$/, "")}/etudiants/${studentId}/absences`;
  try {
    const resp = await fetch(url, {
      headers: { Authorization: `Bearer ${token}`, "X-Project-Name": projectName },
    });
    if (!resp.ok) return [];
    const data = await resp.json();
    return Array.isArray(data) ? data : [];
  } catch {
    return [];
  }
}

export function createServer() {
  return http.createServer(async (req, res) => {
    const token = String(req.headers["x-project-token"] || "");
    const payload = token ? decodeProjectTokenPayload(token) : null;
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    if (!payload || !payload.id) {
      res.end(renderAbsencesHtml([], "invité"));
      return;
    }
    const apiUrl = process.env.LEARNAGEMENT_API_URL || "http://localhost:4000";
    const projectName = process.env.LEARNAGEMENT_PROJECT_NAME || "mes-absences";
    const absences = await fetchStudentAbsences(Number(payload.id), token, apiUrl, projectName);
    res.end(renderAbsencesHtml(absences, String(payload.login || "étudiant")));
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  createServer().listen(3000, "0.0.0.0");
}
