import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import click
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import event
from sqlalchemy.engine import Engine
from models import db, Usuario, Produto, Cliente, Venda, Item, Pagamento
from services import centavos, saldo

@event.listens_for(Engine, 'connect')
def sqlite_fk(conn, record):
    import sqlite3
    if isinstance(conn, sqlite3.Connection): conn.execute('PRAGMA foreign_keys=ON')

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(SECRET_KEY=os.getenv('SECRET_KEY'), SQLALCHEMY_DATABASE_URI='sqlite:///samurai.db', SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.getenv('HTTPS')=='1', PERMANENT_SESSION_LIFETIME=timedelta(minutes=30), MAX_CONTENT_LENGTH=65536)
    if test_config: app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    CSRFProtect(app)
    login = LoginManager(app); login.login_view='entrar'
    @login.user_loader
    def load(uid): return db.session.get(Usuario, int(uid))
    @app.template_filter('brl')
    def brl(v): return 'R$ '+f'{v/100:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')
    @app.before_request
    def guard():
        if not app.config['SECRET_KEY']: abort(503)
        if current_user.is_authenticated:
            now = datetime.now(timezone.utc).timestamp()
            if now-session.get('atividade', now)>1800:
                logout_user(); session.clear(); return redirect(url_for('entrar'))
            session['atividade']=now
    @app.cli.command('init-db')
    def init_db(): db.create_all(); click.echo('Banco inicializado.')
    @app.cli.command('criar-usuario')
    @click.option('--nome', prompt=True)
    @click.option('--perfil', type=click.Choice(['administrador','funcionario']), default='funcionario')
    @click.password_option()
    def criar_usuario(nome, perfil, password):
        if len(password)<12: raise click.ClickException('Senha deve ter pelo menos 12 caracteres.')
        if Usuario.query.filter_by(nome=nome).first(): raise click.ClickException('Usuário existente.')
        db.session.add(Usuario(nome=nome, perfil=perfil, senha=generate_password_hash(password))); db.session.commit()
    @app.cli.command('demo')
    def demo():
        db.create_all()
        if not Produto.query.first(): db.session.add_all([Produto(nome='Refrigerante Cola 2 L', preco=1200),Produto(nome='Água mineral 500 ml',preco=350),Produto(nome='Suco de uva',preco=800)])
        if not Cliente.query.first(): db.session.add(Cliente(nome='João Exemplo'))
        db.session.commit(); click.echo('Dados fictícios inseridos.')
    @app.route('/entrar', methods=['GET','POST'])
    def entrar():
        if request.method=='POST':
            u=Usuario.query.filter_by(nome=request.form.get('nome','')).first()
            if u and check_password_hash(u.senha,request.form.get('senha','')):
                session.clear(); login_user(u); session.permanent=True; return redirect(url_for('inicio'))
            flash('Usuário ou senha inválidos.', 'erro')
        return render_template('page.html', page='login', titulo='Entrar')
    @app.post('/sair')
    @login_required
    def sair(): logout_user(); session.clear(); return redirect(url_for('entrar'))
    @app.get('/')
    @login_required
    def inicio(): return render_template('page.html',page='inicio',titulo='Painel de gestão')
    @app.route('/produtos', methods=['GET','POST'])
    @login_required
    def produtos():
        if request.method=='POST':
            try:
                nome=request.form.get('nome','').strip(); preco=centavos(request.form.get('preco',''))
                if not nome or len(nome)>120: raise ValueError('Informe o nome do produto.')
                db.session.add(Produto(nome=nome,preco=preco)); db.session.commit(); flash('Produto cadastrado.', 'ok'); return redirect(url_for('produtos'))
            except ValueError as e: flash(str(e),'erro')
        return render_template('page.html',page='produtos',titulo='Produtos',rows=Produto.query.filter_by(ativo=True).order_by(Produto.nome).all())
    @app.route('/clientes',methods=['GET','POST'])
    @login_required
    def clientes():
        if request.method=='POST':
            nome=request.form.get('nome','').strip(); tel=request.form.get('telefone','').strip()
            if nome and len(nome)<=120 and len(tel)<=30:
                db.session.add(Cliente(nome=nome,telefone=tel)); db.session.commit(); flash('Cliente cadastrado.','ok'); return redirect(url_for('clientes'))
            flash('Verifique nome e telefone.','erro')
        return render_template('page.html',page='clientes',titulo='Clientes',rows=Cliente.query.order_by(Cliente.nome).all())
    @app.route('/vendas',methods=['GET','POST'])
    @login_required
    def vendas():
        ps=Produto.query.filter_by(ativo=True).order_by(Produto.nome).all(); cs=Cliente.query.order_by(Cliente.nome).all()
        if request.method=='POST':
            try:
                tipo=request.form.get('tipo'); cid=request.form.get('cliente',type=int)
                if tipo not in ('imediato','fiado'): raise ValueError('Selecione a forma de pagamento.')
                if tipo=='fiado' and not db.session.get(Cliente,cid or 0): raise ValueError('Selecione um cliente para o fiado.')
                itens=[]
                for p in ps:
                    q=int(request.form.get(f'q{p.id}','0') or '0')
                    if not 0<=q<=999: raise ValueError('Quantidade inválida.')
                    if q: itens.append(Item(produto_id=p.id,quantidade=q,preco=p.preco))
                if not itens: raise ValueError('Adicione pelo menos um produto.')
                v=Venda(tipo=tipo,cliente_id=cid if tipo=='fiado' else None,total=sum(i.quantidade*i.preco for i in itens),itens=itens)
                db.session.add(v); db.session.commit(); return redirect(url_for('resultado',vid=v.id))
            except ValueError as e: flash(str(e),'erro')
        return render_template('page.html',page='vendas',titulo='Registrar venda',produtos=ps,clientes=cs)
    @app.get('/vendas/<int:vid>')
    @login_required
    def resultado(vid):
        v=db.get_or_404(Venda,vid); return render_template('page.html',page='resultado',titulo='Resultado da venda',v=v,saldo=saldo(v.cliente_id) if v.cliente_id else 0)
    @app.route('/fiados',methods=['GET','POST'])
    @login_required
    def fiados():
        if request.method=='POST':
            try:
                cid=request.form.get('cliente',type=int); valor=centavos(request.form.get('valor',''))
                if not db.session.get(Cliente,cid or 0) or not 0<valor<=saldo(cid): raise ValueError('Pagamento deve ser positivo e não superar o saldo.')
                db.session.add(Pagamento(cliente_id=cid,valor=valor)); db.session.commit(); flash('Pagamento registrado.','ok'); return redirect(url_for('fiados'))
            except ValueError as e: flash(str(e),'erro')
        return render_template('page.html',page='fiados',titulo='Controle de fiado',rows=[(c,saldo(c.id)) for c in Cliente.query.all()])
    @app.get('/historico')
    @login_required
    def historico():
        q=Venda.query
        try:
            if request.args.get('inicio'): q=q.filter(Venda.data>=datetime.fromisoformat(request.args['inicio']))
            if request.args.get('fim'): q=q.filter(Venda.data<datetime.fromisoformat(request.args['fim'])+timedelta(days=1))
        except ValueError: flash('Data inválida.','erro')
        return render_template('page.html',page='historico',titulo='Histórico de vendas',rows=q.order_by(Venda.id.desc()).all())
    return app

app=create_app()
if __name__=='__main__':
    if not app.config['SECRET_KEY']: raise RuntimeError('Configure SECRET_KEY.')
    app.run(debug=False)
