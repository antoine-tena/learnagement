"""Génération des fragments Compose pour les projets du lab et de `app/projects/`."""

import json
import re

from launcher import traefik
from launcher.config import PROD_ENV
from launcher.projects import ProjectManifest


def _project_network_name(project_name: str, instance_name: str) -> str:
    return f"learnagement_project_{project_name}_{instance_name}"


def _project_container_name(project_name: str, instance_name: str) -> str:
    return f"learnagement_project_{project_name.replace('-', '_')}_{instance_name}"


def _certificate_lines(values: dict[str, str]) -> list[str]:
    """Le seul certificat public de l'API, jamais sa clé, quand elle répond en https."""
    if values["INSTANCE_PROTOCOL"] != "https":
        return []
    source = f"../{values['SSL_INTERNAL_DIR'].rstrip('/')}/cert.pem"
    target = f"{values['DOCKER_SSL_INTERNAL_DIR'].rstrip('/')}/cert.pem"
    return [
        f"            - SSL_CERT_FILE={target}",
        "        volumes:",
        f"            - {source}:{target}:ro",
    ]


def _render_project_service(
    project: ProjectManifest,
    values: dict[str, str],
    mode: str,
) -> str:
    inst = values["INSTANCE_NAME"]
    net = _project_network_name(project.name, inst)
    safe_name = project.name.replace("-", "_")
    restart = "unless-stopped" if values["ENV"] == PROD_ENV else '"no"'
    api_url = (
        f"{values['INSTANCE_PROTOCOL']}://backend_python_{inst}"
        f":{values['BACKEND_PYTHON_DOCKER_PORT']}"
    )
    rel_dir = project.directory.as_posix()

    lines = [
        f"    project_{safe_name}_{inst}:",
        f"        container_name: {_project_container_name(project.name, inst)}",
        "        build:",
        f"            context: ../{rel_dir}",
        "            dockerfile: Containerfile",
        f"        restart: {restart}",
        "        networks:",
        f"            - {net}",
        "        environment:",
        f"            - LEARNAGEMENT_PROJECT_NAME={project.name}",
        f"            - LEARNAGEMENT_API_URL={api_url}",
        *_certificate_lines(values),
        "        depends_on:",
        f"            backend_python_{inst}:",
        "                condition: service_healthy",
    ]

    if mode != traefik.MODE_NONE:
        domain = values["DOMAIN"]
        host = values["INSTANCE_HOST"]
        router = f"project_{safe_name}_{inst}"
        mw = f"project_auth_{inst}"
        lines.extend(
            [
                "        labels:",
                "            - traefik.enable=true",
                f"            - traefik.http.routers.{router}.rule="
                f"Host(`{project.name}.{domain}`) || Host(`{project.name}.{host}`)",
                f"            - traefik.http.routers.{router}.entrypoints=websecure",
                f"            - traefik.http.routers.{router}.tls=true",
            ]
        )
        if mode == traefik.MODE_DOMAIN:
            lines.append(f"            - traefik.http.routers.{router}.tls.certresolver=myresolver")
        lines.extend(
            [
                f"            - traefik.http.routers.{router}.middlewares={mw}",
                f"            - traefik.http.middlewares.{mw}.forwardauth.address="
                f"{api_url}/projects/auth",
                f"            - traefik.http.middlewares.{mw}.forwardauth.trustForwardHeader=true",
                f"            - traefik.http.middlewares.{mw}.forwardauth."
                "authResponseHeaders=X-Project-Token,Cookie",
                f"            - traefik.http.services.{router}."
                f"loadbalancer.server.port={project.port}",
            ]
        )
        if values["INSTANCE_PROTOCOL"] == "https":
            # Comme vers les fronts : le certificat de l'API est auto-signé, sur le réseau interne
            tls = f"traefik.http.middlewares.{mw}.forwardauth.tls"
            lines.append(f"            - {tls}.insecureSkipVerify=true")
    return "\n".join(lines) + "\n"


def _attach_network_to_service(rendered: str, service_prefix: str, network_names: list[str]) -> str:
    pattern = re.compile(
        rf"(^    {re.escape(service_prefix)}_\S+:\n(?:(?!^    \S).*\n)*?        networks:\n)",
        re.MULTILINE,
    )

    def repl(match: re.Match[str]) -> str:
        header = match.group(1)
        # Detect indentation style (either `- net` or `net: {}`)
        after = rendered[match.end() :]
        first_line = after.split("\n", 1)[0]
        if first_line.strip().startswith("- "):
            extra = "".join(f"            - {net}\n" for net in network_names)
        else:
            extra = "".join(f"            {net}: {{}}\n" for net in network_names)
        return header + extra

    return pattern.sub(repl, rendered, count=1)


def _inject_manifest_env(rendered: str, service_prefix: str, manifest_json: str) -> str:
    pattern = re.compile(
        rf"(^    {re.escape(service_prefix)}_\S+:\n(?:(?!^    \S).*\n)*?        environment:\n)",
        re.MULTILINE,
    )
    escaped = manifest_json.replace("'", "''")
    return pattern.sub(rf"\g<1>            - 'PROJECTS_MANIFEST={escaped}'\n", rendered, count=1)


def inject_projects(
    rendered: str,
    projects: list[ProjectManifest],
    values: dict[str, str],
    mode: str,
) -> str:
    """Ajoute les services, réseaux internes isolés et `PROJECTS_MANIFEST` au compose rendu."""
    if not projects:
        return rendered

    inst = values["INSTANCE_NAME"]
    manifest_json = json.dumps(
        [p.to_public_dict() | {"host": _project_container_name(p.name, inst)} for p in projects],
        ensure_ascii=False,
    )
    network_names = [_project_network_name(p.name, inst) for p in projects]

    result = _inject_manifest_env(rendered, "backend_python", manifest_json)
    result = _inject_manifest_env(result, "front_php", manifest_json)
    result = _attach_network_to_service(result, "backend_python", network_names)
    if mode != traefik.MODE_NONE:
        result = _attach_network_to_service(result, "reverse_proxy_traefik", network_names)

    services_block = "".join(_render_project_service(p, values, mode) for p in projects)
    networks_block = "".join(
        f"    {net}:\n        name: {net}\n        driver: bridge\n        internal: true\n"
        for net in network_names
    )

    result = result.replace("\nvolumes:\n", f"\n{services_block}volumes:\n", 1)
    result = result.replace(
        "\n# podman-compose :",
        f"\n{networks_block}# podman-compose :",
        1,
    )
    return result
