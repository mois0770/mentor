"""Vigia diário (2026-11-09): confere se o site e os dois apps estão no ar.
Roda no GitHub Actions (.github/workflows/vigia.yml); se algo falhar, o job
falha e o GitHub manda e-mail ao dono do repositório.

Também mantém acordados os serviços grátis que dormem sem uso: abre os dois
apps (o Streamlit Cloud hiberna app parado) e consulta o Supabase (projeto
grátis é pausado depois de 7 dias sem atividade). Com OPENROUTER_API_KEY,
avisa quando o crédito da OpenRouter estiver acabando.

2026-11-13: confere também a chave de cada app (OPENROUTER_KEY_MENTOR e
OPENROUTER_KEY_PARCEIRO, as mesmas dos Secrets do Streamlit): falha se a chave
foi apagada (a OpenRouter responde 401 "User not found") ou se o limite de
gasto da própria chave está acabando. O limite é por chave: quando acaba, o
app para de responder mesmo com crédito na conta.

    python vigia/vigia.py
"""
import os
import sys

import requests
from playwright.sync_api import sync_playwright

SITE = "https://bussoladamente.com.br"
APPS = {
    "Mentor": ("https://mentor-mashpia.streamlit.app", "Criar conta grátis"),
    "Parceiro": ("https://parceiro-teste.streamlit.app", "Criar conta grátis"),
}
CREDITO_MINIMO_USD = 5
# Limite de gasto de cada chave: avisa quando restar menos que isto.
LIMITE_CHAVE_MINIMO_USD = 3
CHAVES_DOS_APPS = {"Mentor": "OPENROUTER_KEY_MENTOR", "Parceiro": "OPENROUTER_KEY_PARCEIRO"}
# Sinais de que o app abriu com erro em vez da tela de entrada.
SINAIS_DE_ERRO = ("Traceback", "Error:", "Oh no.", "Error running app")

problemas: list[str] = []


def checar(nome: str, ok: bool, detalhe: str = "") -> None:
    print(("OK    " if ok else "FALHA ") + nome + (f" — {detalhe}" if detalhe else ""))
    if not ok:
        problemas.append(nome)


def site() -> None:
    for pagina, texto in [("/", "Bússola da Mente"), ("/termos.html", "Termos de Uso"),
                          ("/privacidade.html", "Política de Privacidade")]:
        try:
            r = requests.get(SITE + pagina, timeout=30)
            checar(f"site {pagina}", r.status_code == 200 and texto in r.text, f"HTTP {r.status_code}")
        except requests.RequestException as e:
            checar(f"site {pagina}", False, type(e).__name__)


def _texto_da_pagina(pagina) -> str:
    """O app roda num iframe dentro da página do Streamlit Cloud."""
    partes = []
    for quadro in pagina.frames:
        try:
            partes.append(quadro.locator("body").inner_text(timeout=2000))
        except Exception:
            pass
    return "\n".join(partes)


def apps() -> None:
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        for nome, (url, esperado) in APPS.items():
            pagina = navegador.new_page()
            texto = ""
            try:
                pagina.goto(url, timeout=120_000)
                # Até 6 min: app hibernado precisa de um clique e de tempo para subir.
                for _ in range(72):
                    pagina.wait_for_timeout(5000)
                    texto = _texto_da_pagina(pagina)
                    if esperado in texto or any(s in texto for s in SINAIS_DE_ERRO):
                        break
                    acordar = pagina.get_by_role("button", name="Yes, get this app back up!")
                    if acordar.count():
                        print(f"      {nome} estava hibernado; acordando")
                        acordar.first.click()
            except Exception as e:
                texto += f"\n{type(e).__name__}: {e}"
            erro = next((s for s in SINAIS_DE_ERRO if s in texto), "")
            checar(f"app {nome}", esperado in texto and not erro,
                   erro and f"tela de erro ({erro})" or ("" if esperado in texto else "tela de entrada não apareceu"))
            pagina.close()
        navegador.close()


def supabase() -> None:
    url, chave = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_KEY")
    if not (url and chave):
        print("--    Supabase não conferido (faltam SUPABASE_URL e SUPABASE_SERVICE_KEY nos Secrets do GitHub)")
        return
    url = url.strip().rstrip("/").removesuffix("/rest/v1")
    cabecalho = {"apikey": chave, "Authorization": f"Bearer {chave}"}
    try:
        r = requests.get(f"{url}/rest/v1/uso_diario", params={"select": "data", "limit": 1},
                         headers=cabecalho, timeout=30)
        checar("Supabase (tabelas)", r.status_code == 200, f"HTTP {r.status_code}")
        r = requests.get(f"{url}/auth/v1/health", headers=cabecalho, timeout=30)
        checar("Supabase (contas)", r.status_code == 200, f"HTTP {r.status_code}")
    except requests.RequestException as e:
        checar("Supabase", False, type(e).__name__)


def openrouter() -> None:
    chave = os.environ.get("OPENROUTER_API_KEY")
    if not chave:
        print("--    OpenRouter não conferida (falta OPENROUTER_API_KEY nos Secrets do GitHub)")
        return
    try:
        r = requests.get("https://openrouter.ai/api/v1/credits",
                         headers={"Authorization": f"Bearer {chave}"}, timeout=30)
        if r.status_code != 200:
            checar("OpenRouter (chave)", False, f"HTTP {r.status_code}")
            return
        dados = r.json()["data"]
        saldo = dados["total_credits"] - dados["total_usage"]
        checar("OpenRouter (crédito)", saldo >= CREDITO_MINIMO_USD, f"saldo US$ {saldo:.2f}")
    except (requests.RequestException, KeyError, ValueError) as e:
        checar("OpenRouter", False, type(e).__name__)


def chaves_dos_apps() -> None:
    for app, variavel in CHAVES_DOS_APPS.items():
        chave = (os.environ.get(variavel) or "").strip()
        nome = f"OpenRouter (chave do {app})"
        if not chave:
            print(f"--    {nome} não conferida (falta {variavel} nos Secrets do GitHub)")
            continue
        try:
            r = requests.get("https://openrouter.ai/api/v1/key",
                             headers={"Authorization": f"Bearer {chave}"}, timeout=30)
            if r.status_code == 401:
                checar(nome, False, "chave apagada ou inválida (HTTP 401): o app não responde")
                continue
            if r.status_code != 200:
                checar(nome, False, f"HTTP {r.status_code}")
                continue
            dados = r.json()["data"]
            if dados.get("limit") is None:
                checar(nome, True, f"válida, sem limite próprio; gasto US$ {dados.get('usage', 0):.2f}")
                continue
            resta = dados.get("limit_remaining") or 0
            checar(nome, resta >= LIMITE_CHAVE_MINIMO_USD,
                   f"limite US$ {dados['limit']:.2f}, resta US$ {resta:.2f}"
                   + ("" if resta >= LIMITE_CHAVE_MINIMO_USD else
                      " — aumente o limite da chave na OpenRouter antes que o app pare"))
        except (requests.RequestException, KeyError, ValueError, TypeError) as e:
            checar(nome, False, type(e).__name__)


if __name__ == "__main__":
    site()
    supabase()
    openrouter()
    chaves_dos_apps()
    apps()
    if problemas:
        print("\nPROBLEMAS: " + ", ".join(problemas))
        sys.exit(1)
    print("\nTudo no ar.")
