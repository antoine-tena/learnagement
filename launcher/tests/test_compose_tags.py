"""Les lignes de fragment marquées `# si:` : gardées ou retirées avec ce qu'elles contiennent."""

from launcher.compose_tags import filter_lines

FRAGMENT = """\
    service:
        ports: # si: !traefik
            - "80:80"
        labels: # si: traefik
            - one
            - two # si: local
            - three # si: domain
        volumes:
            - code:/app # si: dev

            - data:/data
        other: kept
"""


def test_a_dropped_key_takes_its_block_with_it() -> None:
    kept = filter_lines(FRAGMENT, {"traefik", "local", "prod"})
    assert "ports" not in kept
    assert '"80:80"' not in kept
    assert "- code" not in kept
    assert "other: kept" in kept


def test_a_kept_line_loses_its_marker() -> None:
    kept = filter_lines(FRAGMENT, {"traefik", "local", "dev"})
    assert "# si:" not in kept
    assert "- two\n" in kept
    assert "- three" not in kept
    assert "- code:/app\n" in kept


def test_without_traefik_the_labels_go_and_the_ports_stay() -> None:
    kept = filter_lines(FRAGMENT, {"dev"})
    assert 'ports:\n            - "80:80"' in kept
    assert "labels" not in kept
    assert "- one" not in kept


def test_every_label_must_hold() -> None:
    both = "a: 1 # si: local phpmyadmin\n"
    assert filter_lines(both, {"local", "phpmyadmin"}) == "a: 1\n"
    assert filter_lines(both, {"local"}) == "\n"
