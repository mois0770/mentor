"""Configuração compartilhada do projeto — chave da OpenRouter, caminhos de dados."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

_KEY_FILE = BASE_DIR / "Openrouter_Ket.txt"


def get_openrouter_key() -> str:
    if "OPENROUTER_API_KEY" in os.environ:
        return os.environ["OPENROUTER_API_KEY"]

    # No Streamlit Community Cloud não existe Openrouter_Ket.txt (fora do
    # repositório, coberto pelo .gitignore) — a chave é configurada no painel
    # "Secrets" da plataforma e chega aqui via st.secrets. Import feito dentro
    # da função para não obrigar scripts que não usam Streamlit (CLI,
    # backend/main.py) a ter o pacote carregado sem necessidade.
    try:
        import streamlit as st
        if "OPENROUTER_API_KEY" in st.secrets:
            return st.secrets["OPENROUTER_API_KEY"]
    except Exception:
        pass

    if _KEY_FILE.exists():
        return _KEY_FILE.read_text().strip()
    raise RuntimeError(
        f"Chave da OpenRouter não encontrada (nem em OPENROUTER_API_KEY, nem em st.secrets, "
        f"nem em {_KEY_FILE})."
    )


def get_supabase_config() -> tuple[str, str] | None:
    """Mesma cadeia de fallback de get_openrouter_key(). Retorna (url, chave
    service_role) ou None se não configurado — quem chama decide o que fazer
    (backend/limites.py cai de volta pro arquivo local nesse caso, pra não
    quebrar uso local/scripts sem exigir conta no Supabase). Projeto Supabase
    separado do Mashpia — mesma conta, projeto diferente."""
    url = os.environ.get("SUPABASE_URL")
    chave = os.environ.get("SUPABASE_SERVICE_KEY")
    if url and chave:
        return url, chave

    try:
        import streamlit as st
        if "SUPABASE_URL" in st.secrets and "SUPABASE_SERVICE_KEY" in st.secrets:
            return st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_SERVICE_KEY"]
    except Exception:
        pass

    _arquivo = BASE_DIR / "Supabase_Key.txt"
    if _arquivo.exists():
        linhas = _arquivo.read_text().strip().splitlines()
        if len(linhas) >= 2:
            return linhas[0].strip(), linhas[1].strip()

    return None


def get_sentry_dsn() -> str | None:
    """Mesmo padrão dos outros. DSN do projeto Sentry do Mentor (organização
    compartilhada com o Mashpia, projeto separado)."""
    dsn = os.environ.get("SENTRY_DSN")
    if dsn:
        return dsn

    try:
        import streamlit as st
        if "SENTRY_DSN" in st.secrets:
            return st.secrets["SENTRY_DSN"]
    except Exception:
        pass

    _arquivo = BASE_DIR / "Sentry_Dsn.txt"
    if _arquivo.exists():
        return _arquivo.read_text().strip()

    return None


OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Modelo de embedding multilíngue — ver seção 11.3 do documento de arquitetura.
# 15/11/2026: voyage-4-large no lugar do openai/text-embedding-3-large. Em 269 perguntas geradas de
# trechos sorteados, o documento certo ficou entre os 8 primeiros em 81% (antes 68%, mesmo com a
# tradução para o inglês), e dispensa a tradução: busca só com a pergunta original.
EMBEDDING_MODEL = "mongodb/voyage-4-large"

# Modelo de classificação/geração — "boa qualidade", a refinar conforme uso real.
LLM_MODEL = "anthropic/claude-sonnet-5"
# Só a resposta ao usuário (15/11/2026, decisão do autor após comparação de 8 perguntas):
# frases mais claras e curtas; ~38% mais caro por resposta (raciocina antes) e ~3 s mais lento.
# Classificação e reescrita da pergunta ficam no LLM_MODEL (tetos curtos de max_tokens).
LLM_MODEL_RESPOSTA = "anthropic/claude-sonnet-5.5"
