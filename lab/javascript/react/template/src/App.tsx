import { useEffect, useState } from "react";

export interface Absence {
  code_module: string;
  schedule: string;
}

export function formatAbsenceLabel(item: Absence): string {
  return `${item.code_module} — ${item.schedule}`;
}

export function App() {
  const [absences, setAbsences] = useState<Absence[]>([]);

  useEffect(() => {
    const apiUrl = import.meta.env.VITE_API_URL || "http://localhost:4000";
    fetch(`${apiUrl}/etudiants/1/absences`, { credentials: "include" })
      .then((res) => (res.ok ? res.json() : []))
      .then((data: unknown) => {
        if (Array.isArray(data)) setAbsences(data as Absence[]);
      })
      .catch(() => setAbsences([]));
  }, []);

  return (
    <main>
      <h1>Mes absences</h1>
      {absences.length === 0 ? (
        <p>Aucune absence enregistrée.</p>
      ) : (
        <ul>
          {absences.map((item, idx) => (
            <li key={`${item.code_module}-${idx}`}>{formatAbsenceLabel(item)}</li>
          ))}
        </ul>
      )}
    </main>
  );
}
