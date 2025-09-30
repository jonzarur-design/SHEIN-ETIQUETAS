import io
import re
import time
from typing import List

import streamlit as st

# Backends
import fitz  # PyMuPDF
from pypdf import PdfReader, PdfWriter

st.set_page_config(page_title="Extractor de Etiquetas Shein", page_icon="📦")

st.title("📦 Extractor de Etiquetas Shein")
st.write("Sube tu PDF de Shein y obtén un PDF nuevo con **solo las hojas de etiqueta** (las que se pegan).")
st.caption("Funciona aunque por pedido haya 1, 2 o más páginas. Ajusta las palabras clave si cambia el layout.")

with st.expander("⚙️ Ajustes de detección (opcional)"):
    default_keep = [
        r"\\bPUDO\\b",
        r"\\bJNT-M0\\d\\b",
        r"\\bGSH[0-9A-Z]+\\b",
        r"\\bJMX[0-9]+\\b",
        r"\\bMX_MEX_SW_D\\b",
        r"\\bPESO\\b",
        r"\\bPIEZAS\\b",
    ]
    default_drop = [
        r"DECLARACI[ÓO]N DE CONTENIDO",
        r"CONTENIDO DEL PEDIDO",
        r"DETALLES DEL PEDIDO",
    ]

    keep_patterns = st.text_area(
        "Palabras/regex que indican **Etiqueta** (mantener):",
        value="\\n".join(default_keep),
        height=140,
    )
    drop_patterns = st.text_area(
        "Palabras/regex que indican **Contenido** (descartar):",
        value="\\n".join(default_drop),
        height=110,
    )
    exigir_min_hits = st.slider("Coincidencias mínimas para considerar **Etiqueta**", 1, 3, 1, 1)

uploaded = st.file_uploader("Arrastra y suelta tu PDF aquí", type=["pdf"])

def page_is_label(txt: str, keep_regexes: List[re.Pattern], drop_regexes: List[re.Pattern], min_hits: int) -> bool:
    for pat in drop_regexes:
        if pat.search(txt):
            return False
    hits = sum(1 for pat in keep_regexes if pat.search(txt))
    return hits >= min_hits

if uploaded is not None:
    st.info(f"Procesando archivo: **{uploaded.name}**")
    try:
        # Prepare regex lists
        keep_regexes = [re.compile(p, flags=re.IGNORECASE) for p in keep_patterns.splitlines() if p.strip()]
        drop_regexes = [re.compile(p, flags=re.IGNORECASE) for p in drop_patterns.splitlines() if p.strip()]

        # Read PDF into memory and open with both backends
        file_bytes = uploaded.read()
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        reader = PdfReader(io.BytesIO(file_bytes))
        writer = PdfWriter()

        kept = 0
        kept_indices = []
        total_pages = len(doc)

        prog = st.progress(0, "Analizando páginas...")
        for i, page in enumerate(doc):
            try:
                txt = page.get_text("text") or ""
            except Exception:
                txt = ""
            if page_is_label(txt, keep_regexes, drop_regexes, exigir_min_hits):
                writer.add_page(reader.pages[i])
                kept += 1
                kept_indices.append(i + 1)  # 1-based view for the user
            prog.progress(int((i + 1) / total_pages * 100), text=f"Analizando páginas... ({i+1}/{total_pages})")

        if kept == 0:
            st.error("No se detectaron páginas de **Etiqueta**. Ajusta las palabras clave en ⚙️ Ajustes e intenta de nuevo.")
        else:
            st.success(f"Listo ✅ Se conservaron **{kept}** páginas de etiqueta (de {total_pages}).")
            st.write("Páginas conservadas (1-based): ", kept_indices)

            # Save to in-memory buffer
            output = io.BytesIO()
            writer.write(output)
            output.seek(0)
            base = uploaded.name.rsplit(".", 1)[0]
            out_name = f"{base}_solo_etiquetas.pdf"
            st.download_button(
                "⬇️ Descargar PDF solo etiquetas",
                data=output,
                file_name=out_name,
                mime="application/pdf",
            )

            st.caption("Sugerencia: si alguna etiqueta no se detecta, sube a 2 el valor de 'Coincidencias mínimas' o agrega otra palabra clave.")
    except Exception as e:
        st.error(f"Ocurrió un error procesando el archivo: {e}")
        st.exception(e)
else:
    st.info("Sube un PDF para comenzar.")

st.markdown("---")
st.caption("Hecho con ❤️ para automatizar tus envíos de Shein — Ajusta los patrones según tus PDFs si cambia el layout.")
