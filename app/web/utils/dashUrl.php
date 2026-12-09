<?php
    // L'adresse des tableaux de bord d'un rôle. Servis sous un chemin du web (Traefik en mode
    // domain), elle reste sur le même hôte ; sinon c'est leur port, au nom que le navigateur a
    // utilisé. Dans les deux cas le cookie du jeton les suit.
    function dashUrl(array $env, string $serverName, string $role): string {
        $path = rtrim((string) parse_url($env['FRONT_DASH_URL'] ?? '', PHP_URL_PATH), '/');
        if ($path !== '') {
            return "$path/$role/";
        }
        $protocol = ($env['ENV'] ?? '') === 'prod' ? 'https' : 'http';
        return "$protocol://$serverName:{$env['FRONT_DASH_PORT']}/$role/";
    }
