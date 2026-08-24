from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


SOURCE = Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - final.docx")
TARGET = Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/material-apoio/tcc/TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx")
_BODY = None


def find_paragraph(doc: Document, exact: str):
    hits = [p for p in doc.paragraphs if p.text.strip() == exact]
    if len(hits) != 1:
        raise RuntimeError(f"Expected one paragraph {exact!r}, found {len(hits)}")
    return hits[0]


def set_text(paragraph, text: str, *, bold: bool = False, italic: bool = False):
    paragraph.clear()
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    return paragraph


def insert_paragraph_after(cursor, text: str = "", style: str | None = None, *, bold=False, italic=False):
    new_p = OxmlElement("w:p")
    cursor.addnext(new_p)
    from docx.text.paragraph import Paragraph
    paragraph = Paragraph(new_p, _BODY)
    if style:
        paragraph.style = style
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    return new_p, paragraph


def shade(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_width(cell, twips: int):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(twips))
    tc_w.set(qn("w:type"), "dxa")


def insert_table_after(doc, cursor, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    for style_name in ("Table Grid", "Tabela com grade", "Grade de Tabela"):
        try:
            table.style = style_name
            break
        except KeyError:
            continue
    table.autofit = False
    for j, header in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = header
        shade(cell, "D9EAF7")
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(8)
    for row in rows:
        cells = table.add_row().cells
        for j, value in enumerate(row):
            cells[j].text = str(value)
            cells[j].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cells[j].paragraphs:
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    run.font.size = Pt(8)
    if widths:
        for row in table.rows:
            for j, width in enumerate(widths):
                set_cell_width(row.cells[j], width)
    element = table._tbl
    cursor.addnext(element)
    return element


def h(cursor, text, level=2):
    return insert_paragraph_after(cursor, text, f"Heading {level}")[0]


def p(cursor, text, *, bold=False, italic=False):
    return insert_paragraph_after(cursor, text, "normal", bold=bold, italic=italic)[0]


def build():
    global _BODY
    if TARGET.exists():
        raise FileExistsError(f"Refusing to overwrite existing revision: {TARGET}")
    doc = Document(str(SOURCE))
    _BODY = doc._body

    set_text(doc.paragraphs[87],
             "A crescente adoção de large language models (LLMs) evidencia limites de custo, latência e transferência de dados. Este trabalho investiga, como hipótese confirmatória, se um small language model (SLM) local e especializado pode aproximar a qualidade de LLMs maiores em tarefas documentais estreitas, com schema fixo e contexto específico, reduzindo custo e transferência externa. Nesta revisão, apresenta-se somente um piloto exploratório multimodal com cinco recibos CORD-v1 e dois braços locais: Qwen3-VL base e o mesmo modelo com adapter QLoRA legado. Ambos produziram JSON válido em 5/5 casos e documento integralmente correto em 2/5; o total obteve exact match em 3/4 casos aplicáveis. Esses resultados demonstram viabilidade operacional, mas não testam LLM-only, cascata, roteamento, TCO, LGPD, energia ou equivalência. O protocolo confirmatório futuro deverá pré-registrar métrica primária, margem, poder, comparabilidade entre braços e custos completos.")
    set_text(doc.paragraphs[95],
             "The growing adoption of Large Language Models (LLMs) highlights limits involving cost, latency, and data transfer. This study examines, as a confirmatory hypothesis, whether a local specialized Small Language Model (SLM) can approach the quality of larger LLMs on narrow document tasks with fixed schemas and specific context while reducing cost and external transfer. This revision reports only an exploratory multimodal pilot with five CORD-v1 receipts and two local arms: base Qwen3-VL and the same model with a legacy QLoRA adapter. Both produced schema-valid JSON in 5/5 cases and fully correct documents in 2/5; total string exact match was 3/4 among applicable cases. These results establish operational feasibility but do not test an LLM-only baseline, cascade, routing, TCO, data-protection compliance, energy, or equivalence. A future confirmatory protocol must preregister the primary metric, margin, power, arm comparability, and complete costs.")
    set_text(doc.paragraphs[114],
             "No plano econômico, a literatura de cascatas mostra que consultas podem ser roteadas entre modelos de custos distintos, mas os ganhos dependem de tarefa, modelos, preços e protocolo. FrugalGPT (Chen; Zaharia; Zou, 2024) é evidência revisada por pares em benchmarks próprios; seus percentuais não são transportados para CORD, não constituem meta deste TCC e exigem validação independente no cenário documental.")
    set_text(doc.paragraphs[162],
             "FrugalGPT reporta ganhos de custo e qualidade em seus benchmarks, mas esses resultados pertencem ao estudo original. Eles não demonstram desempenho, economia ou equivalência no CORD-v1. Neste TCC, custo e qualidade só poderão ser relacionados após a execução pareada dos braços, com preços, hardware, falhas, energia e custo por documento correto explicitados.")
    set_text(doc.paragraphs[164],
             "Síntese da literatura: no benchmark HEADLINES, Chen, Zaharia e Zou (2023) descrevem uma cascata aprendida que processa consultas inicialmente com modelo menor e escala uma fração para GPT-4. Os números reportados pertencem ao estudo citado e não são resultados, metas ou evidência deste TCC.", italic=True)
    set_text(doc.paragraphs[181],
             "H1 permanece uma hipótese confirmatória: a qualidade relativa e o custo do SLM/cascata deverão ser comparados ao LLM-only sob contrato e população equivalentes. Nenhum limiar de custo, faixa de 80–90% ou margem Δ é aceito como resultado; esses parâmetros precisam de justificativa e congelamento antes da coleta oficial.")
    set_text(doc.paragraphs[201],
             "O piloto foi executado na estação local com GPU NVIDIA GeForce RTX 5060 Ti de 16 GB (capability 12.0), PyTorch 2.10.0+cu128, CUDA 12.8 e driver 610.47. A inferência do modelo ocorreu em GPU; pré/pós-processamento e I/O permaneceram em CPU/RAM. O runtime offline foi verificado antes do load, e a execução abortaria diante de offload silencioso para CPU. Cloud, Mac Mini, Ollama, Tesseract, treino e APIs não foram usados neste piloto.")

    # Separate external evidence from the local CORD pilot.
    methodology_heading = next((x for x in doc.paragraphs if x.text.strip().startswith("3. ") and "METODOLOGIA" in x.text.upper()), None)
    if methodology_heading is None:
        raise RuntimeError("Methodology heading not found")
    cursor = methodology_heading._p.getprevious()
    cursor = h(cursor, "2.8 Evidência externa e posicionamento")
    cursor = p(cursor, "Esta seção posiciona a hipótese do TCC com evidência externa heterogênea. Seus números não são combinados em um gráfico único, não são comparados quantitativamente ao piloto CORD N=5 e não demonstram causalidade ou transferibilidade para extração documental multimodal.")
    cursor = insert_table_after(doc, cursor,
        ["Estudo", "Modelo/tamanho", "Tarefa/dados", "Métrica/regime", "Hardware", "Origem e limite"],
        [
            ["Pecher, Srba e Bielikova (2025)", "SLMs/LLMs variados", "8 tarefas de classificação", "break-even amostral; frequentemente ~100 labels em média, com alta dependência da tarefa", "não informado", "EMNLP, revisado por pares; não multimodal/documental"],
            ["Lepagnol et al. (2024)", "77M–40B", "zero-shot text classification; 15 datasets", "métricas de classificação por dataset", "não informado", "LREC-COLING, revisado por pares; somente texto/classificação"],
            ["Phi-2 (Microsoft, 2023)", "2,7B", "reasoning, matemática e código", "benchmarks gerais selecionados", "não informado", "blog/relatório de fornecedor; não documentos"],
            ["Qwen2.5-VL (2025)", "3B no card citado", "DocVQA e tarefas multimodais", "DocVQA_test 93,9 no model card", "não informado", "preprint/fornecedor; outro modelo e regime, não o Qwen3-VL local"],
            ["Gemma 3 (2025)", "1/4/12/27B", "benchmarks gerais e multimodais", "múltiplas métricas de fornecedor", "não informado", "relatório/preprint de fornecedor; não extração CORD"],
        ], [1700, 1400, 2300, 2400, 1200, 2700])
    cursor = h(cursor, "2.8.1 Posicionamento conceitual", 3)
    cursor = insert_table_after(doc, cursor,
        ["Evidência externa", "O que permite formular", "O que não permite concluir"],
        [
            ["Break-even e classificação com modelos menores", "especialização pode ser eficiente em tarefas estreitas", "qualidade em recibos multimodais ou quantidade necessária de rótulos CORD"],
            ["VLMs compactos em benchmarks documentais", "capacidade multimodal em modelos de poucos bilhões é plausível", "desempenho do snapshot/adapter deste TCC"],
            ["Benchmarks gerais de fornecedores", "contexto de evolução dos modelos compactos", "comparação direta, equivalência ou economia no ambiente local"],
        ], [2800, 3300, 3200])
    cursor = h(cursor, "2.8.2 Benchmarks de fornecedor — não comparáveis diretamente", 3)
    cursor = insert_table_after(doc, cursor,
        ["Fonte", "Número reportado", "Por que não é comparável ao piloto"],
        [
            ["Qwen2.5-VL-3B model card", "DocVQA_test 93,9; InternVL2.5-4B 91,6; Qwen2-VL-7B 94,5", "modelos, datasets, prompts, avaliação e hardware distintos; não usar 7B/72B como desempenho do Qwen3-VL local"],
            ["Phi-2", "comparações selecionadas com Llama-2-70B", "tarefas de reasoning/math/code e relatório do fornecedor"],
            ["Gemma 3", "benchmarks gerais/multimodais em vários tamanhos", "não há avaliação CORD total+items sob o contrato deste estudo"],
        ], [2600, 3300, 3400])
    cursor = h(cursor, "2.8.3 Mapeamento fonte → hipótese", 3)
    cursor = insert_table_after(doc, cursor,
        ["Fonte", "Hipótese apoiada conceitualmente", "Evidência ainda necessária"],
        [
            ["Pecher et al.; Lepagnol et al.", "H1: tarefa estreita pode favorecer modelo menor especializado", "A/L pareado em recibos; métrica primária, Δ e poder"],
            ["Qwen2.5-VL", "H1: VLM compacto pode lidar com documentos", "Qwen3-VL local sob mesmo contrato e final_test"],
            ["Phi-2; Gemma 3", "contexto de capacidade de modelos compactos", "nenhuma inferência direta; experimento próprio"],
            ["Literatura de cascatas", "H3: roteamento pode alocar casos difíceis", "calibração, risk-coverage e baselines same-budget/oracle"],
        ], [2600, 3500, 3200])

    # Replace prospective claims in the method with a clean observed/planned distinction.
    set_text(find_paragraph(doc, "3.2.2 Tarefa B — Estruturação de texto de OCR"),
             "3.2.2 Tarefa B — Extração estruturada multimodal em documentos")
    set_text(doc.paragraphs[187],
             "No piloto exploratório realizado, a entrada é a imagem do recibo CORD-v1 e a saída é gerada diretamente pelo Qwen3-VL em JSON. O contrato provisório contém somente total e itens primários, pois esses são os rótulos disponíveis no corpus. Portanto, o piloto não avalia o fluxo Tesseract → texto → SLM, não mede acurácia de OCR textual e não valida o esquema integral ocr_record.schema.json. Esse fluxo completo permanece no protocolo confirmatório futuro.")
    set_text(find_paragraph(doc, "3.3 Desenho experimental"), "3.3 Desenho experimental: piloto observado e protocolo confirmatório")
    set_text(doc.paragraphs[189],
             "O trabalho distingue duas camadas. A evidência realizada é um smoke pilot local, multimodal e exploratório, com cinco documentos de validação do CORD-v1 e dois braços: B (Qwen3-VL base) e C (o mesmo modelo com adapter QLoRA legado). Os braços A (LLM-only), D (cascata com fallback), E/revisão humana, OCR+regras, roteamento, TCO e tarefa SEO pertencem ao protocolo confirmatório futuro e não produziram resultados nesta revisão.")
    set_text(doc.paragraphs[192],
             "No protocolo confirmatório futuro, o modelo externo, o provedor e as regras de roteamento deverão ser congelados antes da coleta oficial. Nomes de modelos preview ou ainda não avaliados não constituem evidência deste piloto. A comparação deverá manter modalidade, schema, prompt, parâmetros e população comparáveis entre braços, com conjunto separado para calibração do roteador.")
    set_text(doc.paragraphs[203],
             "A arquitetura completa prevê QLoRA, saída estruturada, validação e roteamento. No piloto observado, apenas a inferência multimodal local e a validação do JSON provisório foram executadas. O adapter usado é legado e multitarefa, treinado com corpus OCR muito pequeno e misturado com SEO; por isso, qualquer diferença entre B e C é apenas descritiva e não pode ser atribuída causalmente ao QLoRA. Também não se exclui possível exposição prévia do modelo-base a CORD durante o pré-treino.")
    set_text(doc.paragraphs[205],
             "Para o piloto, as métricas foram congeladas antes da geração: validade JSON/schema; exact match de string do total após apenas normalização Unicode/espaços, no subconjunto aplicável; alucinação de total quando ausente; exact match por campo aplicável de nome, quantidade e preço dos itens; exact match da lista ordenada; documento integralmente correto; falhas no denominador; e latência mediana e faixa. Métricas numéricas monetárias são restritas a valores inequivocamente parseáveis. Com N=5, não se reporta p95 nem inferência estatística.")
    set_text(doc.paragraphs[209],
             "O TCO permanece planejado. A avaliação futura deverá separar custo marginal computacional de TCO por cenário e incluir energia, amortização de hardware e treinamento, GPU cloud quando aplicável, API, câmbio, revisão humana, falhas e custo por documento correto. O piloto local N=5 não sustenta conclusão sobre economia.")
    set_text(doc.paragraphs[211],
             "O piloto N=5 admite somente comparação descritiva pareada entre B e C. Não há teste de equivalência ou não-inferioridade, margem Δ, poder estatístico ou intervalo de confiança. No estudo confirmatório, a métrica primária, a margem Δ e o tamanho amostral deverão ser justificados e congelados antes do teste final; ausência de significância jamais será interpretada como equivalência.")
    set_text(doc.paragraphs[213], "Os critérios abaixo são gates do protocolo confirmatório e não resultados do piloto:")
    set_text(doc.paragraphs[214], "a) margem de não-inferioridade ou equivalência previamente justificada e teste pareado adequado;")
    set_text(doc.paragraphs[215], "b) orçamento, custo por documento correto e cenários de TCO previamente definidos;")
    set_text(doc.paragraphs[216], "c) qualidade estrutural e semântica avaliada em amostra suficiente, com falhas no denominador;")
    set_text(doc.paragraphs[217], "d) protocolo de latência, energia, versões e hardware congelado, sem meta antecipada derivada do piloto.")

    placeholders = [x for x in doc.paragraphs if x.text.strip() == "(a ser desenvolvido)"]
    if len(placeholders) != 2:
        raise RuntimeError(f"Expected two placeholders, found {len(placeholders)}")
    anchor = placeholders[0]
    set_text(anchor, "Este capítulo separa evidência observada de protocolo planejado. O experimento descrito a seguir é um piloto exploratório/preliminar; não confirma a tese central.", italic=True)
    cursor = anchor._p

    cursor = h(cursor, "4.1 Escopo e congelamento do piloto")
    cursor = p(cursor, "O piloto usou exclusivamente recibos CORD-v1 e o alvo provisório total + itens primários. A trajetória executada foi imagem → Qwen3-VL multimodal → uma única geração JSON → validação e métricas. Não houve OCR textual, reparo de saída, API, egress, Ollama, roteamento, fallback, TCO ou coleta oficial. A amostra foi congelada em validation, N=5, pela ordenação SHA-256(seed + document_id), com seed 20260816. O conjunto final test não foi utilizado.")

    cursor = h(cursor, "4.2 Integridade, proveniência e recorte do CORD-v1")
    cursor = insert_table_after(doc, cursor,
        ["Aspecto", "Evidência observada"],
        [
            ["Splits oficiais", "train 800; validation 100; test 100"],
            ["Conflitos no train", "2 hashes, 4 linhas com ground truth divergente; todas excluídas dos derivados"],
            ["Elegíveis", "train 796; validation 100; test 100"],
            ["Sobreposição de hash", "zero entre splits"],
            ["Itens primários", "2.585; 13 sem nm; 214 sem cnt/num; 26 sem price"],
            ["Fora do alvo", "sub_* (157 docs), discountprice (42 docs), unitprice e itemsubtotal"],
            ["Total ausente", "26 documentos; aplicabilidade=false"],
        ], [2100, 7200])
    cursor = p(cursor, "O manifesto derivado preserva localizador físico exato (Parquet, row group e offset), ordinal estável, split, IDs de origem, hashes da imagem, ground truth, Parquet e materializador, licença/origem declaradas, elegibilidade e motivo de exclusão. O Parquet bruto não foi alterado. O gold é derivado automaticamente do CORD, não anotação humana.")
    cursor = p(cursor, "CORD foi publicado em workshop NeurIPS 2019 e o dataset oficial contém 1.000 documentos, com splits 800/100/100 e licença CC BY 4.0. O piloto usou a cópia local derivada de naver-clova-ix/cord-v1; os hashes dos seis Parquets foram registrados no preflight.")

    cursor = h(cursor, "4.3 Mapeamento e contrato provisório")
    cursor = insert_table_after(doc, cursor,
        ["Campo CORD", "Campo do piloto", "Regra"],
        [
            ["total.total_price", "total", "raw preservado; string com normalização Unicode/espaços; numérico só se inequívoco"],
            ["menu.nm", "items[].description", "aplicável quando presente"],
            ["menu.cnt; fallback menu.num", "items[].quantity", "sem imputação quando ausente"],
            ["menu.price", "items[].amount", "raw preservado; sem palpite/zero"],
            ["menu objeto/lista", "items", "objeto vira lista unitária; lista preserva ordem"],
        ], [2300, 2600, 4400])
    cursor = p(cursor, "Valores monetários ambíguos, como 45,500, 23.000 ou Rp 39.600, não são forçados a Decimal. Casos inválidos ou ambíguos recebem normalization_error e ficam fora do denominador numérico aplicável. A métrica preliminar principal de total é exact match de string, não equivalência numérica presumida.")

    cursor = h(cursor, "4.4 Ambiente e gates de execução")
    cursor = insert_table_after(doc, cursor,
        ["Componente", "Estado observado"],
        [
            ["GPU", "NVIDIA GeForce RTX 5060 Ti 16 GB; capability 12.0"],
            ["Runtime", "PyTorch 2.10.0+cu128; CUDA 12.8; driver 610.47"],
            ["Execução", "inferência do modelo em GPU; pré/pós-processamento e I/O em CPU"],
            ["Offline", "HF/Transformers offline, telemetria desativada e local_files_only=True"],
            ["Base", "snapshot local 24b9da6f9f8fddac102e2240fa0d073f98c65b75"],
            ["Adapter", "hash bace4499372ff2652f92360b9b43583064567a10dc26904ed48606cbb712e235"],
        ], [2300, 7000])
    cursor = p(cursor, "Antes e durante cada carga e geração, foram auditados CUDA, dispositivo de parâmetros, buffers e tensores, ausência de offload silencioso para CPU e memória torch/NVML. B e C foram carregados sequencialmente, com liberação de memória entre braços. Uma primeira tentativa B, encerrada por timeout externo de 10 s durante o load, foi preservada como tentativa histórica reconstruída e não produziu geração.")
    cursor = p(cursor, "O snapshot de preflight tem SHA-256 1cbaa69a4a15c2281846b34dfdcd06ef07956ab9fa13a3e086458ab8d8eb160a e registra Torch 2.10.0+cu128, CUDA 12.8, driver 610.47, Transformers 5.5.0, PEFT 0.19.1, Unsloth 2026.5.9 e bitsandbytes 0.49.2; base/config (69c94b…/c8153c…), adapter/config (bace44…/6fba6c…), prompt, schemas, amostra e flags offline. Os hashes pós-execução do batch runner, runtime e avaliador são, respectivamente, 6e6445…, d8921e… e 7d045b…. O comando exato, cwd, hash de processor/tokenizer/chat template, quantização, dtype e backend de atenção não ficaram todos persistidos no envelope original; portanto, não se declara vínculo forense completo. Esses campos são gates obrigatórios da próxima coleta.")
    cursor = p(cursor, "O modelo do piloto foi o derivado 4-bit unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit no snapshot local 24b9da6f9f8fddac102e2240fa0d073f98c65b75, documentado separadamente do relatório Qwen3-VL, do modelo-base e do adapter. O treino legado registrou revision=null; portanto, não se afirma que esse treino tenha usado o mesmo snapshot congelado. Somente a inferência do piloto congelou o snapshot acima.")
    cursor = p(cursor, "O schema do manifesto/gold (hash f15784…) governa proveniência, localizador e referência; o schema de predição (hash 2a1c54…) governa exclusivamente a saída total+items. Eles não são intercambiáveis.")

    cursor = h(cursor, "4.5 Resultados preliminares observados")
    cursor = p(cursor, "Os resultados abaixo descrevem somente cinco documentos de validation. Não permitem equivalência, causalidade do QLoRA, generalização, acurácia de OCR ou inferência para o schema integral.", bold=True)
    cursor = p(cursor, "A decodificação foi gulosa (do_sample=false), com max_new_tokens=512, attempts=1, retries=0 e repair_attempts=0. A latência é instrumentada observada em execução sequencial B→C, com polling de memória por nvidia-smi, sem contrabalanceamento ou repetições; não constitui benchmark. Não se atribui FlashAttention2 ou XFormers sem log persistido do backend efetivamente usado.")
    cursor = insert_table_after(doc, cursor,
        ["Métrica (denominador)", "B base", "C + adapter"],
        [
            ["JSON/schema válido (5)", "5/5 (100%)", "5/5 (100%)"],
            ["Falhas (5)", "0/5", "0/5"],
            ["Documento completo (5)", "2/5 (40%)", "2/5 (40%)"],
            ["Total string EM (4 aplicáveis)", "3/4 (75%)", "3/4 (75%)"],
            ["Alucinação de total ausente (1)", "1/1", "1/1"],
            ["Nome do item (8 aplicáveis)", "6/8 (75%)", "6/8 (75%)"],
            ["Quantidade (8 aplicáveis)", "6/8 (75%)", "8/8 (100%)"],
            ["Preço do item (8 aplicáveis)", "7/8 (87,5%)", "7/8 (87,5%)"],
            ["Latência geração, mediana [faixa]", "9,93 s [6,52–15,45]", "10,67 s [6,58–16,95]"],
            ["Tempo de load", "5,76 s", "6,46 s"],
        ], [4300, 2500, 2500])
    cursor = insert_table_after(doc, cursor,
        ["Documento congelado", "B", "C", "Síntese"],
        [
            ["validation:50 (8759…)", "completo", "completo", "igual ao gold provisório"],
            ["validation:87 (c346…)", "parcial", "parcial", "erro em campo(s) de item"],
            ["validation:84 (9f4f…)", "parcial", "parcial", "erro em campo(s) de item"],
            ["validation:15 (20a2…)", "parcial", "parcial", "total ausente no gold; ambos inventaram total"],
            ["validation:49 (b184…)", "completo", "completo", "igual ao gold provisório"],
        ], [3300, 1400, 1400, 3200])
    cursor = p(cursor, "A matriz por documento é uma síntese das métricas auditadas; os outputs brutos, JSON normalizado, status, tempos e memória permanecem nos envelopes append-only. O aparente ganho de C em quantidade (8/8 contra 6/8) não demonstra efeito causal: N=5, adapter legado, ausência de repetição e possível contaminação do corpus impedem essa interpretação.")
    cursor = p(cursor, "Os diretórios de auditoria atuais são cópias pós-execução dos caminhos-fonte, consolidadas após a geração. A ausência de sobrescrita não pode ser provada retroativamente para as tentativas anteriores; a tentativa B com timeout, reconstruída, é excluída das métricas. Na próxima coleta, cada tentativa deverá nascer em diretório exclusivo com criação atômica/escrita exclusiva e metadados completos antes da primeira previsão.")

    cursor = h(cursor, "4.6 Taxonomia de erros e limitações")
    cursor = insert_table_after(doc, cursor,
        ["Classe", "Ocorrência/risco", "Tratamento"],
        [
            ["Invenção indevida", "total ausente no gold foi preenchido por B e C", "medir separadamente; não converter ausência em zero"],
            ["Erro de campo", "nomes, quantidades ou preços divergentes", "exact match por campo aplicável e lista ordenada"],
            ["Formato/normalização", "separadores monetários ambíguos", "preservar raw; normalization_error; denominador aplicável"],
            ["Validade estrutural", "JSON/schema inválido, timeout ou OOM", "manter no denominador; uma geração sem reparo"],
            ["Validade externa", "N=5 de validation e um único domínio", "não generalizar; teste final agrupado e templates não vistos"],
        ], [2400, 3600, 3300])
    cursor = p(cursor, "O adapter atual deve ser classificado como legado/viabilidade ou substituído por treinamento OCR-específico com dados permitidos, splits sem vazamento e auditoria de proveniência. O uso de CORD também exige reconhecer possível presença do corpus em pré-treinamento do modelo-base; este risco não foi descartado.")

    cursor = h(cursor, "4.7 Protocolo confirmatório futuro")
    cursor = insert_table_after(doc, cursor,
        ["Tese/hipótese", "Alvo de evidência", "Estado nesta revisão"],
        [
            ["Tese central", "Em tarefa documental estreita, schema fixo e contexto específico, SLM local de aproximadamente 4–5 GB pode alcançar qualidade próxima de LLMs maiores com menor custo, transferência externa e latência local." , "Não confirmada; requer comparação LLM pareada e TCO"],
            ["Meta exploratória 80–90%", "Faixa de qualidade relativa a investigar no estudo confirmatório", "Hipótese/meta; não é resultado e não define 'próximo'"],
            ["H1 — qualidade", "SLM base/QLoRA versus LLM-only no mesmo conjunto e modalidade comparável", "B/C N=5 operacionais; L pendente"],
            ["H2 — eficiência", "custo, latência, VRAM/energia e transferência por documento correto", "VRAM/latência B/C observadas; TCO/energia/LLM pendentes"],
            ["H3 — cascata", "qualidade versus cobertura/taxa de escalonamento com roteador calibrado", "não testada"],
        ], [2500, 4300, 2500])
    cursor = insert_table_after(doc, cursor,
        ["Elemento", "Status", "Gate antes da coleta oficial"],
        [
            ["B/C local N=5 CORD total+items", "observado", "piloto apenas; não reutilizar test para escolhas"],
            ["A/L LLM-only em todo o conjunto", "planejado", "fixar modalidade, provedor, versão, schema e orçamento"],
            ["D cascata e roteamento", "planejado", "calibrar em split próprio; risk-coverage, false accept e escalation"],
            ["E/revisão humana e re-OCR", "planejado", "protocolo para evidência irrecuperável e custo humano"],
            ["Dataset/gold integral", "pendente", "licença, hashes, deduplicação, dois anotadores e adjudicação"],
            ["Inferência estatística", "pendente", "métrica primária, Δ, poder e bootstrap pareado agrupado"],
            ["TCO/LGPD", "pendente", "política de egress, papéis, retenção, custos e no_external_transfer_rate"],
            ["SEO", "fora deste piloto", "experimento próprio; não inferir a partir de recibos"],
        ], [2900, 1700, 4700])
    cursor = insert_table_after(doc, cursor,
        ["Braço", "N", "Qualidade observada", "Denominador/IC", "Estado"],
        [
            ["R — OCR + regras", "—", "—", "—", "planejado"],
            ["B — SLM base", "5", "documento completo 2/5; total EM 3/4", "falhas 0/5; IC não estimado", "preliminar"],
            ["C — SLM + QLoRA legado", "5", "documento completo 2/5; total EM 3/4", "falhas 0/5; IC não estimado", "preliminar"],
            ["L — LLM-only", "—", "—", "—", "pendente"],
            ["D — cascata", "—", "—", "—", "pendente"],
        ], [1900, 700, 3000, 2300, 1400])
    cursor = insert_table_after(doc, cursor,
        ["Comparação confirmatória", "Critério pré-registrado", "Resultado atual"],
        [
            ["Qualidade relativa B/L", "métrica primária e IC pareado; 'próximo' se atender Δ justificado", "indisponível; L não executado"],
            ["Qualidade relativa C/L", "mesmo contrato, população e modalidade; Δ em aberto", "indisponível; L não executado"],
            ["D/L", "não-inferioridade/equivalência somente com margem, poder e TOST apropriados", "indisponível"],
        ], [3000, 4300, 2000])
    cursor = insert_table_after(doc, cursor,
        ["Braço", "Custo/doc.", "Latência geração", "VRAM pico", "Energia/doc.", "Transferência externa"],
        [
            ["B", "pendente", "9,93 s mediana", "torch 5,02 GB; NVML 9,12 GB", "pendente", "ausência observada no piloto offline"],
            ["C", "pendente", "10,67 s mediana", "torch 5,27 GB; NVML 9,15 GB", "pendente", "ausência observada no piloto offline"],
            ["R/L/D", "pendente", "pendente", "pendente/n.a.", "pendente", "pendente"],
        ], [1200, 1500, 1800, 2200, 1500, 2400])
    cursor = insert_table_after(doc, cursor,
        ["Cobertura local / taxa de escalonamento", "Qualidade", "Status"],
        [
            ["0–100% (curva futura)", "risk-coverage; false accept; unnecessary escalation", "sem dados: roteador não implementado/calibrado"],
            ["Baselines", "random same-budget e oracle", "pendentes"],
        ], [3100, 3900, 2300])
    cursor = insert_table_after(doc, cursor,
        ["Cenário", "Hipótese de aplicabilidade", "Fora de escopo / gate humano"],
        [
            ["Recibos, schema fixo, layouts repetitivos", "alvo primário do estudo", "templates novos e ambiguidades exigem avaliação/revisão"],
            ["Regulatório/financeiro; seguros; logística", "transferência arquitetural futura", "gold próprio, document shift, custo do erro e compliance"],
            ["Saúde administrativa", "extração/pré-preenchimento futuro", "nunca diagnóstico; revisão humana, validação clínica e análise regulatória"],
            ["Evidência perdida/ilegível", "não recuperável por LLM textual", "re-OCR multimodal local ou revisão humana"],
        ], [2700, 3300, 3300])
    cursor = p(cursor, "A coleta oficial não deve começar antes de congelar população, contrato, gold humano, splits train/model_val/router_calibration/pilot/final_test, métrica primária, margem Δ, poder, prompts, versões, política LGPD/egress e protocolo de custo/latência. O conjunto final_test não pode orientar prompt, normalização, limiar ou margem.")

    cursor = h(cursor, "4.8 Implicações práticas e limites de transferência")
    cursor = p(cursor, "Como hipótese arquitetural, a sequência documento multimodal → extração estruturada → estimativa de confiança → revisão humana poderia ser estudada em cenários regulatórios e financeiros, formulários de seguros e atendimento, e logística/compliance. Em saúde, a transferência é apenas hipótese futura de apoio administrativo — por exemplo, extração ou pré-preenchimento de campos de laudos, pedidos e prontuários — e nunca valida diagnóstico autônomo.")
    cursor = p(cursor, "H-T1: para schemas estáveis e layouts repetitivos, um SLM local ajustado poderia reduzir custo e transferência externa preservando qualidade aceitável. H-T2: roteamento por incerteza poderia concentrar revisão humana ou modelo maior nos casos difíceis. H-T3: a transferibilidade dependeria de gold do domínio, document shift e custo do erro; métricas de recibos não se transferem a exame clínico. As três são hipóteses futuras, não confirmadas pelo piloto.")
    cursor = p(cursor, "Dados clínicos e imagens médicas elevam o risco e exigiriam estudo próprio, referência clínica, gestão de risco, transparência, validação independente e análise regulatória. As orientações da FDA (2026) são usadas somente como ilustração regulatória dos Estados Unidos, não como lei aplicável ao Brasil. No Brasil, permanecem pertinentes LGPD e orientações da ANPD; eventual enquadramento sanitário brasileiro está fora do escopo. O preprint de Chuang et al. (2026), não revisado por pares, oferece evidência preliminar apenas para extração clínica textual local e não valida imagem médica nem uso diagnóstico.")
    cursor = p(cursor, "A execução offline observou ausência de transferência externa no piloto e oferece maior controle operacional local, mas isso não garante conformidade, privacidade ou soberania. Documentos podem conter CPF, nome, endereço, dados financeiros e outras informações pessoais; eventual cloud, API ou treinamento remoto expõe dados e mantém obrigações de base legal, minimização, papéis de tratamento, transferência internacional, retenção, eliminação, controle de acesso, criptografia, auditoria e RIPD quando cabível. Baixar apenas o adapter após treino cloud não elimina a exposição ocorrida nem as obrigações sobre os dados enviados.")

    conclusion = find_paragraph(doc, "(a ser desenvolvido)")
    # The first placeholder was replaced; find the remaining one.
    remaining = [x for x in doc.paragraphs if x.text.strip() == "(a ser desenvolvido)"]
    if len(remaining) != 1:
        raise RuntimeError(f"Expected one conclusion placeholder, found {len(remaining)}")
    conclusion = remaining[0]
    set_text(conclusion, "Nesta versão de primeira revisão, a conclusão é necessariamente provisória.", italic=True)
    cursor = conclusion._p
    cursor = p(cursor, "Foi demonstrada a viabilidade operacional de executar, inteiramente em ambiente local e offline, uma extração multimodal estruturada com Qwen3-VL base e com adapter QLoRA legado, mantendo rastreabilidade de dados, contrato, dispositivo, memória, latência, outputs e falhas. Nos cinco documentos congelados de validation, ambos os braços produziram JSON válido em 5/5 casos e documento integralmente correto em 2/5; o total obteve 3/4 de exact match aplicável e ambos inventaram total no único caso em que ele estava ausente.")
    cursor = p(cursor, "Esses números não respondem à pergunta central do TCC. Não há baseline LLM-only em todo o conjunto, cascata, roteamento, TCO, avaliação SEO, gold integral, poder estatístico ou teste final. Assim, não se conclui equivalência, superioridade, economia, conformidade LGPD, causalidade do QLoRA ou generalização. O piloto é evidência de engenharia e viabilidade, não confirmação empírica da tese.")
    cursor = p(cursor, "A próxima etapa cientificamente válida é fechar as decisões metodológicas bloqueadoras e executar o protocolo confirmatório com comparabilidade entre modalidades, conjunto de calibração separado, avaliação pareada por documento e agrupada por fornecedor/template, falhas no denominador e custos completos. Até lá, a contribuição defensável é a especificação auditável do cenário, o materializador CORD, os gates offline/GPU e a identificação explícita dos limites da evidência.")

    # Add the new primary sources to the bibliography without altering existing entries.
    last = doc.paragraphs[-1]._p
    refs = [
        "FOOD AND DRUG ADMINISTRATION (FDA). Clinical Decision Support Software: Guidance for Industry and Food and Drug Administration Staff. Final guidance, jan. 2026. Disponível em: https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software. Acesso em: 12 ago. 2026.",
        "FOOD AND DRUG ADMINISTRATION (FDA). Step 6: Is the software function intended to provide clinical decision support? Disponível em: https://www.fda.gov/medical-devices/digital-health-center-excellence/step-6-software-function-intended-provide-clinical-decision-support. Acesso em: 12 ago. 2026.",
        "FOOD AND DRUG ADMINISTRATION (FDA). Regulatory Evaluation of New Artificial Intelligence Uses for Improving and Automating Medical Practices. Disponível em: https://www.fda.gov/medical-devices/medical-device-regulatory-science-research-programs-conducted-osel/regulatory-evaluation-new-artificial-intelligence-ai-uses-improving-and-automating-medical-practices. Acesso em: 12 ago. 2026.",
        "CHUANG, et al. Self-Prompting Small Language Models for Privacy-Sensitive Clinical Information Extraction. arXiv:2605.04221, 2026. Preprint não revisado por pares. Disponível em: https://arxiv.org/abs/2605.04221. Acesso em: 12 ago. 2026.",
        "BRASIL. Lei nº 13.709, de 14 de agosto de 2018. Lei Geral de Proteção de Dados Pessoais (LGPD), texto compilado. Disponível em: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm. Acesso em: 12 ago. 2026.",
        "AUTORIDADE NACIONAL DE PROTEÇÃO DE DADOS (ANPD). Resolução CD/ANPD nº 19, de 23 de agosto de 2024. Disponível em: https://www.gov.br/anpd/pt-br/acesso-a-informacao/institucional/atos-normativos/regulamentacoes_anpd/resolucao-cd-anpd-no-19-de-23-de-agosto-de-2024. Acesso em: 12 ago. 2026.",
        "AUTORIDADE NACIONAL DE PROTEÇÃO DE DADOS (ANPD). Relatório de Impacto à Proteção de Dados Pessoais (RIPD). Disponível em: https://www.gov.br/anpd/pt-br/canais_atendimento/agente-de-tratamento/relatorio-de-impacto-a-protecao-de-dados-pessoais-ripd. Acesso em: 12 ago. 2026.",
        "AUTORIDADE NACIONAL DE PROTEÇÃO DE DADOS (ANPD). Guia orientativo sobre segurança da informação para agentes de tratamento de pequeno porte. Disponível em: https://www.gov.br/anpd/pt-br/centrais-de-conteudo/materiais-educativos-e-publicacoes/guia-vf.pdf. Acesso em: 12 ago. 2026.",
        "PECHER, Branislav; SRBA, Ivan; BIELIKOVA, Maria. When Do Smaller Language Models Outperform Larger Ones? EMNLP 2025, p. 165–184. DOI: 10.18653/v1/2025.emnlp-main.9. Disponível em: https://aclanthology.org/2025.emnlp-main.9/. Acesso em: 12 ago. 2026.",
        "LEPAGNOL, Pierre et al. Small Language Models Are Good Too: An Empirical Study of Zero-Shot Classification. LREC-COLING 2024, p. 14923–14936. Disponível em: https://aclanthology.org/2024.lrec-main.1299/. Acesso em: 12 ago. 2026.",
        "MICROSOFT RESEARCH. Phi-2: The Surprising Power of Small Language Models. 12 dez. 2023. Relatório/blog de fornecedor. Disponível em: https://www.microsoft.com/en-us/research/blog/phi-2-the-surprising-power-of-small-language-models/. Acesso em: 12 ago. 2026.",
        "QWEN TEAM. Qwen2.5-VL Technical Report. arXiv:2502.13923, 2025. Preprint. Disponível em: https://arxiv.org/abs/2502.13923. Model card: https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct. Blog: https://qwenlm.github.io/blog/qwen2.5-vl/. Acesso em: 12 ago. 2026.",
        "GOOGLE DEEPMIND. Gemma 3 Technical Report. arXiv:2503.19786, 2025. Relatório/preprint de fornecedor. Disponível em: https://arxiv.org/abs/2503.19786. Página oficial: https://deepmind.google/models/gemma/gemma-3/. Acesso em: 12 ago. 2026.",
        "HU, Edward J. et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR, 2022. Disponível em: https://openreview.net/forum?id=nZeVKeeFYf9. Acesso em: 12 ago. 2026.",
        "DETTMERS, Tim et al. QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS, 2023. DOI: 10.52202/075280-0441.",
        "CHEN, Lingjiao; ZAHARIA, Matei; ZOU, James. FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance. Transactions on Machine Learning Research, 2024. Disponível em: https://openreview.net/forum?id=cSimKw5p6R. Acesso em: 12 ago. 2026.",
        "ONG, Isaac et al. RouteLLM: Learning to Route LLMs with Preference Data. ICLR, 2025. Disponível em: https://proceedings.iclr.cc/paper_files/paper/2025/hash/5503a7c69d48a2f86fc00b3dc09de686-Abstract-Conference.html. Acesso em: 12 ago. 2026.",
        "PRISM. Privacy-aware routing for language models. AAAI, 2026. DOI: 10.1609/aaai.v40i33.40041.",
        "PORTCULLIS. AAAI, 2025. DOI: 10.1609/aaai.v39i1.32088.",
        "IBM RESEARCH. Unveiling the Secret Recipe: A Guide for Supervised Fine-Tuning Small LLMs. ICLR, 2025. Disponível em: https://proceedings.iclr.cc/paper_files/paper/2025/hash/b6e2c96bc4702f761d7d108d6e31930f-Abstract-Conference.html. Acesso em: 12 ago. 2026.",
        "PARK, Seunghyun et al. CORD: A Consolidated Receipt Dataset for Post-OCR Parsing. Workshop NeurIPS, 2019. Disponível em: https://openreview.net/forum?id=SJl3z659UH. Dataset oficial: https://huggingface.co/datasets/naver-clova-ix/cord-v1. Repositório/licença: https://github.com/clovaai/cord. Acesso em: 12 ago. 2026.",
        "QWEN TEAM. Qwen3-VL Technical Report. arXiv:2511.21631. Modelo derivado 4-bit e snapshot do piloto: https://huggingface.co/unsloth/Qwen3-VL-4B-Instruct-unsloth-bnb-4bit/tree/24b9da6f9f8fddac102e2240fa0d073f98c65b75. Acesso em: 12 ago. 2026.",
        "SMITH, Ray. An Overview of the Tesseract OCR Engine. ICDAR, 2007. DOI: 10.1109/ICDAR.2007.4376991.",
        "HUANG, Zheng et al. ICDAR2019 Competition on Scanned Receipt OCR and Information Extraction. DOI: 10.1109/ICDAR.2019.00244.",
        "JAUME, Guillaume; EKLUND, Henrik; THIRAN, Jean-Philippe. FUNSD. ICDAR Workshops, 2019. DOI: 10.1109/ICDARW.2019.10029.",
        "ŠIMSA, Štěpán et al. DocILE Benchmark. 2023. DOI: 10.1007/978-3-031-41679-8_9.",
        "HUANG, Yupan et al. LayoutLMv3. ACM Multimedia, 2022. DOI: 10.1145/3503161.3548112.",
        "KIM, Geewook et al. OCR-free Document Understanding Transformer (Donut). ECCV, 2022. DOI: 10.1007/978-3-031-19815-1_29.",
    ]
    for ref in refs:
        last, _ = insert_paragraph_after(last, ref, "normal")

    # Conservative formatting for inserted content and tables.
    for p_ in doc.paragraphs:
        if p_.style.name == "normal":
            p_.paragraph_format.space_after = Pt(6)
            p_.paragraph_format.line_spacing = 1.15
    doc.core_properties.title = "TCC Neilton MBA USP 2026 — cópia de revisão com piloto CORD-v1"
    doc.core_properties.comments = "Cópia de revisão; original preservado. Resultados do piloto exploratório separados do protocolo confirmatório futuro."
    doc.save(str(TARGET))
    print(TARGET)


if __name__ == "__main__":
    build()
