"""Harness sanity checks. Real tests arrive with the endpoints in Step 2."""

import app


def test_app_package_imports() -> None:
    # Proves pytest can import the application package from the repo root.
    assert app.__name__ == "app"
