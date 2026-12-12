

# Couleurs pour les messages (non directement nécessaires dans Python mais émulation via ANSI codes)
# Blue='\033[0;34m'
# Purple='\033[0;35m'
# Cyan='\033[0;36m'
# White='\033[0;37m'
RED = "\033[0;31m"
GREEN = "\033[0;32m"
YELLOW='\033[0;33m'
NC = "\033[0m"  # No color
#containers_system = ["docker", "backend_python", ] # system docker
#containers_prod = ["front_PHP", "front_DashPlotly", ] # available in prod and dev
#containers_dev = ["front_NextJS", ] # available only in dev
"""
" WARNING
" ia container is not implemented yet
"""
containers = {
    "dev":[ "data_mysql",
            "phpmyadmin",
            "backend_python",
            "front_php",
            "front_dashplotly",
            "front_nextjs", # Only in dev
           ],
    "prod":["socket_proxy_tecnativa",
            "reverse_proxy_traefik",
            "data_mysql",
            "phpmyadmin",
            "backend_python",
            "front_php",
            "front_dashplotly",
            ],
    "ia":[ "data_mysql",
            "phpmyadmin",
            "backend_python",
            "front_php",
            "front_dashplotly",
           ],
}
container_app_dirs = {
        "socket_proxy_tecnativa": None,
        "reverse_proxy_traefik": None,
        "data_mysql": "database",
        "phpmyadmin": None,
        "backend_python": "app/api",
        "front_php": "app/web",
        "front_dashplotly": "app/dashboards",
        "front_nextjs": "lab/javascript/nextjs",
}

envs = {"dev", "prod", "ia"} # Lower case
prod_envs = {"prod"}
dev_envs = {"dev", "ia"}