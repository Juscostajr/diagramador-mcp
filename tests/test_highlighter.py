from diagramador_mcp.highlighter import highlight_darcula_inline


def test_python_darcula_tokens():
    code = (
        "# Calcula imposto\n"
        "def calcular(valor: float) -> float:\n"
        '    if valor > 100:\n'
        '        return "isento"\n'
    )
    rendered = highlight_darcula_inline(code, "python")
    assert "color: #808080; font-style: italic;" in rendered  # comentário
    assert "color: #cc7832; font-weight: bold;" in rendered  # def, if, return
    assert "color: #ffc66d;" in rendered  # calcular
    assert "color: #6897bb;" in rendered  # 100
    assert "color: #6a8759;" in rendered  # "isento"


def test_sql_darcula_keywords_and_strings():
    sql = "SELECT id, nome FROM usuarios WHERE status = 'ATIVO' LIMIT 10;"
    rendered = highlight_darcula_inline(sql, "sql")
    assert "color: #cc7832; font-weight: bold;" in rendered
    assert "color: #6a8759;" in rendered
    assert "color: #6897bb;" in rendered


def test_escapes_html_entities_inside_code():
    malicious = 'const tpl = "<script>alert(1)</script> & <div>";'
    rendered = highlight_darcula_inline(malicious, "javascript")
    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered
    assert "&amp;" in rendered


def test_unknown_language_graceful_fallback():
    plain = "chave_customizada => 42 <tag>"
    rendered = highlight_darcula_inline(plain, "linguagem_inexistente_xyz")
    assert "&lt;tag&gt;" in rendered
