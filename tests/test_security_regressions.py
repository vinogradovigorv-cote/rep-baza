import pytest


@pytest.mark.parametrize(
    "path",
    [
        "/debug/db",
        "/debug/students_full",
        "/debug/token",
    ],
)
@pytest.mark.xfail(
    strict=True,
    reason="Known security issue: public debug endpoint",
)
def test_debug_endpoints_are_not_public(client, path):
    response = client.get(path)

    assert response.status_code == 404
