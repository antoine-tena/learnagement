import ipaddress
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from launcher.security.common import LEAF_DAYS_VALID, RENEW_BEFORE_DAYS, _is_ip, _write_key, _load_cert
from launcher.security.local_ca import _get_or_create_local_ca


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
