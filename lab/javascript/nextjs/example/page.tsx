import { headers } from "next/headers";

interface Absence {
  code_module: string;
  schedule: string;
}

interface TokenPayload {
  id?: number;
  login?: string;
}

function decodeProjectTokenPayload(token: string): TokenPayload | null {
  const parts = token.split(".");
  if (parts.length !== 3) return null;
  try {
    const json = Buffer.from(parts[1], "base64url").toString("utf8");
    const parsed: unknown = JSON.parse(json);
    return parsed && typeof parsed === "object" ? (parsed as TokenPayload) : null;
  } catch {
    return null;
  }
}

export default async function ExampleAbsencesPage() {
  const reqHeaders = await headers();
  const token = reqHeaders.get("x-project-token") ?? "";
  const payload = token ? decodeProjectTokenPayload(token) : null;
  if (!payload?.id) {
    return (
      <main>
        <h1>Mes absences</h1>
        <p>Session invité.</p>
      </main>
    );
  }

  const apiUrl = (process.env.LEARNAGEMENT_API_URL ?? "http://localhost:4000").replace(/\/$/, "");
  const projectName = process.env.LEARNAGEMENT_PROJECT_NAME ?? "exemple-nextjs";
  let absences: Absence[] = [];
  try {
    const resp = await fetch(`${apiUrl}/etudiants/${payload.id}/absences`, {
      headers: { Authorization: `Bearer ${token}`, "X-Project-Name": projectName },
      cache: "no-store",
    });
    if (resp.ok) {
      const data: unknown = await resp.json();
      if (Array.isArray(data)) absences = data as Absence[];
    }
  } catch {
    absences = [];
  }

  return (
    <main>
      <h1>Mes absences ({payload.login ?? "étudiant"})</h1>
      {absences.length === 0 ? (
        <p>Aucune absence enregistrée.</p>
      ) : (
        <ul>
          {absences.map((row, idx) => (
            <li key={`${row.code_module}-${idx}`}>
              {row.code_module} — {row.schedule}
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
