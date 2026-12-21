import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from launcher.security.common import CA_DAYS_VALID, _write_key, _load_cert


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
