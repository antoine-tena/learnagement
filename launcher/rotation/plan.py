"""Ce que la commande annonce avant de demander, et ce qu'il reste à faire après."""

from launcher.rotation.catalog import (
    ADMINISTRATOR_KEY,
    BACKUP_KEY,
    JWT_KEY,
    READONLY_TOKEN_KEY,
    ROTATED_EFFECTS,
    THIRD_PARTY_INSTRUCTIONS,
    third_party_names,
)
from launcher.rotation.context import RotationContext


def _third_party_lines(context: RotationContext) -> list[str]:
    names = third_party_names(context.old)
    lines = [f"  {name} : {THIRD_PARTY_INSTRUCTIONS[name]}" for name in names]
    certificates = "  deploy/certs/ (clés TLS) : supprimer le dossier, le lanceur les refait"
    return [*lines, certificates]


def plan_text(context: RotationContext) -> str:
    """La liste des secrets (leurs noms, jamais leurs valeurs) et ce que le changement coûte."""
    lines = [f"Instance « {context.instance} » ({context.env_name}). Secrets changés ici :"]
    lines += [f"  {name} : {ROTATED_EFFECTS[name]}" for name in context.new]
    lines.append("À changer à la main (donnés par un tiers) :")
    lines += _third_party_lines(context)
    if JWT_KEY in context.new:
        lines.append("Toutes les personnes connectées devront se reconnecter.")
    lines.append(
        "L'instance doit être arrêtée. L'ancien .env est gardé à côté (droits 600, ignoré par git)."
    )
    return "\n".join(lines)


def done_text(context: RotationContext, backup_name: str) -> str:
    lines = [f"Secrets changés. L'ancien .env est dans {backup_name} : à garder à l'abri."]
    lines.append("Redémarrer : uv run python Learnagement.py start")
    if ADMINISTRATOR_KEY in context.new:
        lines.append(f"Nouveau mot de passe administrateur : {ADMINISTRATOR_KEY} dans .env")
    if READONLY_TOKEN_KEY in context.new:
        lines.append(f"Transmettre le nouveau {READONLY_TOKEN_KEY} aux projets qui l'utilisent.")
    if BACKUP_KEY in context.new:
        lines.append(
            "L'ancienne clé des sauvegardes ouvre toujours le dépôt ; pour la retirer : "
            "docs/prod.md, « Changer tous les secrets »."
        )
    lines.append("Reste à la main :")
    return "\n".join([*lines, *_third_party_lines(context)])
