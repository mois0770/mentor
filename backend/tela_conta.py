"""Tela de entrada (2026-11-08): criar conta, entrar, confirmar o e-mail com
o código e criar senha nova. Cópia em App_02/parceiro/tela_conta.py; os
textos (chaves iguais nos dois apps) ficam no textos.py de cada app."""

import re

import streamlit as st
import streamlit.components.v1 as components

from backend.aceite import NOVAS_CONTAS_ABERTAS
from backend.conta import (
    SENHA_MINIMA,
    ContaIndisponivel,
    ErroConta,
    confirmar,
    criar,
    entrar,
    excluir,
    pedir_nova_senha,
    plano,
    reenviar_codigo,
    trocar_senha,
)


URL_SITE = "https://gpsdamente.com.br"


def botao_site(T, direita: bool = False) -> None:
    """Botão para a página inicial do site, na mesma aba. No Streamlit Cloud o app roda
    num iframe que não pode trocar a página inteira (target="_top" não fazia nada, e abas
    novas se acumulavam a cada clique). Mas o iframe tem o mesmo endereço da página de
    fora, então o botão (um componente com script) cria o link na página de fora e clica
    nele de lá. Se não conseguir, abre o site em outra aba."""
    alinhamento = "right" if direita else "left"
    components.html(
        f"""<div style="text-align:{alinhamento}; font-family:'Source Sans Pro',sans-serif;">
<a id="site" href="{URL_SITE}" target="_blank" style="display:inline-block; padding:.3rem .85rem;
 border:1px solid #B8860B; border-radius:999px; text-decoration:none; color:#1F3A5F;
 font-weight:600; font-size:14px; white-space:nowrap;">{T("voltar_site")}</a></div>
<script>
document.getElementById("site").addEventListener("click", function (e) {{
  try {{
    const fora = window.top.document;
    const link = fora.createElement("a");
    link.href = "{URL_SITE}";
    fora.body.appendChild(link);
    link.click();
    e.preventDefault();
  }} catch (erro) {{}}
}});
</script>""",
        width=180, height=40)


TOPO_CSS = """<style>
/* Menos espaço em branco no alto da página e da coluna da esquerda. */
.stMainBlockContainer { padding-top: 4.1rem; }  /* a barra do Streamlit (Share) tem 3,75rem */
[data-testid="stSidebarHeader"] { height: 2.5rem; padding-top: .5rem; padding-bottom: 0; }
[data-testid="stSidebarContent"], [data-testid="stSidebarUserContent"] { padding-top: 0; }
/* Os blocos que só trazem <style> não ocupam lugar (o estilo continua valendo). */
.stElementContainer:has(style):not(:has(p, h1, h2, h3, li, img, button, a)) { display: none; }
</style>"""


MARCA_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600;700&display=swap');
/* Faixa do nome, como o topo do site: azul, borda dourada embaixo, letra creme. */
.marca-app { display: flex; align-items: center; gap: .7rem; background: #1F3A5F;
             border-bottom: 5px solid #B8860B; border-radius: 12px; padding: .45rem 1.1rem; }
.marca-app svg { width: 42px; height: 42px; flex: none; }
.marca-app span { font-family: "Source Serif 4", Georgia, serif; color: #F7EFD9;
                  font-size: 2.2rem; font-weight: 700; letter-spacing: .03em; line-height: 1.15; }
</style>"""

BUSSOLA_SVG = """<svg viewBox="0 0 64 64" aria-hidden="true">
<circle cx="32" cy="32" r="29" fill="none" stroke="#B8860B" stroke-width="3"/>
<polygon points="32,7 39,32 32,57 25,32" fill="#F7EFD9"/>
<polygon points="32,7 39,32 25,32" fill="#B8860B"/>
<circle cx="32" cy="32" r="3" fill="#1F3A5F"/></svg>"""


def topo(T, seletor_lingua, nome: str | None = None) -> None:
    """No alto, à direita: botão da página inicial do site ao lado da língua, com
    larguras fixas (com colunas, o botão era cortado e encostava na língua).
    Com `nome`, a faixa do nome (como o topo do site) ocupa o resto da mesma
    linha, à esquerda — sem uma linha só para os botões acima do título."""
    st.markdown(TOPO_CSS, unsafe_allow_html=True)
    if nome:
        st.markdown(MARCA_CSS, unsafe_allow_html=True)
    with st.container(key="topo", horizontal=True, horizontal_alignment="right",
                      vertical_alignment="center", gap="small"):
        if nome:
            st.markdown(f'<div class="marca-app">{BUSSOLA_SVG}<span>{nome}</span></div>',
                        unsafe_allow_html=True, width="stretch")
        botao_site(T, direita=True)
        seletor_lingua()

def _erro(T, e: Exception) -> None:
    if isinstance(e, ContaIndisponivel):
        st.error(T("conta_indisponivel"))
        return
    st.error({"credenciais": T("login_errado"),
              "codigo_invalido": T("codigo_invalido"),
              "senha_fraca": T("senha_curta").format(SENHA_MINIMA),
              "email_invalido": T("email_invalido"),
              "muitos_envios": T("muitos_envios")}.get(e.codigo, T("conta_erro")))


def _ir(etapa: str | None, email: str | None = None) -> None:
    st.session_state["conta_etapa"] = etapa
    if email is not None:
        st.session_state["conta_email"] = email.strip().lower()
    st.rerun()


def _dentro(conta: dict) -> dict:
    st.session_state.pop("conta_etapa", None)
    return {"id": conta["id"], "email": conta["email"], "plano": plano(conta["id"], conta["email"])}


# Formato básico: algo@algo.dominio, sem espaços.
_EMAIL_VALIDO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def tela(T, legado) -> dict | None:
    """Mostra a etapa em que a pessoa está e devolve {"id", "email", "plano"}
    quando ela entra (None enquanto não entrou). `legado(usuario, senha)`
    confere as contas antigas, por nome de usuário (sem "@"), e devolve o
    plano delas ou None."""
    etapa = st.session_state.get("conta_etapa")
    email = st.session_state.get("conta_email", "")

    if etapa == "codigo":
        st.subheader(T("codigo_titulo"))
        st.markdown(T("codigo_enviado").format(email))
        # Em destaque (antes era legenda miúda embaixo): quem já tem conta e usa
        # "Criar conta" fica esperando um código que o Supabase não envia (11/11/2026).
        st.info(T("codigo_ja_tem_conta"))
        with st.form("conta_codigo"):
            codigo = st.text_input(T("codigo"), max_chars=10)
            if st.form_submit_button(T("codigo_confirmar"), type="primary"):
                try:
                    return _dentro(confirmar(email, codigo))
                except (ErroConta, ContaIndisponivel) as e:
                    _erro(T, e)
        reenviar, voltar = st.columns(2)
        if reenviar.button(T("codigo_reenviar"), use_container_width=True):
            try:
                reenviar_codigo(email)
                st.success(T("codigo_reenviado"))
            except (ErroConta, ContaIndisponivel) as e:
                _erro(T, e)
        if voltar.button(T("voltar"), use_container_width=True):
            _ir(None)
        return None

    if etapa == "esqueci":
        st.subheader(T("esqueci_titulo"))
        st.markdown(T("esqueci_intro"))
        with st.form("conta_esqueci"):
            email_digitado = st.text_input(T("email"), value=email)
            if st.form_submit_button(T("enviar_codigo"), type="primary"):
                try:
                    pedir_nova_senha(email_digitado)
                    _ir("nova_senha", email_digitado)
                except (ErroConta, ContaIndisponivel) as e:
                    _erro(T, e)
        if st.button(T("voltar")):
            _ir(None)
        return None

    if etapa == "nova_senha":
        st.subheader(T("esqueci_titulo"))
        st.markdown(T("esqueci_enviado").format(email))
        with st.form("conta_nova_senha"):
            codigo = st.text_input(T("codigo"), max_chars=10)
            senha = st.text_input(T("senha_nova").format(SENHA_MINIMA), type="password")
            repetida = st.text_input(T("confirmar_senha"), type="password")
            if st.form_submit_button(T("salvar_senha"), type="primary"):
                if senha != repetida:
                    st.error(T("senhas_diferentes"))
                else:
                    try:
                        return _dentro(trocar_senha(email, codigo, senha))
                    except (ErroConta, ContaIndisponivel) as e:
                        _erro(T, e)
        reenviar, voltar = st.columns(2)
        if reenviar.button(T("codigo_reenviar"), use_container_width=True):
            try:
                pedir_nova_senha(email)
                st.success(T("codigo_reenviado"))
            except (ErroConta, ContaIndisponivel) as e:
                _erro(T, e)
        if voltar.button(T("voltar"), use_container_width=True):
            _ir(None)
        return None

    aba_criar, aba_entrar = st.tabs([T("aba_criar"), T("aba_entrar")])
    with aba_entrar:
        with st.form("conta_entrar"):
            usuario = st.text_input(T("email")).strip()
            senha = st.text_input(T("senha"), type="password")
            if st.form_submit_button(T("entrar"), type="primary"):
                if "@" not in usuario:
                    plano_antigo = legado(usuario, senha) if usuario and senha else None
                    if plano_antigo:
                        return {"id": usuario, "email": "", "plano": plano_antigo}
                    st.error(T("login_errado"))
                else:
                    try:
                        return _dentro(entrar(usuario, senha))
                    except ErroConta as e:
                        if e.codigo != "nao_confirmado":
                            _erro(T, e)
                        else:
                            # Criou a conta e não confirmou: manda outro código.
                            try:
                                reenviar_codigo(usuario)
                            except (ErroConta, ContaIndisponivel):
                                pass
                            _ir("codigo", usuario)
                    except ContaIndisponivel as e:
                        _erro(T, e)
        if st.button(T("esqueci")):
            _ir("esqueci", "")
    with aba_criar:
        if not NOVAS_CONTAS_ABERTAS:
            st.info(T("cadastro_pausado"))
            return None
        st.caption(T("criar_legenda"))
        with st.form("conta_criar"):
            email_novo = st.text_input(T("email")).strip()
            email_repetido = st.text_input(T("confirmar_email")).strip()
            senha = st.text_input(T("nova_senha").format(SENHA_MINIMA), type="password")
            repetida = st.text_input(T("confirmar_senha"), type="password")
            if st.form_submit_button(T("criar_botao"), type="primary"):
                if not email_novo or not senha:
                    st.error(T("preencha"))
                elif not _EMAIL_VALIDO.match(email_novo):
                    st.error(T("email_invalido"))
                elif email_novo.lower() != email_repetido.lower():
                    # Digitar duas vezes evita o e-mail com letra trocada, que
                    # o provedor recusa e o código nunca chega (11/11/2026).
                    st.error(T("emails_diferentes"))
                elif senha != repetida:
                    st.error(T("senhas_diferentes"))
                else:
                    try:
                        criar(email_novo, senha)
                        _ir("codigo", email_novo)
                    except (ErroConta, ContaIndisponivel) as e:
                        _erro(T, e)
    return None


def revogar(T, conta_id: str) -> None:
    """"Revogar consentimento e excluir conta" (2026-11-16), sempre à mão:
    a revogação tem de ser tão fácil quanto o aceite (LGPD art. 8º § 5º).
    Pede uma confirmação; depois de excluir, volta para a tela de entrada,
    mantendo só a língua."""
    with st.expander(T("revogar_titulo")):
        st.markdown(T("revogar_texto"))
        confirma = st.checkbox(T("revogar_confirmar"), key="revogar_confirmar")
        if st.button(T("revogar_botao"), key="revogar_botao", disabled=not confirma):
            try:
                excluir(conta_id)
            except ContaIndisponivel:
                st.error(T("conta_indisponivel"))
                return
            lingua = st.session_state.get("lingua")
            st.session_state.clear()
            if lingua:
                st.session_state["lingua"] = lingua
            st.session_state["conta_excluida"] = True
            st.rerun()
