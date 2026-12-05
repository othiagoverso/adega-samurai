
from urllib.parse import urlsplit

import pytest
from app import app


def test_pagina_login():
    with app.test_client() as client:
        response = client.get("/entrar")
        assert response.status_code == 200
        assert b"Adega Samurai" in response.data


@pytest.mark.parametrize("rota", [
    "/",
    "/produtos",
    "/clientes",
    "/vendas",
    "/fiados",
    "/historico",
    "/vendas/1",
])
def test_rotas_protegidas(rota):
    with app.test_client() as client:
        response = client.get(rota)
        assert response.status_code == 302
        assert urlsplit(response.location).path == "/entrar"


@pytest.mark.parametrize("arquivo", [
    "/static/style.css",
    "/static/app.js",
])
def test_arquivos_estaticos(arquivo):
    with app.test_client() as client:
        response = client.get(arquivo)
        assert response.status_code == 200


def test_pagina_inexistente():
    with app.test_client() as client:
        response = client.get("/pagina-inexistente")
        assert response.status_code == 404
