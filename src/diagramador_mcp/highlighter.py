import html
from pygments import lex
from pygments.lexers import get_lexer_by_name, guess_lexer
from pygments.token import Comment, Keyword, Literal, Name, Operator
from pygments.util import ClassNotFound

DARCULA_STYLES = {
    "keyword": "color: #cc7832; font-weight: bold;",
    "function": "color: #ffc66d;",
    "string": "color: #6a8759;",
    "comment": "color: #808080; font-style: italic;",
    "number": "color: #6897bb;",
}


def _resolve_style(ttype) -> str | None:
    if ttype in Keyword or ttype in Operator.Word:
        return DARCULA_STYLES["keyword"]
    if ttype in Name.Function or ttype in Name.Class or ttype in Name.Decorator:
        return DARCULA_STYLES["function"]
    if ttype in Literal.String:
        return DARCULA_STYLES["string"]
    if ttype in Comment:
        return DARCULA_STYLES["comment"]
    if ttype in Literal.Number:
        return DARCULA_STYLES["number"]
    return None


def highlight_darcula_inline(code: str, language: str = "python") -> str:
    """Converte código-fonte em HTML com spans 100% inline na paleta Darcula."""
    try:
        lexer = get_lexer_by_name(language.lower().strip())
    except ClassNotFound:
        try:
            lexer = guess_lexer(code)
        except ClassNotFound:
            return html.escape(code)

    chunks: list[str] = []
    for ttype, value in lex(code, lexer):
        escaped = html.escape(value)
        style = _resolve_style(ttype)
        if style and value.strip():
            chunks.append(f'<span style="{style}">{escaped}</span>')
        else:
            chunks.append(escaped)

    return "".join(chunks).rstrip("\n")
