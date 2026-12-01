# SistEstoque

Controle de estoque e vendas local (Flask + SQLite). Funciona em um único computador.

## Vendas e notas
- **Nova Venda**: busque produtos, defina quantidades, cliente, pagamento e desconto. Ao finalizar, o estoque é baixado e a nota é emitida (numeração sequencial).
- **Vendas e Notas**: histórico com filtro por nº da nota, cliente, período e status, com total faturado e ticket médio. Cada venda pode ser reimpressa (ou salva em PDF pelo botão Imprimir).
- **Serviços**: cadastro de serviços (nome, descrição, preço, ativo/inativo). Eles aparecem na busca da Nova Venda junto com os produtos, sem controle de estoque, e saem na nota como itens normais.
- **Cancelar venda**: marca a nota como cancelada e devolve os itens ao estoque.
- **Empresa**: nome, CNPJ, endereço e telefone que aparecem no topo da nota.
- A nota é um **comprovante interno, sem valor fiscal**. NF-e/NFC-e exige certificado digital e integração com a SEFAZ (normalmente via emissor/API de terceiros) e não está incluída.
- Bancos já existentes são atualizados automaticamente ao abrir o programa; os produtos atuais são mantidos.

## Gerar o programa (uma vez, ou a cada atualização do código)
Requer Python 3.10+ instalado no Windows (marque "Add Python to PATH").
Dê dois cliques em `build.bat`. Ao final, o programa estará em `dist\SistEstoque.exe`.

## Uso diário
Entregue apenas o `SistEstoque.exe` ao usuário. Ao abrir, uma janela preta
aparece (é o servidor) e o navegador abre em http://127.0.0.1:5000.
Para encerrar, feche a janela preta. Pode-se criar um atalho na Área de Trabalho.

## Onde ficam os dados
`%APPDATA%\SistEstoque` (cole na barra do Explorer):
- `estoque.db` — o banco com todos os produtos
- `backups\` — cópia automática diária (guarda as últimas 14)
- `secret.key` — chave interna (não apague, nem compartilhe)

**Faça cópia da pasta `backups` para um pendrive/nuvem de vez em quando.**
Atualizar o programa não apaga os dados: basta substituir o `.exe`.

## Desenvolvimento
    pip install -r requirements.txt
    python run.py      (uso normal)
    python app.py      (modo debug, só para desenvolver)
Em desenvolvimento o banco é o `estoque.db` da própria pasta do projeto.
