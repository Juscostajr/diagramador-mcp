import re

FORBIDDEN_WRAPPER_TAGS = re.compile(
    r"</?(?:!DOCTYPE|html|head|body)\b[^>]*>",
    flags=re.IGNORECASE,
)
STYLE_BLOCK_PATTERN = re.compile(
    r"<style\b[^>]*>.*?</style>",
    flags=re.IGNORECASE | re.DOTALL,
)
SCRIPT_TAG_PATTERN = re.compile(
    r"<script\b[^>]*>.*?</script>",
    flags=re.IGNORECASE | re.DOTALL,
)
INLINE_EVENT_HANDLER = re.compile(
    r'\s+on[a-z]+\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)',
    flags=re.IGNORECASE,
)


def sanitize_ava_html(raw_html: str) -> str:
    """Remove tags estruturais proibidas e sanitiza vetores inseguros para AVAs."""
    cleaned = FORBIDDEN_WRAPPER_TAGS.sub("", raw_html)
    cleaned = STYLE_BLOCK_PATTERN.sub("", cleaned)
    cleaned = SCRIPT_TAG_PATTERN.sub("", cleaned)
    cleaned = INLINE_EVENT_HANDLER.sub("", cleaned)
    return cleaned.strip()


def audit_ava_html(html_content: str) -> dict:
    """Audita regras de compatibilidade AVA antes da publicação."""
    issues: list[str] = []

    if FORBIDDEN_WRAPPER_TAGS.search(html_content):
        issues.append("Contém tags estruturais proibidas (html, head, body ou DOCTYPE).")
    if STYLE_BLOCK_PATTERN.search(html_content):
        issues.append("Contém tag <style>; todo CSS deve ser inline.")
    if re.search(r'\bclass\s*=\s*["\']', html_content, flags=re.IGNORECASE):
        issues.append("Contém atributo class=; AVAs costumam sobrescrever classes externas.")
    if "<svg" in html_content.lower() and not re.search(r"<svg[^>]*\bwidth=", html_content, re.I):
        issues.append("SVG detectado sem atributo width explícito.")

    return {
        "valido": len(issues) == 0,
        "total_problemas": len(issues),
        "problemas": issues,
    }
