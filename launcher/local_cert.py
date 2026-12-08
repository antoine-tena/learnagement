"""Le certificat de Traefik en mode local, signé par une autorité de certification locale.

L'autorité est créée une fois et réutilisée : un poste client n'installe `ca.pem` qu'une fois.
Le certificat couvre les sous-domaines de `DOMAIN` et de `INSTANCE_HOST` (règles `Host()` de
Traefik) et l'accès direct par adresse IP et port.
"""

import ipaddress
import logging
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.types import CertificateIssuerPrivateKeyTypes
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

logger = logging.getLogger(__name__)

DEFAULT_OUTPUT_DIR = "./deploy/certs/traefik"
# Apple (iOS, macOS) refuse les certificats serveur de plus de 825 jours
LEAF_DAYS_VALID = 825
CA_DAYS_VALID = 3650
RENEW_BEFORE_DAYS = 30
CLOCK_SKEW = timedelta(minutes=5)
CA_KEY_BITS = 4096
LEAF_KEY_BITS = 2048
LOCALHOST_NAMES = {"localhost", "*.localhost"}
LOCALHOST_IP = "127.0.0.1"


def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return False
    return True


def _write_key(path: Path, key: rsa.RSAPrivateKey) -> None:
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


def _key_usage(is_ca: bool) -> x509.KeyUsage:
    """Une autorité signe des certificats ; un certificat de serveur signe et chiffre l'échange."""
    return x509.KeyUsage(
        digital_signature=True,
        key_cert_sign=is_ca,
        crl_sign=is_ca,
        key_encipherment=not is_ca,
        content_commitment=False,
        data_encipherment=False,
        key_agreement=False,
        encipher_only=False,
        decipher_only=False,
    )


def _build_ca() -> tuple[x509.Certificate, rsa.RSAPrivateKey]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=CA_KEY_BITS)
    instance = os.getenv("INSTANCE_NAME", "local")
    name = x509.Name(
        [
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Learnagement"),
            x509.NameAttribute(NameOID.COMMON_NAME, f"Learnagement Local CA ({instance})"),
        ]
    )
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - CLOCK_SKEW)
        .not_valid_after(now + timedelta(days=CA_DAYS_VALID))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(_key_usage(is_ca=True), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .sign(key, hashes.SHA256())
    )
    return cert, key


def get_or_create_local_ca(output_dir: Path) -> tuple[x509.Certificate, rsa.RSAPrivateKey]:
    """L'autorité locale de `output_dir`, créée à la première demande."""
    cert_path, key_path = output_dir / "ca.pem", output_dir / "ca-key.pem"
    if cert_path.exists() and key_path.exists():
        key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
        if not isinstance(key, rsa.RSAPrivateKey):
            raise TypeError(f"{key_path} n'est pas une clé RSA")
        return _load_cert(cert_path), key
    cert, key = _build_ca()
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    _write_key(key_path, key)
    logger.info("Local CA created: %s (to install on the client machines)", cert_path)
    return cert, key


def traefik_san_entries() -> tuple[list[str], list[str]]:
    """Les noms et adresses du certificat : ceux des règles Host() et l'accès par IP."""
    dns_names = set(LOCALHOST_NAMES)
    addresses = {LOCALHOST_IP}
    for host in (os.getenv("DOMAIN"), os.getenv("INSTANCE_HOST")):
        if not host:
            continue
        if _is_ip(host):
            addresses.add(host)
        else:
            # le joker couvre www.<hôte>, dash.<hôte> et phpmyadmin.<hôte>
            dns_names.update({host, f"*.{host}"})
    if instance_ip := os.getenv("INSTANCE_IP"):
        addresses.add(instance_ip)
    return sorted(dns_names), sorted(addresses)


def cert_is_up_to_date(
    cert_path: Path, key_path: Path, dns_names: list[str], addresses: list[str]
) -> bool:
    """Le certificat existe, couvre exactement ces noms et vit encore assez longtemps."""
    if not (cert_path.exists() and key_path.exists()):
        return False
    try:
        cert = _load_cert(cert_path)
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except (ValueError, x509.ExtensionNotFound):
        return False
    current_dns = set(san.get_values_for_type(x509.DNSName))
    current_addresses = {str(address) for address in san.get_values_for_type(x509.IPAddress)}
    if current_dns != set(dns_names) or current_addresses != set(addresses):
        return False
    return cert.not_valid_after_utc - datetime.now(UTC) > timedelta(days=RENEW_BEFORE_DAYS)


def _sign_leaf(
    key: rsa.RSAPrivateKey,
    san: list[x509.GeneralName],
    ca: tuple[x509.Certificate, CertificateIssuerPrivateKeyTypes],
) -> x509.Certificate:
    ca_cert, ca_key = ca
    first_name = str(san[0].value)
    now = datetime.now(UTC)
    return (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, first_name)]))
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - CLOCK_SKEW)
        .not_valid_after(now + timedelta(days=LEAF_DAYS_VALID))
        .add_extension(x509.SubjectAlternativeName(san), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(_key_usage(is_ca=False), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False
        )
        .sign(ca_key, hashes.SHA256())
    )


def generate_traefik_local_cert(output_dir: str = DEFAULT_OUTPUT_DIR, force: bool = False) -> None:
    """Écrit `local.pem` et `local-key.pem`, sauf s'ils couvrent déjà les noms et durent encore.

    Le certificat est servi par sous-domaine (`https://www.<hôte>`) et par adresse et port
    (`https://<ip>:<port>`), où le navigateur n'envoie pas de nom : c'est le certificat par défaut.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    cert_path, key_path = out / "local.pem", out / "local-key.pem"
    dns_names, addresses = traefik_san_entries()
    if not force and cert_is_up_to_date(cert_path, key_path, dns_names, addresses):
        logger.info("Traefik certificate up to date: %s", cert_path)
        return
    ca = get_or_create_local_ca(out)
    key = rsa.generate_private_key(public_exponent=65537, key_size=LEAF_KEY_BITS)
    san: list[x509.GeneralName] = [x509.DNSName(name) for name in dns_names]
    san += [x509.IPAddress(ipaddress.ip_address(address)) for address in addresses]
    cert_path.write_bytes(_sign_leaf(key, san, ca).public_bytes(serialization.Encoding.PEM))
    _write_key(key_path, key)
    logger.info("Traefik certificate written: %s (%s, %s)", cert_path, dns_names, addresses)
