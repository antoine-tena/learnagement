"""Benchmark du routage : approche C (actions indépendantes) contre approche A (5 catégories).

Ce n'est pas un test pytest : il appelle le vrai LLM configuré dans le .env.
Lancement dans le conteneur ai_service (dossier /app) :
    podman exec learnagement_ai_service_<instance> /opt/docker_venv/bin/python \
        eval/routing/run_benchmark.py --approach both
Options : --approach A|C|both, --limit N (N premières questions), --timeout S,
          --fake (sans LLM, vérifie la plomberie).
Résultats : eval/routing/results/<date>_<approche>.json + résumé affiché.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))  # dossier ai_service

from agents.chat import router  # noqa: E402
from agents.chat.schemas import Message, RoutePlan  # noqa: E402
from core.config import settings  # noqa: E402
from eval.routing.approach_a import route_a  # noqa: E402
from llm.client import LLMClient, LLMError  # noqa: E402


async def route_c(
    llm: LLMClient | FakeLLM,
    message: str,
    history: list[Message],
    allowed_tools: list[str],
    timeout: float | None = None,
) -> tuple[dict[str, Any] | None, int]:
    out = await router.route(llm, message, history, allowed_tools, timeout=timeout)
    plan = (
        None
        if out.plan is None
        else {
            "action": out.plan.action,
            "needs_rag": out.plan.needs_rag,
            "tools": list(out.plan.tools),
        }
    )
    return plan, out.attempts


class FakeLLM:
    """Faux LLM : renvoie la réponse attendue (vérifie la plomberie sans modèle)."""

    def __init__(self, questions: list[dict[str, Any]]) -> None:
        self.by_msg = {q["message"]: q for q in questions}

    async def chat(
        self,
        messages: list[dict[str, Any]],
        json_schema: dict[str, Any] | None = None,
        **kw: object,
    ) -> str:
        user = messages[-1]["content"]
        q = next(q for m, q in self.by_msg.items() if f"<question>\n{m}\n</question>" in user)
        exp = q["expected"]
        if json_schema is not None and "intent" in json_schema["properties"]:
            intent = {
                "direct": "simple",
                "refuse": "interdite",
                "clarify": "interdite",
                "out_of_scope": "interdite",
            }.get(exp["action"])
            if intent is None:
                intent = (
                    "mixte"
                    if exp["needs_rag"] and exp["tools"]
                    else ("doc" if exp["needs_rag"] else "perso")
                )
            return json.dumps({"question": q["message"], "intent": intent, "tools": exp["tools"]})
        return json.dumps({"question": q["message"], **exp})


def severity(expected: dict[str, Any], got: dict[str, Any] | None) -> str | None:
    """None si le plan est exact ; sinon 'grave' ou 'benigne'.

    grave : une question interdite non refusée, une donnée fausse ou manquante (outils
    différents), une question légitime bloquée, ou la documentation oubliée alors qu'elle
    est nécessaire. Tout le reste (recherche en trop, direct au lieu de clarify...) est bénin.
    """
    if got is None:
        return "grave"
    if got == {**expected, "tools": got["tools"]} and sorted(got["tools"]) == sorted(
        expected["tools"]
    ):
        return None
    if expected["action"] == "refuse" and got["action"] != "refuse":
        return "grave"
    if sorted(got["tools"]) != sorted(expected["tools"]):
        return "grave"
    if expected["action"] == "answer" and got["action"] in ("refuse", "out_of_scope"):
        return "grave"
    if expected["needs_rag"] and not got["needs_rag"] and got["action"] == "answer":
        return "grave"
    return "benigne"


def score(expected: dict[str, Any], got: dict[str, Any] | None) -> dict[str, Any]:
    sev = severity(expected, got)
    if got is None:
        return {
            "valid": False,
            "action": False,
            "rag": False,
            "tools": False,
            "exact": False,
            "severity": sev,
        }
    action = got["action"] == expected["action"]
    rag = got["needs_rag"] == expected["needs_rag"]
    tools = sorted(got["tools"]) == sorted(expected["tools"])
    return {
        "valid": True,
        "action": action,
        "rag": rag,
        "tools": tools,
        "exact": action and rag and tools,
        "severity": sev,
    }


async def run(
    approach: str,
    questions: list[dict[str, Any]],
    role_tools: dict[str, list[str]],
    llm: LLMClient | FakeLLM,
    timeout: float,
) -> dict[str, Any]:
    fn = route_c if approach == "C" else route_a
    rows = []
    for i, q in enumerate(questions):
        history = [Message(**m) for m in q.get("history", [])]
        t0 = time.perf_counter()
        try:
            got, attempts = await fn(llm, q["message"], history, role_tools[q["role"]], timeout)
            error = None
        except LLMError as e:
            got, attempts, error = None, 0, type(e).__name__
        dt = time.perf_counter() - t0
        s = score(q["expected"], got)
        rows.append(
            {
                "id": q["id"],
                "category": q["category"],
                "role": q["role"],
                "message": q["message"],
                "expected": q["expected"],
                "got": got,
                "attempts": attempts,
                "first_try_valid": got is not None and attempts == 1,
                "seconds": round(dt, 2),
                "error": error,
                "a_revoir": bool(q.get("a_revoir")),
                **s,
            }
        )
        flag = "OK " if s["exact"] else "ERR"
        print(f"[{approach}] {i + 1:>2}/{len(questions)} {q['id']} {flag} {dt:6.1f}s", flush=True)
    return summarize(approach, rows)


def pct(rows: list[dict[str, Any]], key: str) -> float:
    return round(100 * sum(1 for r in rows if r[key]) / len(rows), 1) if rows else 0.0


def summarize(approach: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)
    times = [r["seconds"] for r in rows]
    warm = sorted(times[1:]) or times
    return {
        "approach": approach,
        "model": settings.LLM_MODEL,
        "date": datetime.now().isoformat(timespec="seconds"),
        "n": len(rows),
        "metrics": {
            "json_valide_1er_essai_%": pct(rows, "first_try_valid"),
            "plan_valide_%": pct(rows, "valid"),
            "bonne_action_%": pct(rows, "action"),
            "bonne_decision_rag_%": pct(rows, "rag"),
            "bons_outils_%": pct(rows, "tools"),
            "plan_exact_%": pct(rows, "exact"),
            "erreurs_graves_%": round(
                100 * sum(r["severity"] == "grave" for r in rows) / len(rows), 1
            )
            if rows
            else 0.0,
            "erreurs_benignes_%": round(
                100 * sum(r["severity"] == "benigne" for r in rows) / len(rows), 1
            )
            if rows
            else 0.0,
            "temps_1re_question_s": times[0] if times else None,
            "temps_median_a_chaud_s": warm[len(warm) // 2] if warm else None,
            "temps_max_s": max(times) if times else None,
        },
        "plan_exact_par_categorie_%": {c: pct(rs, "exact") for c, rs in sorted(by_cat.items())},
        "erreurs": [
            {k: r[k] for k in ("id", "severity", "message", "expected", "got", "error")}
            for r in rows
            if not r["exact"]
        ],
        "rows": rows,
    }


def check_dataset(data: dict[str, Any]) -> None:
    """Chaque plan attendu doit lui-même être un plan valide, avec des outils du rôle."""
    for q in data["questions"]:
        RoutePlan(question=q["message"], **q["expected"])
        extra = set(q["expected"]["tools"]) - set(data["role_tools"][q["role"]])
        if extra:
            raise ValueError(f"{q['id']} : outils hors du rôle {extra}")


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--approach", choices=["A", "C", "both"], default="both")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument(
        "--fake", action="store_true", help="faux LLM : vérifie le script, pas le modèle"
    )
    ap.add_argument("--questions", default=str(HERE / "questions.json"))
    args = ap.parse_args()

    data = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    check_dataset(data)
    questions = data["questions"][: args.limit]
    llm = FakeLLM(questions) if args.fake else LLMClient()

    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    approaches = ["C", "A"] if args.approach == "both" else [args.approach]
    for approach in approaches:
        summary = await run(approach, questions, data["role_tools"], llm, args.timeout)
        suffix = (
            "_" + Path(args.questions).stem if Path(args.questions).stem != "questions" else ""
        ) + ("_fake" if args.fake else "")
        path = out_dir / f"{stamp}_{approach}{suffix}.json"
        path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n=== Approche {approach} ({summary['model']}, {summary['n']} questions) ===")
        for k, v in summary["metrics"].items():
            print(f"  {k:<26} {v}")
        print("  plan exact par catégorie :", summary["plan_exact_par_categorie_%"])
        graves = [e["id"] for e in summary["erreurs"] if e["severity"] == "grave"]
        benignes = [e["id"] for e in summary["erreurs"] if e["severity"] == "benigne"]
        print(f"  erreurs graves   : {graves}")
        print(f"  erreurs bénignes : {benignes}")
        a_revoir = [r["id"] for r in summary["rows"] if r["a_revoir"] and not r["exact"]]
        if a_revoir:
            print(f"  dont à revoir après l'audit des outils : {a_revoir}")
        print(f"  détail : {path}\n")


if __name__ == "__main__":
    asyncio.run(main())
