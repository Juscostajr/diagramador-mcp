# Diagramador MCP (`diagramador-mcp`)

Servidor **Model Context Protocol (MCP)** determinístico para criação de apostilas e componentes educacionais em **HTML com CSS 100% inline**, projetado para Ambientes Virtuais de Aprendizagem (**Moodle**, **Canvas**, **Blackboard**).

## Recursos Principais

- **HTML/CSS 100% Inline & AVA-Safe:** Elimina tags globais (`<html>`, `<head>`, `<body>`, `<style>`) e classes externas que costumam ser bloqueadas ou sobrescritas por editores LMS.
- **Compilação & Hospedagem de Diagramas (Mermaid e PlantUML):** Compila código Mermaid e PlantUML em dark mode via Kroki, deduplica por hash `SHA-256`, hospeda em branch dedicada no GitHub via CDN (`jsDelivr`) ou servidor local e entrega tags `<img>` prontas.
- **Gráficos Analíticos Dark Mode:** Renderiza gráficos de barras, barras horizontais, linhas, área e pizza em alta resolução (180 DPI) via Matplotlib e hospeda automaticamente com citação de fonte.
- **Código Estático (Tema Darcula):** Syntax highlighting léxico real via Pygments com `<span>` inline na paleta JetBrains Darcula.
- **Código Interativo (CodePen 2.0 + Fallback Sandbox):** Conecta-se via MCP Bridge a um servidor CodePen para publicar Pens públicos e gerar o `<iframe>` oficial, com fallback automático para `<iframe srcdoc="...">` isolado.
- **Matriz Pedagógica Completa:** Objetivos de aprendizagem, grids de 2 e 4 colunas, pirâmide hierárquica, fluxo circular, passo a passo, exemplo/contraexemplo, callouts (dica, alerta, desafio), KPI cards, quiz e resumo.

## Instalação e Configuração

Execute diretamente via [`uvx`](https://docs.astral.sh/uv/) sem precisar clonar manualmente:

```json
{
  "mcpServers": {
    "diagramador": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/Juscostajr/diagramador-mcp",
        "diagramador-mcp"
      ],
      "env": {
        "GITHUB_TOKEN": "ghp_seu_token",
        "GITHUB_ASSETS_REPO": "Juscostajr/diagramador-mcp",
        "GITHUB_ASSETS_BRANCH": "assets",
        "CODEPEN_MCP_URL": "https://seu-servidor-codepen-mcp/mcp"
      }
    }
  }
}
```

### Variáveis de Ambiente

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :---: | :--- | :--- |
| `GITHUB_TOKEN` | Não | — | Token PAT com permissão `contents:write` para hospedar diagramas e gráficos na branch de assets. |
| `GITHUB_ASSETS_REPO` | Não | — | Repositório alvo no formato `usuario/repositorio`. |
| `GITHUB_ASSETS_BRANCH` | Não | `assets` | Branch onde as imagens PNG/SVG compiladas são armazenadas. |
| `KROKI_BASE_URL` | Não | `[https://kroki.io](https://kroki.io)` | Endpoint do compilador Kroki para Mermaid e PlantUML. |
| `CODEPEN_MCP_URL` | Não | — | URL Streamable HTTP de um servidor MCP compatível com `create_pen`. |
| `MCP_TRANSPORT` | Não | `stdio` | Transporte do servidor (`stdio` ou `streamable-http`). |

## Tools Disponíveis

| Tool | Descrição |
| :--- | :--- |
| `render_apostila_lote` | Compila e monta uma apostila inteira a partir de uma lista ordenada de blocos JSON tipados em uma única chamada. |
| `render_componente_avulso` | Renderiza individualmente qualquer bloco da matriz pedagógica (grids, pirâmide, fluxo circular, callouts, quiz, etc.). |
| `render_diagrama_mermaid` | Compila código Mermaid em dark mode, hospeda a imagem e retorna o card HTML com `<img>`. |
| `render_diagrama_plantuml` | Compila código PlantUML em dark mode, hospeda a imagem e retorna o card HTML com `<img>`. |
| `render_grafico` | Gera gráfico analítico dark mode (`barras`, `barras_horizontais`, `linhas`, `area`, `pizza`), hospeda o PNG e retorna o card HTML. |
| `render_codigo_interativo_codepen` | Publica laboratório HTML/CSS/JS via MCP CodePen 2.0 (ou usa `pen_id` existente) com fallback `srcdoc`. |
| `render_codigo_estatico` | Gera bloco de código estático com syntax highlighting inline no tema Darcula. |
| `validar_html_ava` | Audita trechos HTML contra tags estruturais proibidas, blocos `<style>` e classes externas. |

## Resources & Prompts

- **Resource `diagramador://matriz-pedagogica`:** Regras editoriais de seleção para cada componente visual.
- **Resource `diagramador://paleta-dark`:** Tokens hexadecimais oficiais do design system dark mode.
- **Prompt `diagramar_apostila`:** Instrui o modelo a preservar 100% do conteúdo original, criar exemplos práticos e chamar `render_apostila_lote`.

## Licença

MIT
