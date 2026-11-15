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

2026-11-13: resumo de uso (resumo_de_uso), para saber o ritmo antes e depois do
lançamento: pessoas ativas e consultas por app (tabela uso), contas e e-mails
de conta (Supabase Auth), gasto (uso_diario e chave de cada app) e tamanho do
banco, comparados aos limites dos planos grátis. Passou de ALERTA_FRACAO do
limite, o job falha (e-mail do GitHub) para dar tempo de mudar de plano. O
resumo aparece na página da execução (GITHUB_STEP_SUMMARY); com RESEND_API_KEY
e RESUMO_PARA, vai também por e-mail às segundas e nas execuções à mão. Só
números: nenhum e-mail ou texto de usuário sai daqui.

    python vigia/vigia.py
"""
import os
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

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

# Limites dos planos grátis (conferir de tempos em tempos; mudam). Ao passar para o
# Resend Pro (50.000/mês, sem limite diário), trocar os dois do Resend.
LIMITES_GRATIS = {
    "Supabase: pessoas ativas no mês (MAU)": 50_000,
    "Supabase: tamanho do banco (MB)": 500,
    "Resend: e-mails nas últimas 24 h": 100,
    "Resend: e-mails nos últimos 30 dias": 3_000,
}
ALERTA_FRACAO = 0.7
FUSO = ZoneInfo("America/Sao_Paulo")
NOMES_DOS_APPS = {"mentor": "Mentor", "parceiro": "Parceiro"}

problemas: list[str] = []
resumo: list[str] = []   # linhas em Markdown
gastos_das_chaves: list[str] = []  # entram no resumo, depois do título


def _supabase_base() -> tuple[str, dict] | None:
    url, chave = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_KEY")
    if not (url and chave):
        return None
    chave = chave.strip()
    return url.strip().rstrip("/").removesuffix("/rest/v1"), {"apikey": chave, "Authorization": f"Bearer {chave}"}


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
            if dados.get("usage_weekly") is not None:
                gastos_das_chaves.append(f"- Gasto da chave do {app}: US$ {dados.get('usage_daily') or 0:.2f} hoje (UTC), "
                              f"US$ {dados['usage_weekly']:.2f} na semana, "
                              f"US$ {dados.get('usage_monthly') or 0:.2f} no mês")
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


def _paginas(url: str, cabecalho: dict, params: dict, tamanho: int = 1000) -> list[dict]:
    """Todas as linhas de uma tabela pelo PostgREST (o Supabase limita a 1000 por pedido)."""
    linhas, inicio = [], 0
    while True:
        r = requests.get(url, headers=cabecalho, params={**params, "limit": tamanho, "offset": inicio}, timeout=30)
        r.raise_for_status()
        lote = r.json()
        linhas += lote
        if len(lote) < tamanho:
            return linhas
        inicio += tamanho


def _contas(base: str, cabecalho: dict) -> list[dict]:
    contas, pagina = [], 1
    while True:
        r = requests.get(f"{base}/auth/v1/admin/users", headers=cabecalho,
                         params={"page": pagina, "per_page": 1000}, timeout=30)
        r.raise_for_status()
        lote = r.json().get("users", [])
        contas += lote
        if len(lote) < 1000:
            return contas
        pagina += 1


def _data_hora(texto: str | None) -> datetime | None:
    if not texto:
        return None
    return datetime.fromisoformat(texto.replace("Z", "+00:00"))


def _comparar_limite(nome: str, valor: float) -> str:
    limite = LIMITES_GRATIS[nome]
    fracao = valor / limite
    if fracao >= ALERTA_FRACAO:
        checar(nome, False, f"{valor:,.0f} de {limite:,} ({fracao:.0%}) — hora de mudar de plano")
    numero = lambda x: f"{x:,.0f}".replace(",", ".")
    return f"| {nome} | {numero(valor)} | {numero(limite)} | {fracao:.1%}{' ⚠️' if fracao >= ALERTA_FRACAO else ''} |"


def resumo_de_uso() -> None:
    destino = _supabase_base()
    if not destino:
        print("--    Resumo de uso não feito (faltam SUPABASE_URL e SUPABASE_SERVICE_KEY)")
        return
    base, cabecalho = destino
    hoje = datetime.now(FUSO).date()
    agora = datetime.now(timezone.utc)
    try:
        uso = _paginas(f"{base}/rest/v1/uso", cabecalho, {
            "select": "app,usuario_id,data,nivel,quantidade",
            "data": f"gte.{(hoje - timedelta(days=29)).isoformat()}"})
        contas = _contas(base, cabecalho)
        custos = _paginas(f"{base}/rest/v1/uso_diario", cabecalho, {
            "select": "data,custo_acumulado_usd", "data": f"gte.{(hoje - timedelta(days=29)).isoformat()}"})
    except (requests.RequestException, ValueError) as e:
        checar("Resumo de uso", False, type(e).__name__)
        return

    resumo.append(f"## Resumo de uso — {hoje.strftime('%d/%m/%Y')}")
    resumo.append("")
    resumo.append("| App | Ativos ontem | Ativos 7 dias | Ativos 30 dias | Consultas ontem | Consultas 7 dias | Consultas 30 dias |")
    resumo.append("|---|---:|---:|---:|---:|---:|---:|")
    ontem = hoje - timedelta(days=1)
    for app, nome in NOMES_DOS_APPS.items():
        # Mentor: nível 1-3 = respostas. Parceiro: nível 0 = mensagens (nível 1 conta conversas).
        linhas = [l for l in uso if l["app"] == app and (app == "mentor" or int(l["nivel"]) == 0)]

        def janela(dias: int, desde_ontem: bool = False):
            inicio = ontem if desde_ontem else hoje - timedelta(days=dias - 1)
            fim = ontem if desde_ontem else hoje
            sel = [l for l in linhas if inicio <= date.fromisoformat(l["data"]) <= fim]
            return len({l["usuario_id"] for l in sel}), sum(int(l["quantidade"]) for l in sel)

        a1, c1 = janela(1, desde_ontem=True)
        a7, c7 = janela(7)
        a30, c30 = janela(30)
        resumo.append(f"| {nome} | {a1} | {a7} | {a30} | {c1} | {c7} | {c30} |")
    resumo.append("")
    resumo.append("Consultas do Mentor = respostas; do Parceiro = mensagens. Janelas de 7 e 30 dias incluem hoje até as 7h.")

    def desde(dias: int, campo: str) -> int:
        return sum(1 for c in contas if (d := _data_hora(c.get(campo))) and d >= agora - timedelta(days=dias))

    novas_7, novas_30 = desde(7, "created_at"), desde(30, "created_at")
    entraram_30 = desde(30, "last_sign_in_at")
    # Cada conta guarda só o ÚLTIMO envio de cada tipo: é um piso, não a conta exata do Resend.
    tipos = ("confirmation_sent_at", "recovery_sent_at", "email_change_sent_at")
    emails_24h = sum(desde(1, t) for t in tipos)
    emails_30d = sum(desde(30, t) for t in tipos)
    gasto_30 = sum(float(c["custo_acumulado_usd"]) for c in custos)

    resumo.append("")
    resumo.append(f"- Contas: {len(contas)} no total; {novas_7} novas em 7 dias, {novas_30} em 30 dias")
    resumo.append(f"- Gasto do Mentor registrado no app (uso_diario): US$ {gasto_30:.2f} em 30 dias")
    resumo.extend(gastos_das_chaves)

    tamanho_mb = None
    try:
        r = requests.post(f"{base}/rest/v1/rpc/tamanho_do_banco", headers=cabecalho, json={}, timeout=30)
        if r.status_code == 200:
            tamanho_mb = int(r.json()) / 1_000_000
        else:
            print("--    Tamanho do banco não medido (rodar no Supabase a função tamanho_do_banco, "
                  "fim de supabase_tabelas.sql)")
    except (requests.RequestException, ValueError):
        pass

    resumo.append("")
    resumo.append("| Limite do plano grátis | Agora | Limite | Usado |")
    resumo.append("|---|---:|---:|---:|")
    resumo.append(_comparar_limite("Supabase: pessoas ativas no mês (MAU)", entraram_30))
    if tamanho_mb is not None:
        resumo.append(_comparar_limite("Supabase: tamanho do banco (MB)", tamanho_mb))
    resumo.append(_comparar_limite("Resend: e-mails nas últimas 24 h", emails_24h))
    resumo.append(_comparar_limite("Resend: e-mails nos últimos 30 dias", emails_30d))
    resumo.append("")
    resumo.append("E-mails = códigos de conta, recuperação de senha e troca de e-mail (piso: "
                  "cada conta guarda só o último envio de cada tipo). MAU = contas que entraram em 30 dias.")


def publicar_resumo() -> None:
    if not resumo:
        return
    texto = "\n".join(resumo)
    print("\n" + texto)
    if arquivo := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(arquivo, "a", encoding="utf-8") as f:
            f.write(texto + "\n")
    chave, para = os.environ.get("RESEND_API_KEY"), os.environ.get("RESUMO_PARA")
    a_mao = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
    if not (chave and para) or not (a_mao or datetime.now(FUSO).weekday() == 0):
        return
    situacao = ("Problemas: " + ", ".join(problemas)) if problemas else "Tudo no ar."
    corpo = texto.replace("⚠️", "(!)") + "\n\n" + situacao
    try:
        r = requests.post("https://api.resend.com/emails", timeout=30,
                          headers={"Authorization": f"Bearer {chave.strip()}"},
                          json={"from": "Vigia <contato@bussoladamente.com.br>", "to": [para.strip()],
                                "subject": f"Resumo de uso — {datetime.now(FUSO).strftime('%d/%m')}",
                                "text": corpo})
        checar("e-mail do resumo", r.status_code == 200, f"HTTP {r.status_code}")
    except requests.RequestException as e:
        checar("e-mail do resumo", False, type(e).__name__)


if __name__ == "__main__":
    site()
    supabase()
    openrouter()
    chaves_dos_apps()
    apps()
    resumo_de_uso()
    publicar_resumo()
    if problemas:
        print("\nPROBLEMAS: " + ", ".join(problemas))
        sys.exit(1)
    print("\nTudo no ar.")
