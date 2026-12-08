<?php



// Le conteneur reçoit ses variables par compose (env_file) ; un .env n'est lu que s'il existe,
// hors conteneur.
function loadEnv($path): void
   {
       if (!is_file($path . '/.env')) {
           foreach (getenv() as $key => $value) {
               $_ENV[$key] = $value;
               $_SERVER[$key] = $value;
           }
           return;
       }
       $lines = file($path . '/.env');
       foreach ($lines as $line) {
           if(substr(trim($line),0,1) != '#' && trim($line) != '') {
               [$key, $value] = explode('=', $line, 2);
               $key = trim($key);
               $value = trim($value);

               putenv(sprintf('%s=%s', $key, $value));
               $_ENV[$key] = $value;
               $_SERVER[$key] = $value;
           }
       }
   }

use Monolog\Logger;
use Monolog\Level;
use Monolog\Handler\StreamHandler;

// create a log channel
function getLogger(): \Monolog\Logger {
    static $log = null;
    if ($log === null) {
        $log = new \Monolog\Logger('name');

        $path = parse_url($_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH);
        $level = ($path === '/health') ? Level::Warning : Level::Info;

        $log->pushHandler(new \Monolog\Handler\StreamHandler('php://stdout', $level));
    }
    return $log;
}

//$log = new Logger('name');
//$log->pushHandler(new StreamHandler('php://stdout', Level::Info));

// predefined variable
$sessionId = "None";
$vue_name = "None";
$table_name = "None";
$fields = "None";
$reference_table_name="";
$primaryk_and_secondaryK="";
$userlogin="";
?>
