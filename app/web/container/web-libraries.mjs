// Copie des paquets installés par pnpm les seuls fichiers que les pages chargent (la liste :
// web-libraries.json), dans <sortie>/<paquet>@<version>/. La version dans le chemin autorise un
// cache sans expiration : une montée de version change l'adresse.
//   node web-libraries.mjs <dossier de package.json> <sortie>
import { cpSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const MANIFEST_PATH = fileURLToPath(new URL('web-libraries.json', import.meta.url));
// La feuille du Gantt demande la police Inter à Google : theme/inter.css la remplace.
const REMOTE_FONT_FACE_PATTERN = /@font-face\s*\{[^}]*fonts\.gstatic\.com[^}]*\}/g;
const REMOTE_FONT_SHEET_PATH = 'codebase/dhtmlxgantt.css';

const readJson = (path) => JSON.parse(readFileSync(path, 'utf8'));

function installedPackage(packageDir, name, pinnedVersion) {
    const sourceDir = realpathSync(join(packageDir, 'node_modules', name));
    const { version } = readJson(join(sourceDir, 'package.json'));
    if (version !== pinnedVersion) {
        throw new Error(`${name} : ${version} installé, ${pinnedVersion} dans package.json`);
    }
    return { sourceDir, directory: `${name}@${version}` };
}

function removeRemoteFonts(sheetPath) {
    const sheet = readFileSync(sheetPath, 'utf8').replace(REMOTE_FONT_FACE_PATTERN, '');
    if (sheet.includes('fonts.gstatic.com')) {
        throw new Error(`${sheetPath} : une police distante reste`);
    }
    writeFileSync(sheetPath, sheet);
}

export function collectLibraries(packageDir, outputDir) {
    const { dependencies } = readJson(join(packageDir, 'package.json'));
    for (const [name, files] of Object.entries(readJson(MANIFEST_PATH))) {
        const { sourceDir, directory } = installedPackage(packageDir, name, dependencies[name]);
        for (const file of files) {
            const target = join(outputDir, directory, file);
            mkdirSync(dirname(target), { recursive: true });
            cpSync(join(sourceDir, file), target, { recursive: true });
            if (file === REMOTE_FONT_SHEET_PATH) removeRemoteFonts(target);
        }
    }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
    const [packageDir, outputDir] = process.argv.slice(2);
    collectLibraries(packageDir, outputDir);
}
