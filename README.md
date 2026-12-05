# Adega Samurai — MVP acadêmico

Integre estes arquivos na raiz do repositório existente, em branch própria. Não substitua `.git`. O pacote não contém banco nem credenciais.

## Fedora

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python -m flask --app app init-db
python -m flask --app app demo
python -m flask --app app criar-usuario --nome demo --perfil administrador
python -m pytest --cov=app --cov=models --cov=services --cov-report=term-missing -v
python app.py
```

Use senha de pelo menos 12 caracteres, solicitada no terminal. Abra http://127.0.0.1:5000. Dados demo fictícios. Banco em instance/samurai.db. Para manter sessões entre reinícios, configure uma chave estável fora do Git. Não use servidor de desenvolvimento na internet.

## Demonstração

Login, menu, produtos, clientes, venda fiada de duas unidades de Refrigerante Cola 2 L (R$24), resultado, pagamento R$10, saldo R$14 e histórico. Ative Alto contraste e use Tab para demonstrar foco. Capturas devem ser reais. Datas do histórico em UTC.

## Limitações

Protótipo local, sem gestão de estoque, cancelamento, edição, gestão de usuários pela interface, limitação de tentativas de login ou autorização diferenciada por perfil (contas criadas via CLI). Não validado para concorrência de pagamentos; uso individual. Sem auditoria de dependências, teste WCAG completo, desempenho ou validação com parceiro. Não use dados reais nem exponha publicamente. HTTPS=1 habilita cookie Secure quando houver HTTPS. Valores armazenados em centavos inteiros. Testes incluídos precisam ser executados no ambiente com dependências; não há resultado de CI garantido.
