PAGE_METADATA_KEY = "x-amz-bedrock-kb-document-page-number"


def _generated_fragment(block: dict) -> str | None:
    part = (block.get("generatedResponsePart") or {}).get("textResponsePart") or {}
    return part.get("text") or None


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
            uri = (ref.get("location") or {}).get("s3Location", {}).get("uri")
            text = (ref.get("content") or {}).get("text")
            if not uri or not text:
                continue

            raw_page = (ref.get("metadata") or {}).get(PAGE_METADATA_KEY)
            page = int(raw_page) if raw_page is not None else None

            citation = by_key.get((uri, page))
            if citation is None:
                citation = {
                    "text": text,
                    "source": uri.rsplit("/", 1)[-1],
                    "page": page,
                    "uri": uri,
                    "supports": [],
                }
                by_key[(uri, page)] = citation
                citations.append(citation)

            if fragment and fragment not in citation["supports"]:
                citation["supports"].append(fragment)

    return citations
