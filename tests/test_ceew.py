from ceewcast.sources import Ceew, parse_publication

NEW = """<div class="upper"><div class="report">REPORT</div>
<div class="field-name-field-tittle">How Are Plants Performing?</div><div class="field-name-field-subtittle">Evidence from Rural Grids</div>
<div class="date">18 December, 2026 | <a href="/research/x">Power Markets</a></div>
<a href="https://www.ceew.in/sites/default/files/annexure.pdf">Download Annexure</a>
<a href="https://elsewhere.org/a.pdf">Download Study</a>
<a href="/sites/default/files/study.pdf">Download Study</a></div>"""
OLD = """<div class="sharetextcls"><em>Issue Brief</em><h1 class="pubdtl-head"><span>Greening New Pastures</span></h1>
<h2 class="pubdtl-subhead"></h2><p class="f14"><strong>A B</strong> September 2019 | Finance</p></div>
<a href="/sites/default/files/old.pdf">Download PDF</a>"""


def test_both_page_designs():
    r = parse_publication("k", "https://www.ceew.in/publications/k", NEW)
    assert (r.title, r.kind, r.date) == ("How Are Plants Performing? Evidence from Rural Grids", "report", "2026-12")
    assert r.pdf_url == "https://www.ceew.in/sites/default/files/study.pdf"
    r = parse_publication("k", "https://www.ceew.in/publications/k", OLD)
    assert (r.title, r.kind, r.date, r.pdf_url[-7:]) == ("Greening New Pastures", "issue brief", "2019-09", "old.pdf")


def test_keys():
    assert Ceew.key("https://www.ceew.in/publications/Some-Report") == "some-report"
    assert Ceew.key("https://www.ceew.in/gfc/publications/x") == "gfc-x"
    assert Ceew.key("https://www.ceew.in/publications/page/2") is None
    assert Ceew.key("https://www.ceew.in/blogs/x") is None
