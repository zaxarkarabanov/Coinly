"""Тесты путей ресурсов (schema/qss доступны)."""

from coinly.paths import default_db_path, package_root, resource_path, schema_path


def test_schema_and_qss_exist() -> None:
    assert schema_path().is_file()
    assert resource_path("light.qss").is_file()
    assert resource_path("dark.qss").is_file()
    assert resource_path("app.ico").is_file()
    assert package_root().name == "coinly"
    assert default_db_path().name == "coinly.db"
