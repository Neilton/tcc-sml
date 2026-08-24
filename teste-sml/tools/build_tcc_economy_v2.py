from pathlib import Path
from shutil import copy2
from zipfile import ZIP_DEFLATED, ZipFile
import tempfile

from docx import Document
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

SOURCE = Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx")
TARGET = Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - primeira-revisao-v2-economia-inferencia-2026-08-16.docx")


def exact(doc, text):
    hits = [p for p in doc.paragraphs if p.text.strip() == text]
    if len(hits) != 1:
        raise RuntimeError(f"Expected one match for {text!r}; got {len(hits)}")
    return hits[0]


def replace(paragraph, text):
    paragraph.clear()
    paragraph.add_run(text)


def insert_after(doc, cursor, text, style="normal"):
    elem = OxmlElement("w:p")
    cursor.addnext(elem)
    para = Paragraph(elem, doc._body)
    para.style = style
    para.add_run(text)
    return elem


def set_update_fields(path):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        with ZipFile(path) as zin:
            zin.extractall(tmp)
        settings = tmp / "word" / "settings.xml"
        text = settings.read_text(encoding="utf-8")
        if "<w:updateFields" in text:
            import re
            text = re.sub(r'<w:updateFields[^>]*/>', '<w:updateFields w:val="true"/>', text)
        else:
            text = text.replace("</w:settings>", '<w:updateFields w:val="true"/></w:settings>')
        settings.write_text(text, encoding="utf-8")
        rebuilt = path.with_suffix(".rebuilt.docx")
        with ZipFile(rebuilt, "w", ZIP_DEFLATED) as zout:
            for item in sorted(tmp.rglob("*")):
                if item.is_file():
                    zout.write(item, item.relative_to(tmp).as_posix())
        rebuilt.replace(path)


def main():
    if TARGET.exists():
        raise FileExistsError(f"Refusing overwrite: {TARGET}")
    copy2(SOURCE, TARGET)
    doc = Document(str(TARGET))

    replace(doc.paragraphs[151],
            "Neste trabalho, SLM designa operacionalmente um modelo suficientemente compacto para execução local no hardware estudado; não se propõe uma fronteira universal por número de parâmetros. O interesse recai sobre modelos especializados em tarefas estreitas, repetitivas, com schema fixo e contexto específico. A adequação deve ser demonstrada para cada tarefa, e não presumida a partir do tamanho do modelo.")
    replace(doc.paragraphs[168],
            "SLMs podem viabilizar execução local, adaptação especializada e maior controle operacional sobre dados e infraestrutura. Isso não elimina exposição nem garante conformidade: logs, treinamento remoto, adapters, operadores e fluxos de suporte podem introduzir transferência ou retenção. Também há limites de capacidade, contexto e robustez fora de distribuição, que justificam escalonamento ou revisão humana em casos incertos e de alto risco.")
    replace(doc.paragraphs[161],
            "Cascatas organizam modelos de capacidades e custos distintos em um fluxo de decisão. RouteLLM (Ong et al., 2025) aprende roteadores com dados de preferência para otimizar o trade-off entre qualidade e custo. O estudo não estabelece regra universal baseada em entropia nem limiar fixo: score, calibração e ponto de operação dependem de modelos, tarefa, dados e orçamento e devem ser escolhidos antes do conjunto final de teste.")
    replace(doc.paragraphs[181],
            "A questão central confirmatória é: em uma tarefa documental estreita, repetitiva, com schema fixo e contexto específico, em que medida um SLM/VLM local especializado pode aproximar a qualidade de um LLM maior, e quais são os efeitos sobre custo, latência, VRAM/energia, transferência externa e revisão humana?")
    replace(doc.paragraphs[182],
            "a) H1 (qualidade): B e C serão comparados ao braço LLM-only sob população, contrato e modalidade comparáveis; ‘próximo’ será definido por métrica primária e margem Δ pré-registrada e justificada, ainda em aberto;")
    replace(doc.paragraphs[183],
            "b) H2 (especialização): o efeito associado ao adapter será estimado por comparação pareada B–C no conjunto confirmatório, sem presumir superioridade e considerando o caráter legado/multitarefa do adapter atual;")
    replace(doc.paragraphs[184],
            "c) H3 (roteamento): a cascata D será avaliada por qualidade, risk-coverage, falsos aceites, escalonamentos desnecessários, custo e transferência externa, com ponto de operação escolhido exclusivamente no conjunto de calibração;")
    replace(doc.paragraphs[185],
            "d) H4 (eficiência): custo por documento correto, latência, VRAM/energia, no_external_transfer_rate e revisão humana serão comparados entre R/B/C/L/D. A faixa de 80–90% pode ser estudada somente como meta confirmatória de qualidade relativa ao LLM, jamais como resultado antecipado.")

    # New framing section, reusing the source heading/body pattern.
    anchor = exact(doc, "2.8 Evidência externa e posicionamento")
    cursor = anchor._p.getprevious()
    cursor = insert_after(doc, cursor, "2.7 Economia de inferência como enquadramento operacional", "Heading 2")
    cursor = insert_after(doc, cursor,
        "Economia de inferência é usada neste TCC como enquadramento operacional para organizar decisões simultâneas de qualidade, custo, latência, VRAM/energia, transferência externa e revisão humana. O termo não é apresentado como conceito científico universal nem como taxonomia consolidada. Seu valor é tornar explícito qual recurso computacional e organizacional é consumido para produzir uma saída correta, rastreável e adequada ao risco.")
    cursor = insert_after(doc, cursor,
        "Tarefas documentais estreitas, repetitivas, com schema fixo e contexto específico são candidatas a processamento local especializado. O fluxo conceitual é: documento → SLM/VLM local → validação de schema, regras e confiança → aceite local quando os gates são satisfeitos, ou escalonamento para LLM maior e/ou revisão humana quando há baixa confiança, saída inválida, mudança de distribuição, evidência irrecuperável ou alto risco. Não existe threshold universal; o ponto de operação precisa ser calibrado em conjunto separado.")
    cursor = insert_after(doc, cursor,
        "No piloto observado, esse enquadramento é apenas parcial: a trajetória executada é imagem → Qwen3-VL 4B derivado 4-bit, com ou sem adapter legado → JSON total/items. Não há Tesseract→texto→SLM, braço LLM, roteador, API, energia por documento, TCO ou revisão humana. Portanto, a evidência N=5 demonstra apenas viabilidade operacional local e não confirma economia de inferência.")
    cursor = insert_after(doc, cursor,
        "Quadro conceitual — hipótese/meta versus evidência observada", "Heading 3")
    cursor = insert_after(doc, cursor,
        "Hipótese/meta confirmatória: qualidade relativa ao LLM, inclusive eventual faixa exploratória de 80–90%, custo por documento correto, latência, energia, egress e benefício do roteamento. Evidência observada: somente B/C local N=5, com schema válido 5/5, documento integral 2/5, total 3/4 aplicável, descrição 6/8, quantidade B 6/8 e C 8/8, amount 7/8 e alucinação de total em 1/1 caso não aplicável. A latência é instrumentada/observada, não benchmark. R, L e D permanecem pendentes.")

    # Add arXiv identifier to the existing verified RouteLLM reference.
    route_ref = next(p for p in doc.paragraphs if p.text.startswith("ONG, Isaac et al. RouteLLM"))
    replace(route_ref,
            "ONG, Isaac et al. RouteLLM: Learning to Route LLMs with Preference Data. ICLR, 2025. arXiv:2406.18665. Disponível em: https://proceedings.iclr.cc/paper_files/paper/2025/hash/5503a7c69d48a2f86fc00b3dc09de686-Abstract-Conference.html. Acesso em: 12 ago. 2026. [Artigo revisado por pares]")
    for prefix, suffix in [
        ("PECHER,", " [Artigo revisado por pares]"),
        ("LEPAGNOL,", " [Artigo revisado por pares]"),
        ("MICROSOFT RESEARCH.", " [Documentação/relatório de fornecedor]"),
        ("QWEN TEAM. Qwen2.5", " [Preprint e documentação de fornecedor]"),
        ("GOOGLE DEEPMIND.", " [Preprint/relatório de fornecedor]"),
    ]:
        hit = next((p for p in doc.paragraphs if p.text.startswith(prefix)), None)
        if hit and suffix.strip() not in hit.text:
            replace(hit, hit.text + suffix)

    doc.core_properties.title = "TCC Neilton MBA USP 2026 — primeira revisão v2: economia de inferência"
    doc.core_properties.comments = "Versão acadêmica adicional construída a partir da primeira revisão; original e revisão v1 preservados."
    doc.save(str(TARGET))
    set_update_fields(TARGET)
    print(TARGET)


if __name__ == "__main__":
    main()
