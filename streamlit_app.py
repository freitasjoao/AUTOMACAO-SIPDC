import os
import time

import streamlit as st

from captura_tela import run_lote


def _parse_ids(text: str) -> list[str]:
    if not text:
        return []
    # aceita vírgula, espaço e quebras de linha
    raw = text.replace("\r", "\n")
    parts: list[str] = []
    for chunk in raw.split(","):
        parts.extend(chunk.split())
    ids = [p.strip() for p in parts if p.strip()]

    # dedup preservando ordem
    seen: set[str] = set()
    unique: list[str] = []
    for v in ids:
        if v in seen:
            continue
        seen.add(v)
        unique.append(v)
    return unique


st.set_page_config(page_title="Automação SIPDC - Evidências", layout="wide")

st.title("Automação SIPDC - Coleta de Evidências")
st.caption("Interface web local (Streamlit). As credenciais ficam apenas na sua máquina.")

with st.sidebar:
    st.header("Configuração")
    usuario = st.text_input("Usuário SIPDC", value=os.getenv("SIPDC_USUARIO", ""))
    senha = st.text_input("Senha SIPDC", value="", type="password")
    valor_numero = st.text_input("Valor (campo numérico / idade)", value="30")

st.subheader("IDs")
col1, col2 = st.columns([2, 1])

with col1:
    ids_text = st.text_area(
        "Cole a lista de IDs (um por linha, ou separados por espaço/vírgula)",
        height=220,
        placeholder="230308894\n230308895\n230308896",
    )

with col2:
    st.write("Ou envie um arquivo .txt")
    uploaded = st.file_uploader("Arquivo de IDs (.txt)", type=["txt"])

ids: list[str] = []

if uploaded is not None:
    try:
        content = uploaded.getvalue().decode("utf-8", errors="replace")
    except Exception:
        content = uploaded.getvalue().decode(errors="replace")

    # remove comentários (# ...)
    lines = []
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        lines.append(line)
    ids = _parse_ids("\n".join(lines))
else:
    ids = _parse_ids(ids_text)

st.write(f"Total de IDs: {len(ids)}")

executar = st.button("Executar lote", type="primary")

if executar:
    if not usuario.strip():
        st.error("Informe o usuário SIPDC.")
        st.stop()
    if not senha.strip():
        st.error("Informe a senha SIPDC.")
        st.stop()
    if not valor_numero.strip():
        st.error("Informe o valor do campo numérico.")
        st.stop()
    if not ids:
        st.error("Informe pelo menos 1 ID (textarea ou arquivo).")
        st.stop()

    st.info("Executando... o Chrome vai abrir. Não feche a janela durante a execução.")

    # Streamlit não captura facilmente prints de funções longas sem redirecionar stdout.
    # Mantemos um status simples aqui.
    start = time.time()
    try:
        pasta_lote = run_lote(ids=ids, valor_numero=str(valor_numero), usuario=usuario, senha=senha)
    except Exception as e:
        st.exception(e)
        st.stop()

    elapsed = time.time() - start
    st.success(f"Concluído em {elapsed:.1f}s")
    st.write("Pasta do lote:")
    st.code(str(pasta_lote))

    # Dica para o usuário abrir a pasta rapidamente
    if os.name == "nt":
        if st.button("Abrir pasta do lote no Explorer"):
            try:
                os.startfile(str(pasta_lote))  # type: ignore[attr-defined]
            except Exception as e:
                st.warning(f"Não foi possível abrir automaticamente: {e}")
