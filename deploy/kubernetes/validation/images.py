"""Les images : emplacements, utilisateurs, ports, commandes, et le contexte de construction."""

from validation.constants import (
    APPLICATIONS,
    HEALTH_PATH,
    IMAGE_CONTRACTS,
    IMAGE_PLACEHOLDER_TAG,
    IMAGE_REPOSITORIES,
    IMAGES_DIR,
    NEXTJS_DIR,
    PROBE_NAMES,
    ROOT,
)
from validation.helpers import Resource, pod_containers, require

PHP_EXTENSIONS = ("curl", "dom", "mysqli", "simplexml")


def check_image_placeholders(by_key: dict[tuple[str, str], Resource]) -> None:
    """Les images restent des gabarits explicites, et toutes les sondes HTTP visent /health."""
    for name, repository in IMAGE_REPOSITORIES.items():
        container = pod_containers(by_key[("Deployment", name)])[0]
        require(
            container["image"] == f"{repository}:{IMAGE_PLACEHOLDER_TAG}",
            f"{name}: image must remain an explicit pre-release placeholder",
        )
        for probe_name in PROBE_NAMES:
            probe = container.get(probe_name, {}).get("httpGet")
            if probe is not None:
                require(
                    probe.get("path") == HEALTH_PATH,
                    f"{name} {probe_name}: expected the application /health endpoint",
                )


def _check_containerfile(name: str, container: Resource) -> None:
    folder, port, user_line, command_prefix = IMAGE_CONTRACTS[name]
    containerfile = IMAGES_DIR / folder / "Containerfile"
    require(containerfile.is_file(), f"{name}: Kubernetes Containerfile is missing")
    lines = [line.strip() for line in containerfile.read_text(encoding="utf-8").splitlines()]
    require(f"EXPOSE {port}" in lines, f"{name}: Containerfile EXPOSE does not match the manifest")
    require(user_line in lines, f"{name}: Containerfile runtime user changed")
    require(
        any(line.startswith(command_prefix) for line in lines),
        f"{name}: Containerfile startup command changed",
    )
    if name == "front-php":
        text = "\n".join(lines)
        require(
            "docker-php-ext-install" in text
            and all(extension in text for extension in PHP_EXTENSIONS),
            "front-php: Containerfile must install the Composer/runtime PHP extensions",
        )
    require(
        any(item["containerPort"] == port for item in container.get("ports", [])),
        f"{name}: container port does not match Containerfile EXPOSE",
    )


def check_applications(by_key: dict[tuple[str, str], Resource]) -> None:
    """Chaque application : mise à jour par recréation, Containerfile conforme au manifeste."""
    for name in APPLICATIONS:
        deployment = by_key[("Deployment", name)]
        require(
            deployment["spec"].get("strategy", {}).get("type") == "Recreate",
            f"{name}: rollout strategy changed without an approved availability gate",
        )
        _check_containerfile(name, pod_containers(deployment)[0])
    require(
        by_key[("StatefulSet", "mysql")]["spec"].get("updateStrategy", {}).get("type")
        == "OnDelete",
        "MySQL update strategy must remain explicitly controlled",
    )


def check_nextjs_context() -> None:
    """Le contexte de construction du front Next.js garde la route /health suivie par git."""
    folder = IMAGES_DIR / "front-nextjs"
    ignore_lines = (
        (folder / "Containerfile.containerignore").read_text(encoding="utf-8").splitlines()
    )
    containerfile_lines = (folder / "Containerfile").read_text(encoding="utf-8").splitlines()
    health_route = ROOT / NEXTJS_DIR / "app" / "health" / "route.tsx"
    require(health_route.is_file(), "tracked Next.js /health Route Handler is missing")
    source = health_route.read_text(encoding="utf-8")
    require(
        "export async function GET" in source and 'Response.json({ status: "ok" })' in source,
        "Next.js /health Route Handler must expose the expected GET response",
    )
    require(
        f"COPY {NEXTJS_DIR}/ ./" in containerfile_lines,
        "Next.js Containerfile must copy the application source into the build stage",
    )
    require(
        f"!{NEXTJS_DIR}/**" in ignore_lines
        and f"{NEXTJS_DIR}/app/health/route.tsx" not in ignore_lines,
        "Next.js build context must include the tracked /health route.tsx",
    )
    require(
        f"{NEXTJS_DIR}/app/health/route.ts" in ignore_lines,
        "Next.js build context must exclude the duplicate untracked /health route",
    )
