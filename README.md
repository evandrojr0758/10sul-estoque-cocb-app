# Restaurar o Estoque Socorro na Streamlit

## Aplicativo

- Repositório: `evandrojr0758/10sul-estoque-cocb-dados`
- Branch: `restauracao-estoque-cocb-20261210`
- Arquivo principal: `app.py`
- Dados persistentes: `main:dados/estoque_cocb.json`

A branch de restauração contém o aplicativo. A base e os fluxos automáticos existentes continuam na branch `main`.

## Secrets necessários no painel da Streamlit

Configure os quatro valores em **App settings → Secrets** antes de liberar o app:

```toml
GITHUB_REPO = "evandrojr0758/10sul-estoque-cocb-dados"
GITHUB_DATA_BRANCH = "main"
APP_PASSWORD = "defina-uma-senha-e-compartilhe-com-a-equipe"
GITHUB_TOKEN = "token-fine-grained-com-conteudo-read-write"
```

O token do GitHub precisa ter acesso somente ao repositório `10sul-estoque-cocb-dados` e permissão **Contents: Read and write**. Não envie esse token por mensagem; cole-o apenas no campo **Secrets** da Streamlit.

Sem `APP_PASSWORD`, o app não mostra os dados. Sem `GITHUB_TOKEN`, fica somente em modo de consulta e não grava alterações.

## Criar a publicação

Na Streamlit Community Cloud, escolha **Create app** e conecte:
- Repository: `evandrojr0758/10sul-estoque-cocb-dados`
- Branch: `restauracao-estoque-cocb-20261210`
- Main file path: `app.py`

Depois de publicar, configure os Secrets acima, confirme o acesso da equipe e teste o painel, uma movimentação e a exportação. O app escreve os dados na branch `main`, preservando o arquivo de dados como fonte persistente.
