from urllib.parse import urlsplit

PAGE_METADATA_KEY = "x-amz-bedrock-kb-document-page-number"


def _generated_fragment(block: dict) -> str | None:
    part = (block.get("generatedResponsePart") or {}).get("textResponsePart") or {}
    return part.get("text") or None


def describe_location(location: dict | None) -> tuple[str, str, str | None] | None:
    """Devuelve `(uri, source, url)` de una ubicación S3 o web; `None` si es otra cosa.

    `url` solo se rellena con http/https y host, para que el frontend nunca
    enlace un `javascript:` ni otros esquemas.
    """
    location = location or {}
    s3_uri = (location.get("s3Location") or {}).get("uri")
    if s3_uri:
        return s3_uri, s3_uri.rsplit("/", 1)[-1], None

    web_url = (location.get("webLocation") or {}).get("url")
    if not web_url:
        return None
    try:
        parts = urlsplit(web_url)
        host = parts.hostname
        port = parts.port
    except ValueError:  # URL malformada (p. ej. IPv6 sin cerrar): sin host, sin enlace
        return web_url, web_url, None
    if not host:
        return web_url, web_url, None
    if ":" in host:  # IPv6: hostname viene sin corchetes
        host = f"[{host}]"
    label = host if port is None else f"{host}:{port}"
    source = (label + parts.path).rstrip("/")
    url = web_url if parts.scheme in ("http", "https") else None
    return web_url, source, url


def parse_citations(response: dict) -> list[dict]:
    """Una cita por documento y página, en orden de primera aparición.

    `supports` guarda los textos de la respuesta que respalda cada cita, para
    que el frontend coloque las marcas buscándolos (las posiciones `span` de
    Bedrock se desplazan y no son fiables).
    """
    citations: list[dict] = []
    by_key: dict[tuple[str, int | None], dict] = {}

    for block in response.get("citations") or []:
        fragment = _generated_fragment(block)
        for ref in block.get("retrievedReferences") or []:
            described = describe_location(ref.get("location"))
            text = (ref.get("content") or {}).get("text")
            if described is None or not text:
                continue
            uri, source, url = described

            raw_page = (ref.get("metadata") or {}).get(PAGE_METADATA_KEY)
            page = int(raw_page) if raw_page is not None else None

            citation = by_key.get((uri, page))
            if citation is None:
                citation = {
                    "text": text,
                    "source": source,
                    "page": page,
                    "uri": uri,
                    "url": url,
                    "supports": [],
                }
                by_key[(uri, page)] = citation
                citations.append(citation)

            if fragment and fragment not in citation["supports"]:
                citation["supports"].append(fragment)

    return citations
