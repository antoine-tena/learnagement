import { useEffect, useState } from "react";

export interface Absence {
  code_module: string;
  schedule: string;
}

interface AbsencesPageProps {
  studentId: number;
  apiUrl: string;
}

/**
 * Exemple complet de composant React branché sur `GET /etudiants/{id}/absences`.
 */
export function AbsencesPage({ studentId, apiUrl }: AbsencesPageProps) {
  const [absences, setAbsences] = useState<Absence[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    fetch(`${apiUrl.replace(/\/$/, "")}/etudiants/${studentId}/absences`, {
      credentials: "include",
    })
      .then((res) => (res.ok ? res.json() : []))
      .then((data: unknown) => {
        if (active && Array.isArray(data)) {
          setAbsences(data as Absence[]);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [studentId, apiUrl]);

  if (loading) return <p>Chargement des absences…</p>;
  return (
    <main>
      <h1>Mes absences</h1>
      {absences.length === 0 ? (
        <p>Aucune absence enregistrée.</p>
      ) : (
        <ul>
          {absences.map((item, idx) => (
            <li key={`${item.code_module}-${idx}`}>
              {item.code_module} — {item.schedule}
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
