"""Fixtures globais pros smoke tests.

Usa --no-migrations --reuse-db (pytest.ini) pra criar tabelas diretamente dos models
(rápido, sem aplicar migrations legacy). O DB de test é efêmero, criado fresh,
não toca em app_dev.
"""
import pytest
from django.contrib.auth import get_user_model
from django.test import Client


@pytest.fixture
def admin_user(db):
    User = get_user_model()
    u, _ = User.objects.get_or_create(
        username="pytest-smoke",
        defaults={"is_superuser": True, "is_staff": True, "email": "smoke@test"},
    )
    u.set_password("smokepass")
    u.is_superuser = True
    u.is_staff = True
    u.save()
    return u


@pytest.fixture
def admin_client(admin_user):
    c = Client()
    assert c.login(username="pytest-smoke", password="smokepass"), "login failed"
    return c
