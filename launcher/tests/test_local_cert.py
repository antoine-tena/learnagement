"""Le certificat de Traefik en mode local, signé par l'autorité locale de l'instance."""

import stat
from pathlib import Path

import pytest
from cryptography import x509

from launcher import local_cert


@pytest.fixture
def hosts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOMAIN", "localhost")
    monkeypatch.setenv("INSTANCE_HOST", "machine.example")
    monkeypatch.setenv("INSTANCE_IP", "192.0.2.7")


def names_of(cert_path: Path) -> tuple[set[str], set[str]]:
    cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
    san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    return (
        set(san.get_values_for_type(x509.DNSName)),
        {str(address) for address in san.get_values_for_type(x509.IPAddress)},
    )


@pytest.mark.usefixtures("hosts")
def test_the_certificate_covers_the_subdomains_and_the_address(tmp_path: Path) -> None:
    local_cert.generate_traefik_local_cert(str(tmp_path))
    dns_names, addresses = names_of(tmp_path / "local.pem")
    assert {"localhost", "*.localhost", "machine.example", "*.machine.example"} <= dns_names
    assert addresses == {"127.0.0.1", "192.0.2.7"}


@pytest.mark.usefixtures("hosts")
def test_the_certificate_is_signed_by_the_local_authority(tmp_path: Path) -> None:
    local_cert.generate_traefik_local_cert(str(tmp_path))
    cert = x509.load_pem_x509_certificate((tmp_path / "local.pem").read_bytes())
    authority = x509.load_pem_x509_certificate((tmp_path / "ca.pem").read_bytes())
    assert cert.issuer == authority.subject
    cert.verify_directly_issued_by(authority)


@pytest.mark.usefixtures("hosts")
def test_private_keys_are_readable_by_their_owner_only(tmp_path: Path) -> None:
    local_cert.generate_traefik_local_cert(str(tmp_path))
    for name in ("local-key.pem", "ca-key.pem"):
        assert stat.S_IMODE((tmp_path / name).stat().st_mode) == 0o600


@pytest.mark.usefixtures("hosts")
def test_an_up_to_date_certificate_is_kept(tmp_path: Path) -> None:
    local_cert.generate_traefik_local_cert(str(tmp_path))
    before = (tmp_path / "local.pem").read_bytes()
    local_cert.generate_traefik_local_cert(str(tmp_path))
    assert (tmp_path / "local.pem").read_bytes() == before


@pytest.mark.usefixtures("hosts")
def test_a_new_host_renews_the_certificate_but_keeps_the_authority(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    local_cert.generate_traefik_local_cert(str(tmp_path))
    authority = (tmp_path / "ca.pem").read_bytes()
    monkeypatch.setenv("INSTANCE_HOST", "other.example")
    local_cert.generate_traefik_local_cert(str(tmp_path))
    assert "other.example" in names_of(tmp_path / "local.pem")[0]
    assert (tmp_path / "ca.pem").read_bytes() == authority
