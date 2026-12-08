<?php
/**
 * Générateur de hash bcrypt compatible avec le backend Learnagement
 * (pwdlib + BcryptHasher : coût 12, préfixe $2b$).
 *
 * Outil d'administration : ne pas exposer publiquement.
 */

header('Cache-Control: no-store, no-cache, must-revalidate');
header('X-Content-Type-Options: nosniff');

const BCRYPT_COST = 12;      // valeur par défaut de pwdlib BcryptHasher
const BCRYPT_MAX_BYTES = 72; // bcrypt ignore au-delà ; le module Python bcrypt refuse

$hash = null;
$error = null;

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $password = $_POST['password'] ?? '';

    if ($password === '') {
        $error = 'Le mot de passe est vide.';
    } elseif (strlen($password) > BCRYPT_MAX_BYTES) {
        $error = 'Le mot de passe dépasse 72 octets (limite de bcrypt).';
    } elseif (str_contains($password, "\0")) {
        $error = 'Le mot de passe contient un caractère nul.';
    } else {
        $hash = password_hash($password, PASSWORD_BCRYPT, ['cost' => BCRYPT_COST]);
        // PHP produit $2y$, pwdlib produit $2b$ : même algorithme, on aligne le préfixe
        $hash = '$2b$' . substr($hash, 4);
    }
    unset($password);
}

function e(string $s): string
{
    return htmlspecialchars($s, ENT_QUOTES, 'UTF-8');
}
?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="robots" content="noindex, nofollow">
    <title>Générateur de hash – Learnagement</title>
    <style>
        body { font-family: system-ui, sans-serif; max-width: 640px; margin: 3rem auto; padding: 0 1rem; color: #222; }
        h1 { font-size: 1.4rem; }
        label { display: block; margin-bottom: .4rem; font-weight: 600; }
        input[type=password] { width: 100%; padding: .6rem; font-size: 1rem; box-sizing: border-box; }
        button { margin-top: .8rem; padding: .6rem 1.2rem; font-size: 1rem; cursor: pointer; }
        .result { margin-top: 1.5rem; }
        code { display: block; padding: .8rem; background: #f3f3f3; border-radius: 4px; word-break: break-all; font-size: .95rem; }
        .error { color: #b00020; margin-top: 1rem; }
        small { color: #666; }
    </style>
</head>
<body>
<h1>Générateur de hash bcrypt</h1>
<p><small>Compatible avec <code style="display:inline;padding:0">pwdlib</code> (BcryptHasher, coût <?= BCRYPT_COST ?>).</small></p>

<form method="post" autocomplete="off">
    <label for="password">Mot de passe</label>
    <input type="password" id="password" name="password" required autofocus>
    <button type="submit">Générer le hash</button>
</form>

<?php if ($error !== null): ?>
    <p class="error"><?= e($error) ?></p>
<?php endif; ?>

<?php if ($hash !== null): ?>
    <div class="result">
        <label>Hash</label>
        <code id="hash"><?= e($hash) ?></code>
        <button type="button" onclick="navigator.clipboard.writeText(document.getElementById('hash').textContent)">Copier</button>
    </div>
<?php endif; ?>
</body>
</html>
