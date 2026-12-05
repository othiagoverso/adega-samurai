
import pytest
from flask import Flask

from models import db, Cliente, Venda, Pagamento
from services import centavos, saldo


@pytest.fixture
def banco():
    """Cria um banco de dados isolado para os testes."""
    aplicacao = Flask(__name__)

    aplicacao.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    db.init_app(aplicacao)

    with aplicacao.app_context():
        db.create_all()

        try:
            yield db
        finally:
            db.session.remove()
            db.drop_all()
            db.engine.dispose()


# TESTES UNITÁRIOS: VALORES MONETÁRIOS

@pytest.mark.parametrize("valor, esperado", [
    ("12,50", 1250),
    ("12.50", 1250),
    ("0", 0),
    ("100", 10000),
    ("0,01", 1),
    ("24,00", 2400),
    ("99999999", 9999999900),
])
def test_centavos_valido(valor, esperado):
    assert centavos(valor) == esperado


@pytest.mark.parametrize("valor", [
    "-10",
    "abc",
    "",
    "12,345",
    "NaN",
    "Infinity",
    "100000000",
    None,
])
def test_centavos_invalido(valor):
    with pytest.raises(ValueError):
        centavos(valor)


# TESTES DE INTEGRAÇÃO: BANCO DE DADOS

def test_cliente_sem_divida(banco):
    cliente = Cliente(nome="Cliente Teste")

    banco.session.add(cliente)
    banco.session.commit()

    assert saldo(cliente.id) == 0


def test_saldo_venda_fiado(banco):
    cliente = Cliente(nome="Cliente Teste")

    banco.session.add(cliente)
    banco.session.flush()

    venda = Venda(
        total=2400,
        tipo="fiado",
        cliente_id=cliente.id,
    )

    banco.session.add(venda)
    banco.session.commit()

    assert saldo(cliente.id) == 2400


def test_pagamento_parcial(banco):
    cliente = Cliente(nome="Cliente Teste")

    banco.session.add(cliente)
    banco.session.flush()

    venda = Venda(
        total=2400,
        tipo="fiado",
        cliente_id=cliente.id,
    )

    pagamento = Pagamento(
        cliente_id=cliente.id,
        valor=1000,
    )

    banco.session.add_all([venda, pagamento])
    banco.session.commit()

    assert saldo(cliente.id) == 1400


def test_pagamento_total(banco):
    cliente = Cliente(nome="Cliente Teste")

    banco.session.add(cliente)
    banco.session.flush()

    venda = Venda(
        total=2400,
        tipo="fiado",
        cliente_id=cliente.id,
    )

    pagamento = Pagamento(
        cliente_id=cliente.id,
        valor=2400,
    )

    banco.session.add_all([venda, pagamento])
    banco.session.commit()

    assert saldo(cliente.id) == 0


def test_venda_imediata_nao_gera_divida(banco):
    cliente = Cliente(nome="Cliente Teste")

    banco.session.add(cliente)
    banco.session.flush()

    venda = Venda(
        total=5000,
        tipo="imediato",
        cliente_id=cliente.id,
    )

    banco.session.add(venda)
    banco.session.commit()

    assert saldo(cliente.id) == 0


def test_saldos_independentes(banco):
    cliente_a = Cliente(nome="Cliente A")
    cliente_b = Cliente(nome="Cliente B")

    banco.session.add_all([cliente_a, cliente_b])
    banco.session.flush()

    venda_a = Venda(
        total=2400,
        tipo="fiado",
        cliente_id=cliente_a.id,
    )

    venda_b = Venda(
        total=5000,
        tipo="fiado",
        cliente_id=cliente_b.id,
    )

    banco.session.add_all([venda_a, venda_b])
    banco.session.commit()

    assert saldo(cliente_a.id) == 2400
    assert saldo(cliente_b.id) == 5000
