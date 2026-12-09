import re

from lxml import html as lxml_html

ODOO_WORD = re.compile(r"\bodoo\b", re.IGNORECASE)


def visible_text(html):
    """The text a reader sees: the page text (no scripts or styles) and the alt, title and placeholder texts."""
    doc = lxml_html.fromstring(html)
    for node in doc.xpath("//script|//style"):
        node.drop_tree()
    attrs = doc.xpath("//@alt|//@title|//@placeholder|//@aria-label")
    return " ".join(" ".join([doc.text_content(), *attrs]).split())


def odoo_marks(html):
    """The Odoo brand a page or a rendered email shows (REQ-3): each visible "Odoo" word and each odoo.com link."""
    doc = lxml_html.fromstring(html)
    links = [href for href in doc.xpath("//@href|//@src") if "odoo.com" in href.lower()]
    return ODOO_WORD.findall(visible_text(html)) + links
