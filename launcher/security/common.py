import ipaddress
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import serialization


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
