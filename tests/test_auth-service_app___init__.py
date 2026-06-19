"""Tests for auth-service/app/__init__.py package initialization."""

import importlib
import sys
import pytest


def get_app_module():
    """Helper to import the app module from auth-service."""
    import importlib.util
    import os

    module_path = os.path.join(
        os.path.dirname(__file__), "..", "auth-service", "app", "__init__.py"
    )
    module_path = os.path.abspath(module_path)

    spec = importlib.util.spec_from_file_location("auth_service_app", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestAuthServicePackageInit:
    """Tests for the auth-service app package __init__.py."""

    def test_package_is_importable(self):
        """Happy path: the package can be imported without errors."""
        module = get_app_module()
        assert module is not None

    def test_version_attribute_exists(self):
        """Happy path: __version__ attribute is present in the module."""
        module = get_app_module()
        assert hasattr(module, "__version__"), (
            "__version__ attribute should be defined in the package"
        )

    def test_version_value_is_correct(self):
        """Happy path: __version__ should equal '1.0.0'."""
        module = get_app_module()
        assert module.__version__ == "1.0.0", (
            f"Expected version '1.0.0', got '{module.__version__}'"
        )

    def test_version_is_string_type(self):
        """Edge case: __version__ must be a string, not an int or other type."""
        module = get_app_module()
        assert isinstance(module.__version__, str), (
            f"__version__ should be of type str, got {type(module.__version__)}"
        )