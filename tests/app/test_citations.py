from taller.citations import parse_citations

PAGE_KEY = "x-amz-bedrock-kb-document-page-number"


def reference(uri, page=None, text="texto del fragmento"):
    metadata = {PAGE_KEY: page} if page is not None else {}
    return {
        "content": {"text": text},
        "location": {"type": "S3", "s3Location": {"uri": uri}},
        "metadata": metadata,
    }


def block(fragment, *references):
    return {
        "generatedResponsePart": {"textResponsePart": {"text": fragment}},
        "retrievedReferences": list(references),
    }


def test_source_is_filename_after_last_slash():
    uri = "s3://bucket/docs/manual.pdf"
    (citation,) = parse_citations({"citations": [block("a", reference(uri, page=2))]})

    assert citation["source"] == "manual.pdf"
    assert citation["uri"] == uri
    assert citation["page"] == 2


def test_page_is_none_without_metadata():
    (citation,) = parse_citations({"citations": [block("a", reference("s3://b/x.pdf"))]})

    assert citation["page"] is None


def test_parse_citations_groups_by_document_and_page():
    uri = "s3://b/x.pdf"
    response = {
        "citations": [
            block("frase uno", reference(uri, page=3)),
            block("frase dos", reference(uri, page=3), reference(uri, page=4)),
            block("frase uno", reference(uri, page=3)),
        ]
    }

    page3, page4 = parse_citations(response)

    assert (page3["page"], page4["page"]) == (3, 4)
    assert page3["supports"] == ["frase uno", "frase dos"]
    assert page4["supports"] == ["frase dos"]


def test_empty_and_malformed_responses_yield_nothing():
    assert parse_citations({}) == []
    assert parse_citations({"citations": [{"retrievedReferences": [{}]}]}) == []


def web_reference(url, text="texto del fragmento"):
    return {
        "content": {"text": text},
        "location": {"type": "WEB", "webLocation": {"url": url}},
        "metadata": {},
    }


def test_s3_citation_has_no_url():
    (citation,) = parse_citations({"citations": [block("a", reference("s3://b/x.pdf"))]})

    assert citation["url"] is None


def test_web_citation_source_is_host_and_path():
    url = "https://portal.edu.gva.es/iesperemaria/secretaria/?a=1#x"
    (citation,) = parse_citations({"citations": [block("a", web_reference(url))]})

    assert citation["source"] == "portal.edu.gva.es/iesperemaria/secretaria"
    assert citation["uri"] == url
    assert citation["url"] == url


def test_web_root_source_is_host():
    (citation,) = parse_citations({"citations": [block("a", web_reference("https://example.com/"))]})

    assert citation["source"] == "example.com"


def test_javascript_url_is_not_linked():
    for url in ("javascript:alert(1)", "data:text/html,x", "example.com/sin-esquema"):
        (citation,) = parse_citations({"citations": [block("a", web_reference(url))]})

        assert citation["url"] is None, url


def test_mixed_s3_and_web_keep_order():
    response = {
        "citations": [
            block("a", reference("s3://b/x.pdf")),
            block("b", web_reference("https://example.com/p")),
        ]
    }

    citations = parse_citations(response)

    assert [c["source"] for c in citations] == ["x.pdf", "example.com/p"]


def test_same_web_url_groups_into_one_citation():
    url = "https://example.com/p"
    response = {"citations": [block("a", web_reference(url)), block("b", web_reference(url))]}

    (citation,) = parse_citations(response)

    assert citation["supports"] == ["a", "b"]


def test_unknown_location_type_is_skipped():
    ref = {
        "content": {"text": "t"},
        "location": {"type": "CONFLUENCE", "confluenceLocation": {"url": "https://x"}},
    }

    assert parse_citations({"citations": [block("a", ref)]}) == []


def test_malformed_web_url_does_not_break_parsing():
    url = "http://[::1/x"
    (citation,) = parse_citations({"citations": [block("a", web_reference(url))]})

    assert citation["source"] == url
    assert citation["uri"] == url
    assert citation["url"] is None


def test_web_source_hides_credentials_and_keeps_port():
    url = "https://user:pw@host.example:8080/a/"
    (citation,) = parse_citations({"citations": [block("a", web_reference(url))]})

    assert citation["source"] == "host.example:8080/a"
    assert citation["uri"] == url
    assert citation["url"] == url
