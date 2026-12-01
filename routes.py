import math
from flask import Blueprint, render_template, request, url_for, flash, redirect, jsonify
import db

main = Blueprint('main', __name__)


@main.app_template_filter('brl')
def formatar_brl(valor):
    """1234.5 -> 'R$ 1.234,50'"""
    valor = valor or 0
    txt = f'{valor:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return f'R$ {txt}'


@main.app_template_filter('datahora')
def formatar_datahora(valor):
    """'2026-11-30 18:55:00' -> '30/11/2026 18:55'"""
    if not valor:
        return '—'
    try:
        d, h = valor.split(' ')
        a, m, dia = d.split('-')
        return f'{dia}/{m}/{a} {h[:5]}'
    except ValueError:
        return valor

# ============================================================
# PAINEL DE CONTROLE
# ============================================================

@main.route('/')
def dashboard():
    metricas = db.get_metricas_dashboard()
    criticos = db.get_produtos_estoque_baixo()[:5]
    return render_template(
        'index.html',
        metricas=metricas,
        vendas_metricas=db.get_metricas_vendas(),
        produtos_criticos=criticos
    )
    
# ============================================================
# PRODUTOS
# ============================================================

@main.route('/produtos')
def lista_produtos():
    """
    Lista paginada de todos os produtos.

    Parâmetros GET suportados:
      ?q=termo   → filtro de busca por nome ou SKU
      ?pagina=N  → número da página (padrão: 1)
    """
    # request.args lê os parâmetros da URL (query string)]
    
    busca = request.args.get('q', '').strip()
    pagina = request.args.get('pagina', 1, type=int)
    por_pagina = 10

    produtos, total = db.get_todos_produtos(
        busca=busca, pagina=pagina, por_pagina=por_pagina
    )
    # math.ceil arredonda para cima: 21 itens / 10 = 3 páginas
    total_paginas = math.ceil(total / por_pagina) if total > 0 else 1

    return render_template(
        'produtos/lista.html',
        produtos=produtos,
        busca=busca,
        pagina=pagina,
        total_paginas=total_paginas,
        total=total
    )
    
@main.route('/produtos/adicionar', methods=['GET', 'POST'])
def adicionar_produto():
    """
    GET  → Exibe formulário de cadastro vazio.
    POST → Valida os dados e cria o produto no banco.

    Padrão PRG (Post/Redirect/Get): após salvar com sucesso,
    redirecionamos para evitar que o navegador reenvie o
    formulário ao recarregar a página.
    """
    if request.method == 'POST':
        # Coleta e sanitiza os dados do formulário
        nome = request.form.get('nome', '').strip()
        # SKU sempre em maiúsculas para consistência
        sku = request.form.get('sku', '').strip().upper()
        descricao = request.form.get('descricao', '').strip()
        # Substitui vírgula por ponto para aceitar "1,99" e "1.99"
        preco_str = request.form.get('preco', '0').replace(',', '.')
        quantidade_str = request.form.get('quantidade', '0')
        localizacao = request.form.get('localizacao', '').strip()

        # --- Validação ---
        erros = []

        if not nome:
            erros.append("O nome do produto é obrigatório.")
        if not sku:
            erros.append("O SKU é obrigatório.")

        try:
            preco = float(preco_str)
            if preco < 0:
                erros.append("O preço não pode ser negativo.")
        except ValueError:
            erros.append("Formato de preço inválido. Use números (ex: 29.90).")
            preco = 0.0

        try:
            quantidade = int(quantidade_str)
            if quantidade < 0:
                erros.append("A quantidade não pode ser negativa.")
        except ValueError:
            erros.append("A quantidade deve ser um número inteiro.")
            quantidade = 0

        # Verifica unicidade do SKU
        if sku and db.get_produto_por_sku(sku):
            erros.append(
                f"O SKU '{sku}' já está em uso. Cada produto precisa de um SKU único."
            )

        if erros:
            for erro in erros:
                flash(erro, 'danger')
            # Reenvia os dados para o formulário não perder o que o usuário digitou
            return render_template(
                'produtos/adicionar.html', form_data=request.form
            )

        # Tudo válido → persiste no banco
        db.criar_produto(nome, sku, descricao, preco, quantidade, localizacao)
        flash(f"Produto '{nome}' cadastrado com sucesso!", 'success')
        return redirect(url_for('main.lista_produtos'))

    # Método GET → formulário em branco
    return render_template('produtos/adicionar.html', form_data={})

@main.route('/produtos/editar/<int:id>', methods=['GET', 'POST'])
def editar_produto(id):
    """
    GET  → Formulário preenchido com os dados atuais do produto.
    POST → Valida e salva as alterações.

    O <int:id> na rota é um conversor: Flask garante que 'id'
    seja um inteiro antes de chamar a função.
    """
    produto = db.get_produto_por_id(id)

    if not produto:
        flash("Produto não encontrado.", 'danger')
        return redirect(url_for('main.lista_produtos'))

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        sku = request.form.get('sku', '').strip().upper()
        descricao = request.form.get('descricao', '').strip()
        preco_str = request.form.get('preco', '0').replace(',', '.')
        quantidade_str = request.form.get('quantidade', '0')
        localizacao = request.form.get('localizacao', '').strip()

        erros = []

        if not nome:
            erros.append("O nome do produto é obrigatório.")
        if not sku:
            erros.append("O SKU é obrigatório.")

        try:
            preco = float(preco_str)
            if preco < 0:
                erros.append("O preço não pode ser negativo.")
        except ValueError:
            erros.append("Formato de preço inválido.")
            preco = 0.0

        try:
            quantidade = int(quantidade_str)
            if quantidade < 0:
                erros.append("A quantidade não pode ser negativa.")
        except ValueError:
            erros.append("A quantidade deve ser um número inteiro.")
            quantidade = 0

        # Na edição, excluímos o próprio produto da verificação de SKU
        if sku and db.get_produto_por_sku(sku, excluir_id=id):
            erros.append(f"O SKU '{sku}' já pertence a outro produto.")

        if erros:
            for erro in erros:
                flash(erro, 'danger')
            return render_template(
                'produtos/editar.html',
                produto=produto,
                form_data=request.form
            )

        db.atualizar_produto(id, nome, sku, descricao, preco, quantidade, localizacao)
        flash(f"Produto '{nome}' atualizado com sucesso!", 'success')
        return redirect(url_for('main.lista_produtos'))

    # GET → preenche o formulário com os dados atuais
    return render_template(
        'produtos/editar.html',
        produto=produto,
        form_data=produto  # sqlite3.Row se comporta como dict no template
    )

@main.route('/produtos/deletar/<int:id>', methods=['POST'])
def deletar_produto(id):
    """
    Aceita APENAS método POST (nunca GET).
    Isso evita que alguém delete um produto apenas acessando
    uma URL, seja por engano ou de forma maliciosa.
    A confirmação é feita via JavaScript (modal no navegador).
    """
    produto = db.get_produto_por_id(id)

    if produto:
        nome = produto['nome']
        db.deletar_produto(id)
        flash(f"Produto '{nome}' excluído com sucesso.", 'success')
    else:
        flash("Produto não encontrado.", 'danger')

    return redirect(url_for('main.lista_produtos'))

# ============================================================
# RELATÓRIO: ESTOQUE BAIXO
# ============================================================

@main.route('/relatorio/estoque-baixo')
def relatorio_estoque_baixo():
    """Página de relatório listando apenas os produtos com estoque crítico."""
    produtos = db.get_produtos_estoque_baixo()
    return render_template(
        'relatorio/estoque_baixo.html',
        produtos=produtos,
        limiar=db.LIMIAR_ESTOQUE_BAIXO
    )
    
# ============================================================
# TRANSAÇÃO DE ESTOQUE
# ============================================================

@main.route('/produtos/<int:id>/transacao', methods=['GET', 'POST'])
def transacao_estoque(id):
    """
    Permite registrar movimentações rápidas de estoque:
    - Entrada: produto chegou (compra/recebimento)
    - Saída: produto saiu (venda/consumo/perda)

    Mais prático que abrir o formulário de edição completo.
    """
    produto = db.get_produto_por_id(id)

    if not produto:
        flash("Produto não encontrado.", 'danger')
        return redirect(url_for('main.lista_produtos'))

    if request.method == 'POST':
        tipo = request.form.get('tipo')  # 'entrada' ou 'saida'
        quantidade_str = request.form.get('quantidade', '0')

        try:
            quantidade = int(quantidade_str)
            if quantidade <= 0:
                raise ValueError("Deve ser positivo")
        except ValueError:
            flash(
                "Informe uma quantidade válida (número inteiro maior que zero).",
                'danger'
            )
            return render_template('produtos/transacao.html', produto=produto)

        sucesso, mensagem = db.registrar_transacao(id, tipo, quantidade)

        if sucesso:
            flash(mensagem, 'success')
            return redirect(url_for('main.lista_produtos'))
        else:
            flash(mensagem, 'danger')

    return render_template('produtos/transacao.html', produto=produto)


# ============================================================
# VENDAS E NOTAS
# ============================================================

@main.route('/vendas')
def lista_vendas():
    """Histórico de vendas com filtros (busca, período, status) e resumo."""
    busca = request.args.get('q', '').strip()
    data_ini = request.args.get('de', '').strip()
    data_fim = request.args.get('ate', '').strip()
    status = request.args.get('status', '').strip()
    pagina = max(request.args.get('pagina', 1, type=int), 1)
    por_pagina = 15

    vendas, total, resumo = db.listar_vendas(
        busca=busca, data_ini=data_ini, data_fim=data_fim,
        status=status, pagina=pagina, por_pagina=por_pagina
    )
    total_paginas = math.ceil(total / por_pagina) if total > 0 else 1
    return render_template(
        'vendas/lista.html', vendas=vendas, total=total, resumo=resumo,
        busca=busca, data_ini=data_ini, data_fim=data_fim, status=status,
        pagina=pagina, total_paginas=total_paginas
    )


@main.route('/vendas/nova', methods=['GET', 'POST'])
def nova_venda():
    """Tela de venda: escolhe produtos, finaliza e já emite a nota."""
    if request.method == 'POST':
        refs = request.form.getlist('item')          # ex.: "produto:3" ou "servico:1"
        qtds = request.form.getlist('quantidade')
        itens = []
        try:
            for ref, q in zip(refs, qtds):
                tipo, iid = ref.split(':')
                q = int(q)
                if q <= 0 or tipo not in ('produto', 'servico'):
                    raise ValueError
                itens.append((tipo, int(iid), q))
        except ValueError:
            flash("Itens inválidos. Confira os itens e quantidades.", 'danger')
            return redirect(url_for('main.nova_venda'))

        try:
            desconto = round(float(request.form.get('desconto', '0').replace(',', '.') or 0), 2)
        except ValueError:
            flash("Desconto inválido.", 'danger')
            return redirect(url_for('main.nova_venda'))

        forma = request.form.get('forma_pagamento', 'Dinheiro')
        if forma not in db.FORMAS_PAGAMENTO:
            forma = 'Outro'

        ok, msg, venda_id = db.criar_venda(
            itens,
            request.form.get('cliente_nome', '').strip(),
            request.form.get('cliente_documento', '').strip(),
            forma, desconto,
            request.form.get('observacao', '').strip(),
        )
        if not ok:
            flash(msg, 'danger')
            return redirect(url_for('main.nova_venda'))
        flash(f"Venda #{venda_id:06d} registrada e nota emitida.", 'success')
        return redirect(url_for('main.nota_venda', id=venda_id))

    return render_template('vendas/nova.html', formas=db.FORMAS_PAGAMENTO)


@main.route('/api/itens-venda')
def api_itens_venda():
    """Busca de produtos (com estoque) e serviços ativos usada pela tela de venda."""
    termo = request.args.get('q', '').strip()
    return jsonify(db.buscar_itens_venda(termo))


@main.route('/vendas/<int:id>')
def detalhe_venda(id):
    venda, itens = db.get_venda(id)
    if not venda:
        flash("Venda não encontrada.", 'danger')
        return redirect(url_for('main.lista_vendas'))
    return render_template('vendas/detalhe.html', venda=venda, itens=itens)


@main.route('/vendas/<int:id>/nota')
def nota_venda(id):
    """
    Nota de venda pronta para imprimir / salvar em PDF.
    ?tipo=servico imprime uma nota só com os serviços da venda.
    """
    venda, itens = db.get_venda(id)
    if not venda:
        flash("Venda não encontrada.", 'danger')
        return redirect(url_for('main.lista_vendas'))

    servicos = [i for i in itens if i['servico_id'] or i['sku'].startswith('SERV-')]
    tem_servico = bool(servicos)
    so_servico = tem_servico and len(servicos) == len(itens)
    modo_servico = request.args.get('tipo') == 'servico' and tem_servico

    if modo_servico:
        itens = servicos
        # Venda só de serviços: valores completos (com desconto). Venda mista:
        # mostra apenas a soma dos serviços, sem ratear o desconto da venda.
        parcial = not so_servico
        subtotal = round(sum(i['subtotal'] for i in servicos), 2)
    else:
        parcial, subtotal = False, venda['subtotal']

    return render_template('vendas/nota.html', venda=venda, itens=itens,
                           empresa=db.get_configuracoes(), modo_servico=modo_servico,
                           parcial=parcial, subtotal_nota=subtotal,
                           tem_servico=tem_servico, so_servico=so_servico)


@main.route('/vendas/<int:id>/cancelar', methods=['POST'])
def cancelar_venda(id):
    ok, msg = db.cancelar_venda(id)
    flash(msg, 'success' if ok else 'danger')
    return redirect(url_for('main.detalhe_venda', id=id))


@main.route('/configuracoes', methods=['GET', 'POST'])
def configuracoes():
    """Dados da empresa que aparecem no topo da nota."""
    if request.method == 'POST':
        db.salvar_configuracoes({k: request.form.get(k, '').strip() for k in db.CONFIG_PADRAO})
        flash("Dados da empresa salvos.", 'success')
        return redirect(url_for('main.configuracoes'))
    return render_template('configuracoes.html', cfg=db.get_configuracoes())



# ============================================================
# SERVIÇOS
# ============================================================

def _ler_servico_form(form):
    """Valida o formulário de serviço. Retorna (dados, erros)."""
    nome = form.get('nome', '').strip()
    descricao = form.get('descricao', '').strip()
    ativo = 1 if form.get('ativo') else 0
    erros = []
    if not nome:
        erros.append("O nome do serviço é obrigatório.")
    try:
        preco = round(float(form.get('preco', '0').replace(',', '.')), 2)
        if preco < 0:
            erros.append("O preço não pode ser negativo.")
    except ValueError:
        preco = 0.0
        erros.append("Formato de preço inválido. Use números (ex: 80,00).")
    return (nome, descricao, preco, ativo), erros


def _dados_form_servico(origem):
    """Normaliza (form enviado, linha do banco ou vazio) num dict simples para o template."""
    d = dict(origem)
    preco = d.get('preco', '')
    if isinstance(preco, (int, float)):
        preco = f'{preco:.2f}'.replace('.', ',')
    return {'nome': d.get('nome') or '', 'descricao': d.get('descricao') or '',
            'preco': preco, 'ativo': bool(d.get('ativo'))}


@main.route('/servicos')
def lista_servicos():
    busca = request.args.get('q', '').strip()
    pagina = max(request.args.get('pagina', 1, type=int), 1)
    por_pagina = 10
    servicos, total = db.listar_servicos(busca=busca, pagina=pagina, por_pagina=por_pagina)
    total_paginas = math.ceil(total / por_pagina) if total > 0 else 1
    return render_template('servicos/lista.html', servicos=servicos, busca=busca,
                           pagina=pagina, total_paginas=total_paginas, total=total)


@main.route('/servicos/adicionar', methods=['GET', 'POST'])
def adicionar_servico():
    if request.method == 'POST':
        (nome, descricao, preco, ativo), erros = _ler_servico_form(request.form)
        if erros:
            for e in erros:
                flash(e, 'danger')
            return render_template('servicos/form.html', servico=None,
                                   form_data=_dados_form_servico(request.form.to_dict()))
        db.criar_servico(nome, descricao, preco, ativo)
        flash(f"Serviço '{nome}' cadastrado com sucesso!", 'success')
        return redirect(url_for('main.lista_servicos'))
    return render_template('servicos/form.html', servico=None, form_data=_dados_form_servico({'ativo': 1}))


@main.route('/servicos/editar/<int:id>', methods=['GET', 'POST'])
def editar_servico(id):
    servico = db.get_servico(id)
    if not servico:
        flash("Serviço não encontrado.", 'danger')
        return redirect(url_for('main.lista_servicos'))
    if request.method == 'POST':
        (nome, descricao, preco, ativo), erros = _ler_servico_form(request.form)
        if erros:
            for e in erros:
                flash(e, 'danger')
            return render_template('servicos/form.html', servico=servico,
                                   form_data=_dados_form_servico(request.form.to_dict()))
        db.atualizar_servico(id, nome, descricao, preco, ativo)
        flash(f"Serviço '{nome}' atualizado com sucesso!", 'success')
        return redirect(url_for('main.lista_servicos'))
    return render_template('servicos/form.html', servico=servico,
                           form_data=_dados_form_servico(servico))


@main.route('/servicos/deletar/<int:id>', methods=['POST'])
def deletar_servico(id):
    servico = db.get_servico(id)
    if servico:
        db.deletar_servico(id)
        flash(f"Serviço '{servico['nome']}' excluído. As notas já emitidas não mudam.", 'success')
    else:
        flash("Serviço não encontrado.", 'danger')
    return redirect(url_for('main.lista_servicos'))
