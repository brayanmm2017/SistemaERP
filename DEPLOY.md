# Publicar a demonstração na web (Render)

1. Crie um repositório no GitHub e envie o conteúdo desta pasta (o `render.yaml` deve ficar na raiz).
2. No Render: **New → Blueprint** (ou **New → Web Service**), escolha o repositório.
   - Se usar Web Service manual: Build `pip install -r requirements.txt`,
     Start `gunicorn app:app --workers 1 --threads 4 --bind 0.0.0.0:$PORT`.
3. Variáveis de ambiente:
   - `APP_PASSWORD` = senha que você passa ao cliente (obrigatório para não ficar aberto na internet)
   - `DEMO_SEED` = `1` (carrega produtos/serviços de exemplo quando o banco está vazio)
   - `HOST` = `0.0.0.0`
   - `SECRET_KEY` = qualquer texto longo e aleatório
   - `PYTHON_VERSION` = `3.12.7`
4. Envie ao cliente o link `https://NOME.onrender.com` e a senha.

## Atenção
- No plano gratuito do Render o disco é temporário: ao reiniciar/dormir, os dados de teste voltam
  ao estado inicial (produtos de exemplo). Para manter os dados, use um Disk pago e defina `DATA_DIR`.
- O plano gratuito "dorme" após alguns minutos sem uso; o primeiro acesso demora ~50 s.
- Só 1 worker do gunicorn (SQLite não é feito para vários processos escrevendo).

## Instalação local depois dos testes
Nada muda: `build.bat` continua gerando o `SistEstoque.exe`. Sem as variáveis acima,
o programa roda só no PC (127.0.0.1), sem senha e com dados em `%APPDATA%\SistEstoque`.
