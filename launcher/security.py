import ipaddress
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import dotenv
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

# Apple (iOS/macOS) refuse les certificats serveur de plus de 825 jours
LEAF_DAYS_VALID = 825
CA_DAYS_VALID = 3650
RENEW_BEFORE_DAYS = 30


# ... generate_self_signed_cert, generate_internal_cert, generate_external_cert : inchangés ...


########################################
# Helpers
########################################

def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def _write_key(path: Path, key) -> None:
    path.write_bytes(
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    path.chmod(0o600)


def _load_cert(path: Path) -> x509.Certificate:
    return x509.load_pem_x509_certificate(path.read_bytes())


########################################
# Autorité de certification locale
########################################

def _get_or_create_local_ca(output_dir: Path):
    """
    Retourne (ca_cert, ca_key). La CA est créée une seule fois et réutilisée :
    les postes clients n'ont à installer ca.pem qu'une fois.
    """
    ca_cert_path = output_dir / "ca.pem"
    ca_key_path = output_dir / "ca-key.pem"

    if ca_cert_path.exists() and ca_key_path.exists():
        ca_cert = _load_cert(ca_cert_path)
        ca_key = serialization.load_pem_private_key(ca_key_path.read_bytes(), password=None)
        return ca_cert, ca_key

    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=4096)
    name = x509.Name([
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Learnagement"),
        x509.NameAttribute(NameOID.COMMON_NAME, f"Learnagement Local CA ({os.getenv('INSTANCE_NAME', 'local')})"),
    ])
    now = datetime.now(timezone.utc)
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=CA_DAYS_VALID))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, key_cert_sign=True, crl_sign=True,
                content_commitment=False, key_encipherment=False, data_encipherment=False,
                key_agreement=False, encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    ca_cert_path.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    _write_key(ca_key_path, ca_key)
    print(f"CA locale générée : {ca_cert_path}  (à installer sur les postes clients)")
    return ca_cert, ca_key


########################################
# Certificat Traefik (mode local)
########################################

def _traefik_san_entries() -> tuple[list[str], list[str]]:
    """
    Calcule les SAN attendus : ceux des règles Host() de Traefik
    (sous-domaines de DOMAIN et d'INSTANCE_URL) + l'accès direct par IP/port.
    """
    dns_names: set[str] = {"localhost", "*.localhost"}
    ips: set[str] = {"127.0.0.1"}

    def add_host(host: str | None):
        if not host:
            return
        if _is_ip(host):
            ips.add(host)
        else:
            dns_names.add(host)
            dns_names.add(f"*.{host}")   # couvre www.<host>, dash.<host>, phpmyadmin.<host>

    add_host(os.getenv("DOMAIN"))
    add_host(os.getenv("INSTANCE_HOST"))

    instance_ip = os.getenv("INSTANCE_IP")
    if instance_ip:
        ips.add(instance_ip)

    return sorted(dns_names), sorted(ips)


def _cert_is_up_to_date(cert_path: Path, key_path: Path, dns_names: list[str], ips: list[str]) -> bool:
    if not (cert_path.exists() and key_path.exists()):
        return False
    try:
        cert = _load_cert(cert_path)
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except (ValueError, x509.ExtensionNotFound):
        return False

    current_dns = set(san.get_values_for_type(x509.DNSName))
    current_ips = {str(ip) for ip in san.get_values_for_type(x509.IPAddress)}
    if current_dns != set(dns_names) or current_ips != set(ips):
        return False

    # cryptography >= 42 ; sinon utiliser cert.not_valid_after (naïf, UTC)
    remaining = cert.not_valid_after_utc - datetime.now(timezone.utc)
    return remaining > timedelta(days=RENEW_BEFORE_DAYS)


def generate_traefik_local_cert(output_dir: str = "./certs/traefik", force: bool = False) -> None:
    """
    Certificat servi par Traefik en mode 'local' :
      - accès par sous-domaine  (https://www.<host>)
      - accès direct par IP:port (https://<ip>:<port>)
    Signé par une CA locale persistante.
    Fichiers produits : local.pem, local-key.pem, ca.pem, ca-key.pem
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    cert_path = out / "local.pem"
    key_path = out / "local-key.pem"
    dns_names, ips = _traefik_san_entries()

    if not force and _cert_is_up_to_date(cert_path, key_path, dns_names, ips):
        print(f"Certificat Traefik à jour : {cert_path}")
        return

    ca_cert, ca_key = _get_or_create_local_ca(out)

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, dns_names[0])])
    san = [x509.DNSName(n) for n in dns_names] + [x509.IPAddress(ipaddress.ip_address(ip)) for ip in ips]

    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=LEAF_DAYS_VALID))
        .add_extension(x509.SubjectAlternativeName(san), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, key_encipherment=True,
                content_commitment=False, data_encipherment=False, key_agreement=False,
                key_cert_sign=False, crl_sign=False, encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False
        )
        .sign(ca_key, hashes.SHA256())
    )

    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    _write_key(key_path, key)

    print(f"Certificat Traefik généré : {cert_path}")
    print(f"  DNS : {', '.join(dns_names)}")
    print(f"  IP  : {', '.join(ips)}")


def generate_self_signed_cert(
    common_name: str,
    san_dns_names: list[str],
    san_ip_addresses: list[str],
    output_dir: str,
    days_valid: int = 365,
) -> None:
    """
    Génère une paire cert.pem / key.pem auto-signée avec SAN (DNS + IP).

    :param common_name: CN du certificat (ex: "localhost" ou "learnagement.univ-smb.fr")
    :param san_dns_names: liste de noms DNS à inclure dans le SAN (ex: ["backend_python_cas"])
    :param san_ip_addresses: liste d'IP à inclure dans le SAN (ex: ["127.0.0.1"])
    :param output_dir: dossier de sortie (créé s'il n'existe pas)
    :param days_valid: durée de validité en jours
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # 1. Génération de la clé privée RSA 4096 bits
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=4096,
    )

    # 2. Construction du sujet/émetteur (auto-signé => sujet = émetteur)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
    ])

    # 3. Construction du SAN (Subject Alternative Names)
    import ipaddress
    san_entries = [x509.DNSName(name) for name in san_dns_names]
    san_entries += [x509.IPAddress(ipaddress.ip_address(ip)) for ip in san_ip_addresses]

    # 4. Construction du certificat
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + timedelta(days=days_valid))
        .add_extension(x509.SubjectAlternativeName(san_entries), critical=False)
        .add_extension(
            x509.BasicConstraints(ca=True, path_length=None), critical=True
        )
        .sign(private_key, hashes.SHA256())
    )

    # 5. Écriture de la clé privée (non chiffrée, équivalent -nodes)
    key_path = output_path / "key.pem"
    key_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )

    # 6. Écriture du certificat
    cert_path = output_path / "cert.pem"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))

    print(f"Certificat généré : {cert_path}")
    print(f"Clé privée générée : {key_path}")


def generate_internal_cert(output_dir: str = "./certs/internal") -> None:
    """Certificat interne pour la communication PHP <-> Backend Python (réseau Docker)."""
    instance_name = os.environ["INSTANCE_NAME"]
    generate_self_signed_cert(
        common_name="localhost",
        san_dns_names=[
            "localhost",
            f"backend_python_{instance_name}",
            f"learnagement_backend_python_{instance_name}",
        ],
        san_ip_addresses=["127.0.0.1"],
        output_dir=output_dir,
        days_valid=365,
    )


def generate_external_cert(
    domain: str,
    public_ip: str | None = None,
    output_dir: str = "./certs/external",
) -> None:
    """
    Certificat externe pour l'accès web (fronts). À terme, à remplacer
    par Let's Encrypt / un reverse proxy tiers.

    :param domain: nom de domaine public réel (ex: "learnagement.univ-smb.fr")
    :param public_ip: IP publique du serveur, optionnelle
    """
    san_ips = ["127.0.0.1"]
    if public_ip:
        san_ips.append(public_ip)

    print("Public Ips: ", public_ip)
    print("Domains: ", domain)

    generate_self_signed_cert(
        common_name=domain,
        san_dns_names=[
            domain,
            "localhost",
            os.environ["BACKEND_PYTHON_DOCKER_URL"],
            f"backend_python_{os.environ["INSTANCE_NAME"]}",
        ],
        san_ip_addresses=san_ips,
        output_dir=output_dir,
        days_valid=365,
    )

########################################
# Point d'entrée
########################################

if __name__ == "__main__":
    dotenv.load_dotenv()

    env = os.getenv("ENV", "dev")
    mode = (os.getenv("TRAEFIK_MODE") or ("none" if env == "dev" else "local")).strip().lower()

    generate_internal_cert()
    generate_external_cert(domain=os.environ["INSTANCE_HOST"], public_ip=os.environ["INSTANCE_IP"])

    # Traefik en mode local : cert signé par la CA locale (le mode 'domain' utilise Let's Encrypt)
    if mode == "local":
        generate_traefik_local_cert()

    # ToDo
    # Anciennes fonctions: generate_self_signed_cert met ca = True sur un certificat feuille, ce qui est déconseillé. Cela n'impacte pas Traefik, mais vous pouvez le passer à False pour le certificat externe si vous le souhaitez.
    # Versions: not_valid_after_utc nécessite cryptography >= 42, sinon utilisez not_valid_after(date naïve en UTC).