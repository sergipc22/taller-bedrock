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
