import html
from .codepen_bridge import criar_pen_via_mcp
from .compilers import compile_and_host_chart, compile_and_host_diagram
from .highlighter import highlight_darcula_inline
from .schemas import (
    BlocoApostila,
    BlocoCallout,
    BlocoCitacao,
    BlocoCodigoDarcula,
    BlocoCodigoInterativo,
    BlocoDiagramaMermaid,
    BlocoDiagramaPlantUML,
    BlocoEstatistica,
    BlocoFluxoCircular,
    BlocoGrafico,
    BlocoGrid,
    BlocoObjetivos,
    BlocoPassoAPasso,
    BlocoPiramide,
    BlocoQuiz,
    BlocoResumo,
    BlocoTexto,
)


def _render_hosted_media_card(
    titulo: str,
    img_url: str,
    alt_text: str,
    rodape: str | None = None,
    badge: str = "DIAGRAMA COMPILADO",
) -> str:
    footer_html = (
        f'<div style="color:#94a3b8;font-size:12px;margin-top:12px;border-top:1px solid #334155;'
        f'padding-top:8px;">{html.escape(rodape)}</div>'
        if rodape
        else ""
    )
    return (
        '<div style="background:#1e293b;border:1px solid #334155;border-radius:12px;padding:20px;'
        'margin:25px 0;box-shadow:0 6px 18px rgba(0,0,0,0.35);font-family:\'Segoe UI\',Tahoma,sans-serif;">'
        f'<div style="color:#38bdf8;font-size:11px;font-weight:700;letter-spacing:1px;'
        f'text-transform:uppercase;margin-bottom:6px;">{html.escape(badge)}</div>'
        f'<div style="color:#f8fafc;font-size:18px;font-weight:700;margin-bottom:14px;">{html.escape(titulo)}</div>'
        '<div style="background:#0f172a;border:1px solid #334155;border-radius:8px;padding:12px;text-align:center;">'
        f'<img src="{html.escape(img_url, quote=True)}" alt="{html.escape(alt_text, quote=True)}" '
        'style="max-width:100%;height:auto;display:inline-block;border-radius:6px;" />'
        "</div>"
        f"{footer_html}"
        "</div>"
    )


async def render_componente_async(bloco: BlocoApostila) -> str:
    if isinstance(bloco, BlocoDiagramaMermaid):
        url = await compile_and_host_diagram("mermaid", bloco.codigo_mermaid, bloco.formato)
        return _render_hosted_media_card(
            titulo=bloco.titulo,
            img_url=url,
            alt_text=f"Diagrama Mermaid: {bloco.titulo}",
            rodape=bloco.legenda,
            badge="📐 DIAGRAMA MERMAID",
        )

    if isinstance(bloco, BlocoDiagramaPlantUML):
        url = await compile_and_host_diagram("plantuml", bloco.codigo_plantuml, bloco.formato)
        return _render_hosted_media_card(
            titulo=bloco.titulo,
            img_url=url,
            alt_text=f"Diagrama PlantUML: {bloco.titulo}",
            rodape=bloco.legenda,
            badge="🏛️ DIAGRAMA PLANTUML",
        )

    if isinstance(bloco, BlocoGrafico):
        url = await compile_and_host_chart(bloco)
        return _render_hosted_media_card(
            titulo=bloco.titulo,
            img_url=url,
            alt_text=f"Gráfico: {bloco.titulo}",
            rodape=f"Fonte: {bloco.fonte}",
            badge="📊 VISUALIZAÇÃO ANALÍTICA",
        )

    if isinstance(bloco, BlocoCodigoInterativo):
        pen_id = bloco.pen_id
        if not pen_id and bloco.usar_mcp_codepen:
            pen_id = await criar_pen_via_mcp(bloco.titulo, bloco.html, bloco.css, bloco.js)

        if pen_id:
            embed_url = (
                f"https://codepen.io/embed/{html.escape(pen_id)}"
                "?default-tab=&editable=true&theme-id=dark"
            )
            return (
                '<div style="background:#0f172a;border:1px solid #334155;border-radius:12px;padding:20px;margin:25px 0;">'
                '<div style="color:#4ade80;font-size:11px;font-weight:700;letter-spacing:1px;'
                'text-transform:uppercase;margin-bottom:6px;">🧪 LABORATÓRIO INTERATIVO • CODEPEN 2.0</div>'
                f'<div style="color:#f8fafc;font-size:18px;font-weight:700;margin-bottom:8px;">{html.escape(bloco.titulo)}</div>'
                f'<p style="color:#cbd5e1;font-size:14px;margin:0 0 14px 0;">{bloco.instrucoes}</p>'
                f'<iframe height="{bloco.altura_px}" style="width:100%;border:1px solid #334155;border-radius:8px;" '
                f'scrolling="no" title="{html.escape(bloco.titulo, quote=True)}" src="{embed_url}" '
                'frameborder="no" loading="lazy" allowtransparency="true" allowfullscreen="true"></iframe>'
                "</div>"
            )

        # Fallback sandbox interativo com editor + execução ao vivo em srcdoc
        full_doc = (
            f"<!DOCTYPE html><html><head><style>{bloco.css}</style></head>"
            f"<body>{bloco.html}<script>{bloco.js}</script></body></html>"
        )
        escaped_srcdoc = html.escape(full_doc, quote=True)
        escaped_editor = html.escape(full_doc)
        return (
            '<div style="background:#0f172a;border:1px solid #334155;border-radius:12px;padding:20px;margin:25px 0;">'
            '<div style="color:#38bdf8;font-size:11px;font-weight:700;letter-spacing:1px;'
            'text-transform:uppercase;margin-bottom:6px;">🧪 LABORATÓRIO INTERATIVO • SANDBOX AVA</div>'
            f'<div style="color:#f8fafc;font-size:18px;font-weight:700;margin-bottom:8px;">{html.escape(bloco.titulo)}</div>'
            f'<p style="color:#cbd5e1;font-size:14px;margin:0 0 14px 0;">{bloco.instrucoes}</p>'
            '<div style="margin-bottom:10px;">'
            '<button type="button" onclick="var p=this.parentNode.parentNode;p.querySelector(\'iframe\').srcdoc=p.querySelector(\'textarea\').value;" '
            'style="background:#22c55e;color:#052e16;border:none;padding:8px 14px;border-radius:6px;font-weight:700;cursor:pointer;margin-right:8px;">▶ Executar Simulação</button>'
            '<button type="button" onclick="var p=this.parentNode.parentNode;var t=p.querySelector(\'textarea\');t.value=t.defaultValue;p.querySelector(\'iframe\').srcdoc=t.defaultValue;" '
            'style="background:#334155;color:#f8fafc;border:none;padding:8px 14px;border-radius:6px;font-weight:600;cursor:pointer;">↺ Restaurar Original</button>'
            "</div>"
            '<textarea spellcheck="false" style="width:100%;height:170px;background:#1e293b;color:#a9b7c6;'
            'border:1px solid #334155;border-radius:8px;padding:12px;font-family:Consolas,monospace;font-size:13px;'
            f'margin-bottom:12px;box-sizing:border-box;">{escaped_editor}</textarea>'
            f'<iframe srcdoc="{escaped_srcdoc}" style="width:100%;height:{bloco.altura_px}px;'
            'border:1px solid #334155;border-radius:8px;background:#1e293b;" sandbox="allow-scripts"></iframe>'
            "</div>"
        )

    if isinstance(bloco, BlocoCodigoDarcula):
        highlighted = highlight_darcula_inline(bloco.codigo, bloco.linguagem)
        return (
            '<div style="background-color:#2b2b2b;border-radius:8px;padding:15px;margin:25px 0;'
            'font-family:\'Consolas\',\'Courier New\',monospace;box-shadow:0 4px 6px rgba(0,0,0,0.5);'
            'overflow-x:auto;border:1px solid #3c3f41;">'
            '<div style="color:#808080;font-size:12px;margin-bottom:10px;border-bottom:1px solid #3c3f41;'
            f'padding-bottom:5px;text-transform:uppercase;font-weight:bold;">{html.escape(bloco.cabecalho)}</div>'
            f'<pre style="margin:0;color:#a9b7c6;font-size:14px;line-height:1.5;white-space:pre;">{highlighted}</pre>'
            "</div>"
        )

    if isinstance(bloco, BlocoTexto):
        if bloco.tipo == "titulo_h1":
            return f'<h1 style="color:#f8fafc;font-size:28px;margin:0 0 16px 0;">{bloco.conteudo}</h1>'
        if bloco.tipo == "subtitulo_h2":
            return f'<h2 style="color:#38bdf8;font-size:22px;margin:28px 0 12px 0;">{bloco.conteudo}</h2>'
        return f'<p style="color:#e2e8f0;font-size:16px;line-height:1.7;margin:14px 0;">{bloco.conteudo}</p>'

    if isinstance(bloco, BlocoObjetivos):
        itens = "\n".join(f"  <li>{item}</li>" for item in bloco.itens)
        return (
            '<div style="background:#10243a;border-left:6px solid #38bdf8;padding:22px;'
            'border-radius:8px;margin:25px 0;font-family:\'Segoe UI\',sans-serif;">'
            f'<div style="font-size:20px;font-weight:700;color:#7dd3fc;margin-bottom:15px;">🎯 {bloco.titulo}</div>'
            f'<ul style="color:#dbeafe;line-height:1.9;font-size:16px;padding-left:25px;margin:0;">{itens}</ul>'
            "</div>"
        )

    if isinstance(bloco, BlocoCallout):
        presets = {
            "dica": ("#1a2333", "#3b82f6", "#60a5fa", "#cbd5e1", "💡 Dica Importante"),
            "alerta": ("#332715", "#f59e0b", "#fbbf24", "#cbd5e1", "⚠️ Atenção"),
            "exemplo": ("#052e16", "#22c55e", "#4ade80", "#dcfce7", "✅ Exemplo"),
            "contraexemplo": ("#3f1d1d", "#ef4444", "#f87171", "#fecaca", "❌ Contraexemplo"),
            "desafio": ("#312e81", "#818cf8", "#c7d2fe", "#ffffff", "🏆 Desafio"),
        }
        bg, border, title_color, text_color, default_title = presets[bloco.tipo]
        return (
            f'<div style="background-color:{bg};border-left:5px solid {border};padding:20px;'
            'margin:25px 0;border-radius:0 8px 8px 0;font-family:\'Segoe UI\',Tahoma,sans-serif;">'
            f'<strong style="color:{title_color};font-size:18px;display:block;margin-bottom:10px;">'
            f"{bloco.titulo or default_title}</strong>"
            f'<p style="color:{text_color};font-size:15px;line-height:1.6;margin:0;">{bloco.conteudo}</p>'
            "</div>"
        )

    if isinstance(bloco, BlocoCitacao):
        return (
            '<div style="background-color:#202024;padding:25px;margin:25px 0;border-radius:8px;'
            'text-align:center;font-family:Georgia,serif;font-style:italic;border:1px solid #323238;">'
            f'<p style="color:#a9a9b2;font-size:18px;line-height:1.6;margin:0;">"{bloco.texto}"</p>'
            f'<span style="display:block;margin-top:15px;color:#7c7c8a;font-family:\'Segoe UI\',sans-serif;'
            f'font-style:normal;font-size:14px;font-weight:600;">— {bloco.autor}</span>'
            "</div>"
        )

    if isinstance(bloco, BlocoPassoAPasso):
        rows = [
            '<div style="display:flex;align-items:flex-start;margin-bottom:18px;">'
            '<div style="min-width:42px;height:42px;background:#2563eb;border-radius:50%;color:#ffffff;'
            'display:flex;align-items:center;justify-content:center;text-align:center;line-height:42px;'
            f'font-weight:bold;">{idx}</div>'
            f'<div style="padding:10px 14px;color:#e2e8f0;line-height:1.6;">{passo}</div>'
            "</div>"
            for idx, passo in enumerate(bloco.passos, start=1)
        ]
        return f'<div style="margin:30px 0;">{"".join(rows)}</div>'

    if isinstance(bloco, BlocoGrid):
        cols = 2 if bloco.tipo == "grid_2_colunas" else 4
        w = "50%" if cols == 2 else "25%"
        sp = "18px" if cols == 2 else "16px"
        table_rows = []
        for start in range(0, len(bloco.cards), cols):
            chunk = bloco.cards[start : start + cols]
            cells = []
            for card in chunk:
                body = (
                    '<div style="background:#111827;border-radius:10px;padding:16px;'
                    f'font-family:Consolas,monospace;font-size:14px;color:#93c5fd;line-height:1.7;">{card.descricao}</div>'
                    if card.is_codigo
                    else f'<div style="font-size:14px;color:#cbd5e1;line-height:1.6;">{card.descricao}</div>'
                )
                cells.append(
                    f'<td style="width:{w};background:#1e293b;border:1px solid #334155;border-radius:12px;'
                    'padding:20px;vertical-align:top;box-shadow:0 4px 12px rgba(0,0,0,.25);">'
                    f'<div style="font-size:32px;margin-bottom:12px;">{card.icone}</div>'
                    f'<div style="font-size:18px;font-weight:700;color:#ffffff;margin-bottom:10px;">{card.titulo}</div>'
                    f"{body}</td>"
                )
            table_rows.append(f"<tr>{''.join(cells)}</tr>")
        return (
            f'<table style="width:100%;border-collapse:separate;border-spacing:{sp};'
            f'font-family:\'Segoe UI\',Tahoma,sans-serif;text-align:left;">{"".join(table_rows)}</table>'
        )

    if isinstance(bloco, BlocoPiramide):
        total = len(bloco.niveis)
        rows = [
            '<tr><td align="center">'
            f'<div style="width:{180 + idx * int(320 / max(total - 1, 1))}px;max-width:100%;background:{n.cor_fundo};'
            'color:#ffffff;padding:16px;border-radius:12px;font-size:18px;font-weight:700;'
            f'box-shadow:0 4px 10px rgba(0,0,0,.25);">{n.icone} {n.rotulo}</div>'
            "</td></tr>"
            for idx, n in enumerate(bloco.niveis)
        ]
        return (
            '<table style="width:100%;border-collapse:separate;border-spacing:0 12px;'
            f'font-family:\'Segoe UI\',Tahoma,sans-serif;">{"".join(rows)}</table>'
        )

    if isinstance(bloco, BlocoFluxoCircular):
        e0, e1, e2, e3 = bloco.etapas

        def _box(etapa) -> str:
            return (
                f'<div style="background:{etapa.cor_fundo};color:#ffffff;width:130px;padding:18px;'
                'border-radius:16px;box-shadow:0 4px 10px rgba(0,0,0,.25);text-align:center;">'
                f'<div style="font-size:30px;">{etapa.icone}</div>'
                f'<div style="font-size:16px;font-weight:bold;margin-top:8px;">{etapa.rotulo}</div>'
                "</div>"
            )

        return (
            '<table style="margin:25px auto;border-collapse:separate;border-spacing:12px;'
            'font-family:\'Segoe UI\',Tahoma,sans-serif;">'
            f'<tr><td></td><td align="center">{_box(e0)}</td><td></td></tr>'
            f'<tr><td align="center">{_box(e3)}</td>'
            '<td align="center"><div style="width:110px;height:110px;border-radius:100px;background:#1e293b;'
            'border:4px solid #3b82f6;display:flex;align-items:center;justify-content:center;'
            'font-size:38px;color:#38bdf8;font-weight:bold;">🗘</div></td>'
            f'<td align="center">{_box(e1)}</td></tr>'
            f'<tr><td></td><td align="center">{_box(e2)}</td><td></td></tr>'
            "</table>"
        )

    if isinstance(bloco, BlocoEstatistica):
        return (
            '<div style="background:#1e293b;border:1px solid #334155;border-radius:14px;padding:24px;'
            'max-width:340px;margin:25px 0;box-shadow:0 8px 20px rgba(0,0,0,.25);'
            'font-family:\'Segoe UI\',Tahoma,sans-serif;">'
            f'<div style="font-size:14px;color:#94a3b8;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px;">'
            f"📊 {bloco.categoria}</div>"
            f'<div style="font-size:46px;font-weight:700;color:#38bdf8;line-height:1;">{bloco.valor_destaque}</div>'
            f'<div style="margin-top:8px;font-size:20px;font-weight:600;color:#f8fafc;">{bloco.titulo}</div>'
            '<div style="margin-top:16px;height:8px;background:#334155;border-radius:999px;overflow:hidden;">'
            f'<div style="width:{bloco.percentual_barra}%;height:8px;background:#22c55e;border-radius:999px;"></div></div>'
            f'<div style="margin-top:14px;font-size:14px;color:#cbd5e1;line-height:1.6;">{bloco.descricao}</div>'
            "</div>"
        )

    if isinstance(bloco, BlocoQuiz):
        opts = "\n".join(f'  <li style="margin-bottom:8px;">○ {alt}</li>' for alt in bloco.alternativas)
        return (
            '<div style="background:#202024;padding:25px;margin:25px 0;border-radius:10px;border:1px solid #323238;">'
            '<h3 style="color:#60a5fa;margin-top:0;">🧠 Verifique seu aprendizado</h3>'
            f'<p style="color:#ffffff;font-size:16px;">{bloco.pergunta}</p>'
            f'<ul style="color:#d1d5db;list-style:none;padding-left:8px;margin-bottom:0;">{opts}</ul>'
            "</div>"
        )

    if isinstance(bloco, BlocoResumo):
        itens = "\n".join(f"  <li>{topico}</li>" for topico in bloco.topicos)
        return (
            '<div style="background:#172554;padding:22px;border-radius:8px;margin:30px 0;">'
            '<h3 style="color:#93c5fd;margin-top:0;">📌 Resumo</h3>'
            f'<ul style="line-height:1.9;color:#ffffff;margin-bottom:0;">{itens}</ul>'
            "</div>"
        )

    raise ValueError(f"Tipo de bloco não suportado: {bloco}")


async def render_apostila_completa_async(blocos: list[BlocoApostila]) -> str:
    partes = [await render_componente_async(b) for b in blocos]
    corpo = "\n\n".join(partes)
    return (
        '<div style="font-family:\'Segoe UI\',Tahoma,Geneva,Verdana,sans-serif;'
        'background-color:#0f172a;color:#f8fafc;padding:24px;line-height:1.6;border-radius:12px;">\n'
        f"{corpo}\n"
        "</div>"
    )
