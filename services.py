from decimal import Decimal, InvalidOperation
from sqlalchemy import func
from models import db, Venda, Pagamento

def centavos(texto):
    try:
        v = Decimal(texto.replace(',', '.'))
        if not v.is_finite() or v < 0 or v > 99999999 or v != v.quantize(Decimal('.01')): raise ValueError()
        return int(v * 100)
    except (InvalidOperation, ValueError, AttributeError):
        raise ValueError('Informe um valor monetário válido, com até duas casas decimais.')

def saldo(cid):
    vendas = db.session.query(func.coalesce(func.sum(Venda.total), 0)).filter_by(cliente_id=cid, tipo='fiado').scalar()
    pagamentos = db.session.query(func.coalesce(func.sum(Pagamento.valor), 0)).filter_by(cliente_id=cid).scalar()
    return vendas - pagamentos
