<?php
// Fausse API en panne pour `php -S`.
http_response_code(500);
header('Content-Type: application/json');
echo '{"detail": "Server error"}';
