from diagramador_mcp.sanitizer import audit_ava_html, sanitize_ava_html


def test_sanitize_removes_forbidden_wrappers_and_vectors():
    raw = (
        "<!DOCTYPE html>\n"
        "<html><head><style>body { color: red; }</style></head>"
        '<body onload="evil()">'
        '<div style="color:#fff;" onclick=\'steal()\'>Conteúdo Seguro</div>'
        "<script>window.alert('xss')</script>"
        "</body></html>"
    )
    cleaned = sanitize_ava_html(raw)
    assert "<!DOCTYPE" not in cleaned
    assert "<html" not in cleaned
    assert "<head" not in cleaned
    assert "<body" not in cleaned
    assert "<style" not in cleaned
    assert "<script" not in cleaned
    assert "onload=" not in cleaned
    assert "onclick=" not in cleaned
    assert '<div style="color:#fff;">Conteúdo Seguro</div>' == cleaned


def test_audit_detects_css_classes_and_unsized_svg():
    bad_html = '<div class="card"><svg viewBox="0 0 24 24"><path d="M0 0"/></svg></div>'
    report = audit_ava_html(bad_html)
    assert report["valido"] is False
    assert report["total_problemas"] == 2
    assert any("class=" in p for p in report["problemas"])
    assert any("width" in p for p in report["problemas"])


def test_audit_approves_valid_inline_html_with_sized_svg():
    good_html = (
        '<div style="background:#0f172a;padding:16px;">'
        '<svg width="24" height="24" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/></svg>'
        "</div>"
    )
    report = audit_ava_html(good_html)
    assert report == {"valido": True, "total_problemas": 0, "problemas": []}
