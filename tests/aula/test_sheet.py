from aula.alta import StudentCredentials
from aula.sheet import render_sheets

URL = "https://452654868747.signin.aws.amazon.com/console"


def creds(n):
    return [StudentCredentials(f"u{i}", "p<&>", f"AK{i}", f"SK{i}", f"s3://b/u{i}/") for i in range(n)]


def test_one_page_per_student():
    html = render_sheets(creds(3), URL, "eu-central-1")
    assert html.count('<section class="hoja"') == 3


def test_contains_console_url_and_prefix():
    html = render_sheets(creds(1), URL, "eu-central-1")
    assert URL in html and "s3://b/u0/" in html and "eu-central-1" in html


def test_escapes_values():
    html = render_sheets(creds(1), URL, "eu-central-1")
    assert "p&lt;&amp;&gt;" in html and "p<&>" not in html
