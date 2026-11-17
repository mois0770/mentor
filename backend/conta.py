"""Contas por e-mail e senha no Supabase Auth (2026-11-08) — a mesma conta
vale para o Mentor e o Parceiro, que usam o mesmo projeto Supabase. Este
arquivo tem uma cópia em App_02/parceiro/conta.py; o que mudar aqui, mudar lá.

Confirmação do cadastro e troca de senha por CÓDIGO enviado por e-mail (a
pessoa digita o código no app), e não por link: o link do Supabase volta com
a sessão depois do "#" do endereço, que o Streamlit não consegue ler.

No painel do Supabase (uma vez):
- Authentication > Sign In / Providers > Email: "Confirm email" ligado.
- Authentication > Emails > Templates: em "Confirm signup" e em "Reset
  password", pôr o código {{ .Token }} no texto do e-mail.
- Authentication > Emails > SMTP Settings: um serviço de envio (Resend,
  Brevo). O envio padrão do Supabase só manda e-mail para a equipe do projeto.

O id da conta (uuid do Supabase) é o usuario_id nas tabelas uso e aceites:
nada de e-mail nelas.
"""

import re

import requests

from config import get_supabase_config

SENHA_MINIMA = 8


class ContaIndisponivel(Exception):
    """Supabase fora do ar ou não configurado."""


class ErroConta(Exception):
    """Pedido recusado pelo Supabase. `codigo`: "credenciais",
    "nao_confirmado", "codigo_invalido", "senha_fraca", "email_invalido",
    "muitos_envios" ou "outro"."""

    def __init__(self, codigo: str):
        super().__init__(codigo)
        self.codigo = codigo


# O Supabase só responde depois que o SMTP (Gmail) aceita o e-mail, o que às
# vezes passa de 20 s.
ESPERA_ENVIO = 60


def _destino() -> tuple[str, dict]:
    config = get_supabase_config()
    if not config:
        raise ContaIndisponivel
    url, chave = config
    url = url.strip().rstrip("/").removesuffix("/rest/v1")
    return f"{url}/auth/v1", {"apikey": chave.strip(), "Content-Type": "application/json"}


def _traduzir_erro(resp: requests.Response) -> ErroConta:
    """Os códigos de erro do Supabase Auth (error_code; nas versões antigas,
    só a mensagem) viram os nossos."""
    try:
        dados = resp.json()
    except ValueError:
        dados = {}
    texto = " ".join(str(dados.get(k, "")) for k in ("error_code", "error", "msg", "error_description")).lower()
    if resp.status_code == 429 or "rate_limit" in texto:
        return ErroConta("muitos_envios")
    if "not_confirmed" in texto or "not confirmed" in texto:
        return ErroConta("nao_confirmado")
    if "invalid_credentials" in texto or "invalid login" in texto or "invalid_grant" in texto:
        return ErroConta("credenciais")
    if "otp_expired" in texto or "expired" in texto or "invalid token" in texto or "otp" in texto:
        return ErroConta("codigo_invalido")
    if "weak_password" in texto or "password" in texto:
        return ErroConta("senha_fraca")
    if "email_address_invalid" in texto or "validation_failed" in texto or "invalid format" in texto:
        return ErroConta("email_invalido")
    return ErroConta("outro")


def _pedir(metodo: str, caminho: str, corpo: dict, token: str | None = None, params: dict | None = None,
           espera: int = 15) -> dict:
    url, cabecalho = _destino()
    if token:
        cabecalho = {**cabecalho, "Authorization": f"Bearer {token}"}
    try:
        resp = requests.request(metodo, f"{url}/{caminho}", headers=cabecalho, json=corpo,
                                params=params, timeout=espera)
    except requests.RequestException as e:
        raise ContaIndisponivel from e
    if resp.status_code >= 500:
        raise ContaIndisponivel(resp.status_code)
    if resp.status_code >= 400:
        raise _traduzir_erro(resp)
    try:
        return resp.json()
    except ValueError:
        return {}


def _conta(sessao: dict) -> dict:
    usuario = sessao.get("user") or {}
    return {"id": usuario["id"], "email": usuario.get("email", ""),
            "token": sessao.get("access_token", "")}


def _email(email: str) -> str:
    return email.strip().lower()


def entrar(email: str, senha: str) -> dict:
    """{"id", "email", "token"} da conta. ErroConta("credenciais") ou
    ("nao_confirmado")."""
    return _conta(_pedir("POST", "token", {"email": _email(email), "password": senha},
                         params={"grant_type": "password"}))


def criar(email: str, senha: str) -> None:
    """Cria a conta e manda o código de confirmação. Se o e-mail já tiver
    conta confirmada, o Supabase responde igual e não manda nada (para não
    revelar quem tem conta)."""
    if len(senha) < SENHA_MINIMA:
        raise ErroConta("senha_fraca")
    _pedir("POST", "signup", {"email": _email(email), "password": senha}, espera=ESPERA_ENVIO)


def reenviar_codigo(email: str) -> None:
    _pedir("POST", "resend", {"type": "signup", "email": _email(email)}, espera=ESPERA_ENVIO)


def confirmar(email: str, codigo: str) -> dict:
    """Confere o código do cadastro e devolve a conta, já dentro."""
    return _conta(_pedir("POST", "verify", {"type": "signup", "email": _email(email),
                                            "token": codigo.strip()}))


def pedir_nova_senha(email: str) -> None:
    """Manda o código para trocar a senha (nada, se não houver conta)."""
    _pedir("POST", "recover", {"email": _email(email)}, espera=ESPERA_ENVIO)


def trocar_senha(email: str, codigo: str, nova_senha: str) -> dict:
    """Confere o código, grava a senha nova e devolve a conta, já dentro."""
    if len(nova_senha) < SENHA_MINIMA:
        raise ErroConta("senha_fraca")
    conta = _conta(_pedir("POST", "verify", {"type": "recovery", "email": _email(email),
                                             "token": codigo.strip()}))
    _pedir("PUT", "user", {"password": nova_senha}, token=conta["token"])
    return conta


def _testadores() -> set[str]:
    """E-mails dos testadores convidados (lista `testadores` nos Secrets)."""
    try:
        import streamlit as st
        return {e.strip().lower() for e in st.secrets.get("testadores", [])}
    except Exception:
        return set()


def plano(conta_id: str, email: str = "") -> str:
    """"livre" para os testadores convidados (lista `testadores` nos Secrets, sem limite
    de vezes); senão "teste". Com a Kiwify, o assinante virá da assinatura."""
    return "livre" if _email(email) in _testadores() else "teste"


_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def excluir(conta_id: str) -> None:
    """Revogar o consentimento e excluir a conta (2026-11-16; Política, seção 3,
    e LGPD art. 8º § 5º: revogação "gratuita e facilitada", no próprio app).
    Vale para os dois apps, porque a conta é a mesma. Apaga a contagem de uso
    e as consultas guardadas (dos dois apps) e a conta no Supabase Auth. O
    registro do aceite e do histórico de consentimento fica, para provar o
    consentimento (Política, seção 4). Contas antigas do Parceiro (nome nos
    Secrets, não uuid) não estão no Supabase Auth: só os dados são apagados."""
    if not conta_id:   # sem id, o filtro abaixo apagaria a tabela inteira
        raise ValueError("conta sem id")
    url_auth, cabecalho = _destino()
    cabecalho = {**cabecalho, "Authorization": f"Bearer {cabecalho['apikey']}"}
    rest = url_auth.removesuffix("/auth/v1") + "/rest/v1"
    try:
        for tabela in ("uso", "consultas"):
            resp = requests.delete(f"{rest}/{tabela}", headers=cabecalho, timeout=15,
                                   params={"usuario_id": f"eq.{conta_id}"})
            resp.raise_for_status()
        if _UUID.match(conta_id):
            resp = requests.delete(f"{url_auth}/admin/users/{conta_id}", headers=cabecalho, timeout=15)
            if resp.status_code != 404:   # 404: a conta já não existe
                resp.raise_for_status()
    except requests.RequestException as e:
        raise ContaIndisponivel from e
