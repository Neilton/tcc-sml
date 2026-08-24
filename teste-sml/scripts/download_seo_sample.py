#!/usr/bin/env python3
"""Baixa uma pequena amostra acadêmica de artigos como Markdown."""

from __future__ import annotations

import json
import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "seo" / "samples"
TARGET = 100
SOURCES = [
    ("mdn-accessibility", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Accessibility/What_is_accessibility", "open", "CC-BY-SA-2.5-or-later"),
    ("govuk-passport-documents", "https://www.gov.uk/apply-first-adult-passport/what-documents-you-need-to-apply", "open", "OGL-3.0"),
    ("wikipedia-seo-pt", "https://pt.wikipedia.org/wiki/Otimiza%C3%A7%C3%A3o_para_motores_de_busca", "open", "CC-BY-SA"),
    ("wikivoyage-sao-paulo", "https://pt.wikivoyage.org/wiki/S%C3%A3o_Paulo", "open", "CC-BY-SA"),
    ("owid-artificial-intelligence", "https://ourworldindata.org/artificial-intelligence", "open", "verify-page-and-third-party-data"),
    ("nasa-black-holes", "https://science.nasa.gov/universe/black-holes/", "open", "public-domain-with-exceptions"),
    ("openstax-research-process", "https://openstax.org/books/writing-guide/pages/13-5-research-process-making-notes-synthesizing-information-and-keeping-a-research-log", "open", "CC-BY-4.0"),
    ("european-green-deal", "https://commission.europa.eu/strategy-and-policy/priorities-2019-2024/european-green-deal_en", "open", "European-Commission-reuse-policy"),
    ("ahrefs-blog-seo", "https://ahrefs.com/blog/blog-seo/", "benchmark", "copyrighted-academic-sample"),
    ("semrush-what-is-seo", "https://www.semrush.com/blog/what-is-seo/", "benchmark", "copyrighted-academic-sample"),
    ("hubspot-seo", "https://blog.hubspot.com/marketing/seo-tips", "benchmark", "copyrighted-academic-sample"),
    ("moz-beginners-guide", "https://moz.com/beginners-guide-to-seo", "benchmark", "copyrighted-academic-sample"),
    ("backlinko-seo", "https://backlinko.com/seo-this-year", "benchmark", "copyrighted-academic-sample"),
    ("search-engine-land-seo", "https://searchengineland.com/what-is-seo-guide-updated-392875", "benchmark", "copyrighted-academic-sample"),
    ("nerdwallet-budget", "https://www.nerdwallet.com/article/finance/how-to-budget", "benchmark", "copyrighted-academic-sample"),
    ("investopedia-compound-interest", "https://www.investopedia.com/terms/c/compoundinterest.asp", "benchmark", "copyrighted-academic-sample"),
    ("healthline-water", "https://www.healthline.com/nutrition/how-much-water-should-you-drink-per-day", "benchmark", "copyrighted-academic-sample"),
    ("wirecutter-password-managers", "https://www.nytimes.com/wirecutter/reviews/best-password-managers/", "benchmark", "copyrighted-academic-sample"),
    ("zapier-automate-chatgpt", "https://zapier.com/blog/automate-chatgpt/", "benchmark", "copyrighted-academic-sample"),
    ("shopify-start-business", "https://www.shopify.com/blog/how-to-start-a-business-using-ai", "benchmark", "copyrighted-academic-sample"),
    ("atlassian-ai-productivity", "https://www.atlassian.com/blog/ai-at-work/playbook-for-leveraging-ai-to-accelerate-productivity", "benchmark", "copyrighted-academic-sample"),
    ("techcrunch-ai", "https://techcrunch.com/category/artificial-intelligence/", "benchmark", "copyrighted-academic-sample"),
    ("siege-content-strategy", "https://www.siegemedia.com/seo/content-strategy", "benchmark", "copyrighted-academic-sample"),
    ("animalz-quality-content", "https://www.animalz.co/blog/quality-content", "benchmark", "copyrighted-academic-sample"),
    ("ipullrank-insights", "https://ipullrank.com/", "benchmark", "copyrighted-academic-sample"),
    ("omniscient-content-strategy", "https://beomniscient.com/blog/kitchen-side-content-strategy/", "benchmark", "copyrighted-academic-sample"),
    ("orainti-ai-search-checklist", "https://www.aleydasolis.com/en/ai-search/ai-search-optimization-checklist/", "benchmark", "copyrighted-academic-sample"),
    ("rdstation-seo", "https://www.rdstation.com/blog/marketing/o-que-e-seo/", "benchmark", "copyrighted-academic-sample"),
    ("conversion-seo", "https://www.conversion.com.br/blog/o-que-e-seo/", "benchmark", "copyrighted-academic-sample"),
    ("rockcontent-seo", "https://rockcontent.com/br/blog/o-que-e-seo/", "benchmark", "copyrighted-academic-sample"),
    ("agencia-mestre-blog", "https://www.agenciamestre.com/blog/", "benchmark", "copyrighted-academic-sample"),
    ("organica-seo", "https://www.organicadigital.com/blog/seo-no-marketing-digital", "benchmark", "copyrighted-academic-sample"),
    ("canva-content-strategy", "https://www.canva.com/learn/content-marketing-strategy/", "benchmark", "copyrighted-academic-sample"),
    ("buffer-blog-growth", "https://buffer.com/resources/buffer-blog-one-million/", "benchmark", "copyrighted-academic-sample"),
    ("wise-blog", "https://wise.com/gb/blog/", "benchmark", "copyrighted-academic-sample"),
    ("pinterest-business-blog", "https://business.pinterest.com/blog/", "benchmark", "copyrighted-academic-sample"),
]


def canonical_url(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(query="", fragment="").geturl().rstrip("/")


def slug_for_url(url: str) -> str:
    parsed = urlparse(url)
    host = (parsed.hostname or "site").removeprefix("www.").split(".")[0]
    tail = parsed.path.strip("/").split("/")[-1] or "home"
    tail = re.sub(r"[^a-zA-Z0-9-]+", "-", tail).strip("-")[:48] or "page"
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]  # noqa: S324 - identificador, não segurança
    return f"{host}-{tail}-{digest}"


def discover_article_links(html: str, base_url: str) -> list[str]:
    """Descobre páginas editoriais do mesmo domínio sem rastrear o site inteiro."""
    soup = BeautifulSoup(html, "html.parser")
    candidates = soup.find_all("article") + soup.find_all("main")
    root = max(candidates, key=lambda node: len(node.get_text(" ", strip=True))) if candidates else soup.body
    if root is None:
        return []
    base_host = (urlparse(base_url).hostname or "").removeprefix("www.")
    blocked = ("privacy", "terms", "login", "signup", "account", "contact", "author", "category", "tag", "search", "newsletter", "pricing")
    found: list[str] = []
    for link in root.find_all("a", href=True):
        text = link.get_text(" ", strip=True)
        url = canonical_url(urljoin(base_url, link["href"]))
        parsed = urlparse(url)
        host = (parsed.hostname or "").removeprefix("www.")
        path = parsed.path.lower()
        if (
            host != base_host
            or len(text) < 18
            or url == canonical_url(base_url)
            or any(word in path for word in blocked)
            or path.endswith((".jpg", ".jpeg", ".png", ".svg", ".gif", ".pdf", ".zip"))
            or path.count("/") < 2
            or url in found
        ):
            continue
        found.append(url)
    return found[:8]


def html_to_markdown(html: str, base_url: str) -> tuple[str, str]:
    """Extrai o conteúdo principal preservando a estrutura Markdown básica."""
    soup = BeautifulSoup(html, "html.parser")
    title = (soup.title.get_text(" ", strip=True) if soup.title else "Sem título")
    candidates = soup.find_all("article") + soup.find_all("main")
    root = max(candidates, key=lambda node: len(node.get_text(" ", strip=True))) if candidates else soup.body
    if root is None:
        raise ValueError("HTML sem conteúdo")

    for node in root.select("script, style, nav, footer, header, aside, form, svg, noscript"):
        node.decompose()
    for node in root.find_all("a"):
        text = node.get_text(" ", strip=True)
        href = node.get("href")
        node.replace_with(f"[{text}]({urljoin(base_url, href)})" if text and href else text)
    for tag, marker in (("strong", "**"), ("b", "**"), ("em", "*"), ("i", "*")):
        for node in root.find_all(tag):
            node.replace_with(f"{marker}{node.get_text(' ', strip=True)}{marker}")
    for node in root.find_all("code"):
        node.replace_with(f"`{node.get_text(' ', strip=True)}`")
    for node in root.find_all("br"):
        node.replace_with("\n")
    for node in root.find_all("pre"):
        node.replace_with(f"\n```\n{node.get_text(chr(10), strip=True)}\n```\n")
    for level in range(1, 7):
        for node in root.find_all(f"h{level}"):
            node.replace_with(f"\n{'#' * level} {node.get_text(' ', strip=True)}\n")
    for node in root.find_all("li"):
        node.replace_with(f"\n- {node.get_text(' ', strip=True)}")
    for node in root.find_all("blockquote"):
        lines = node.get_text("\n", strip=True).splitlines()
        node.replace_with("\n" + "\n".join(f"> {line}" for line in lines) + "\n")
    for node in root.find_all("p"):
        node.replace_with(f"\n{node.get_text(' ', strip=True)}\n")

    # ponytail: extração heurística; adotar trafilatura só se boilerplate/JS virar problema medido.
    markdown = root.get_text("\n")
    markdown = re.sub(r"[ \t]+", " ", markdown)
    markdown = re.sub(r"\n[ \t]+", "\n", markdown)
    markdown = re.sub(r"\n{3,}", "\n\n", markdown).strip()
    if len(markdown) < 500:
        raise ValueError("conteúdo extraído muito curto")
    return title, markdown


def download(source: tuple[str, str, str, str]) -> dict[str, object]:
    slug, url, usage, license_name = source
    collected_at = datetime.now(timezone.utc).isoformat()
    try:
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": "teste-sml-academic-research/1.0"},
        )
        response.raise_for_status()
        links = discover_article_links(response.text, response.url)
        title, markdown = html_to_markdown(response.text, response.url)
        directory = OUT / usage
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{slug}.md"
        front_matter = {
            "title": title,
            "source_url": response.url,
            "collected_at": collected_at,
            "usage": "training_with_attribution" if usage == "open" else "academic_benchmark_only",
            "license": license_name,
        }
        metadata = "\n".join(f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in front_matter.items())
        path.write_text(f"---\n{metadata}\n---\n\n{markdown}\n", encoding="utf-8")
        return {**front_matter, "status": "ok", "file": str(path.relative_to(ROOT)), "characters": len(markdown), "_links": links}
    except Exception as exc:  # noqa: BLE001 - uma fonte não deve interromper as demais
        return {
            "source_url": url,
            "collected_at": collected_at,
            "usage": usage,
            "license": license_name,
            "status": "error",
            "error": str(exc),
        }


def main() -> None:
    title, sample = html_to_markdown("<main><h1>Título</h1><p>" + "texto " * 100 + "</p></main>", "https://example.com")
    assert title == "Sem título" and sample.startswith("# Título")
    assert discover_article_links("<main><a href='/blog/artigo-completo'>Artigo editorial completo</a></main>", "https://example.com") == ["https://example.com/blog/artigo-completo"]
    OUT.mkdir(parents=True, exist_ok=True)
    seen = {canonical_url(source[1]) for source in SOURCES}
    queue: list[tuple[str, str, str, str]] = []

    def enqueue(source: tuple[str, str, str, str], result: dict[str, object]) -> None:
        for url in result.get("_links", []):
            canonical = canonical_url(str(url))
            if canonical not in seen:
                seen.add(canonical)
                queue.append((slug_for_url(canonical), canonical, source[2], source[3]))

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(download, SOURCES))
        for source, result in zip(SOURCES, results):
            enqueue(source, result)
        cursor = 0
        while sum(row["status"] == "ok" for row in results) < TARGET and cursor < len(queue):
            needed = TARGET - sum(row["status"] == "ok" for row in results)
            batch = queue[cursor:cursor + needed]
            cursor += len(batch)
            downloaded = list(pool.map(download, batch))
            results.extend(downloaded)
            for source, result in zip(batch, downloaded):
                enqueue(source, result)

    manifest = [
        {key: value for key, value in row.items() if not key.startswith("_")}
        for row in results
    ]
    (OUT / "index.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in manifest),
        encoding="utf-8",
    )
    successes = sum(row["status"] == "ok" for row in results)
    print(f"[OK] {successes}/{TARGET} páginas em {OUT.relative_to(ROOT)}")
    for row in results:
        if row["status"] == "error":
            print(f"[aviso] {row['source_url']}: {row['error']}")


if __name__ == "__main__":
    main()
