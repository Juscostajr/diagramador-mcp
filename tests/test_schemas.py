import pytest
from pydantic import TypeAdapter, ValidationError
from diagramador_mcp.schemas import (
    BlocoApostila,
    BlocoCodigoInterativo,
    BlocoEstatistica,
    BlocoFluxoCircular,
    BlocoObjetivos,
    BlocoPassoAPasso,
    BlocoQuiz,
    EtapaCircular,
)

LOTE_ADAPTER = TypeAdapter(list[BlocoApostila])


def test_parse_discriminated_union_from_raw_json():
    payload = [
        {"tipo": "titulo_h1", "conteudo": "Arquitetura Medalhão"},
        {"tipo": "objetivos", "itens": ["Ingerir dados Bronze", "Refinar camada Silver"]},
        {
            "tipo": "codigo_darcula",
            "linguagem": "python",
            "codigo": "df.write.format('delta').save('/gold')",
        },
        {"tipo": "resumo", "topicos": ["Camadas isoladas", "Qualidade incremental"]},
    ]
    blocos = LOTE_ADAPTER.validate_python(payload)
    assert len(blocos) == 4
    assert blocos[0].tipo == "titulo_h1"
    assert blocos[2].linguagem == "python"


def test_rejects_unknown_block_discriminator():
    with pytest.raises(ValidationError):
        LOTE_ADAPTER.validate_python([{"tipo": "carrossel_3d", "conteudo": "inválido"}])


def test_objetivos_cardinality_bounds():
    with pytest.raises(ValidationError):
        BlocoObjetivos(tipo="objetivos", itens=["Apenas um item"])

    with pytest.raises(ValidationError):
        BlocoObjetivos(tipo="objetivos", itens=[f"Item {i}" for i in range(7)])


def test_fluxo_circular_requires_exact_four_stages():
    etapas = [EtapaCircular(icone="🔄", rotulo=f"Etapa {i}") for i in range(3)]
    with pytest.raises(ValidationError):
        BlocoFluxoCircular(tipo="fluxo_circular", etapas=etapas)


def test_estatistica_percentage_bounds():
    with pytest.raises(ValidationError):
        BlocoEstatistica(
            tipo="estatistica",
            valor_destaque="120%",
            percentual_barra=120,
            titulo="Acima do limite",
            descricao="Inválido",
        )


def test_codigo_interativo_height_bounds():
    with pytest.raises(ValidationError):
        BlocoCodigoInterativo(
            tipo="codigo_interativo",
            titulo="Lab pequeno demais",
            instrucoes="Teste",
            altura_px=120,
        )


def test_passo_a_passo_and_quiz_minimum_items():
    with pytest.raises(ValidationError):
        BlocoPassoAPasso(tipo="passo_a_passo", passos=["Passo único"])

    with pytest.raises(ValidationError):
        BlocoQuiz(tipo="quiz", pergunta="Pergunta?", alternativas=["Só uma"])
