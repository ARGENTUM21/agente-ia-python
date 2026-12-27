"""Agente de IA simples com ferramentas (estudo do bootcamp DIO Bradesco).

Demonstra o padrão básico de um agente: receber um objetivo, decidir qual
ferramenta usar, executar, observar o resultado e responder. Para rodar sem
chave de API nem custo, a "decisão" aqui é um roteador de regras simples —
a estrutura (ferramentas registradas + laço de execução + registro dos
passos) é a mesma que depois recebe um LLM de verdade no lugar do roteador.

Uso:
    python agente.py "quanto é 15% de 200?"
    python agente.py "converta 100 USD para BRL"   # cotação fixa de estudo
    python agente.py "converta 100 EUR para BRL"   # cotação fixa de estudo
    python agente.py "resuma: <texto longo...>"
    python agente.py "conte as palavras de: <texto...>"
    python agente.py "consulte a base: o que é TF-IDF?"  # RAG em exemplos/
    python agente.py --ferramentas                 # lista as ferramentas
    python agente.py --passos "calcule 2 ** 10"    # mostra os passos
    python agente.py --interativo                  # conversa até 'sair'
"""

import argparse
import ast
import logging
import operator
import re
import sys
from dataclasses import dataclass, field

logger = logging.getLogger("agente")


# ---------------------------------------------------------------- ferramentas
class ExpressaoNaoSuportada(ValueError):
    """Expressão fora do que a calculadora aceita (nomes, chamadas etc.)."""


_OPERADORES_BINARIOS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_OPERADORES_UNARIOS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def avaliar_expressao(expressao: str) -> float:
    """Avalia aritmética via ``ast``, sem ``eval``.

    Aceita só números, ``+ - * / % **``, parênteses e sinal unário.
    Nomes, chamadas de função e qualquer outro nó são rejeitados com
    :class:`ExpressaoNaoSuportada`.
    """
    try:
        arvore = ast.parse(expressao, mode="eval")
    except SyntaxError as erro:
        raise ExpressaoNaoSuportada(str(erro)) from erro
    return _avaliar_no(arvore.body)


def _avaliar_no(no: ast.AST) -> float:
    if isinstance(no, ast.Constant):
        if isinstance(no.value, bool) or not isinstance(no.value, (int, float)):
            raise ExpressaoNaoSuportada(f"constante não suportada: {no.value!r}")
        return no.value
    if isinstance(no, ast.UnaryOp) and type(no.op) in _OPERADORES_UNARIOS:
        return _OPERADORES_UNARIOS[type(no.op)](_avaliar_no(no.operand))
    if isinstance(no, ast.BinOp) and type(no.op) in _OPERADORES_BINARIOS:
        esquerda = _avaliar_no(no.left)
        direita = _avaliar_no(no.right)
        if isinstance(no.op, ast.Pow) and abs(direita) > 1000:
            # Evita travar com algo como 9 ** 9 ** 9.
            raise OverflowError("expoente grande demais")
        return _OPERADORES_BINARIOS[type(no.op)](esquerda, direita)
    raise ExpressaoNaoSuportada(f"elemento não suportado: {type(no).__name__}")


def ferramenta_calculadora(expressao: str) -> str:
    """Avalia uma expressão aritmética (+ - * / % ** e parênteses) via ast."""
    expressao = expressao.strip().replace(",", ".")
    if not expressao:
        return "Expressão não suportada pela calculadora."
    # "15% de 200" chega aqui já convertido para "15/100*200" pelo roteador.
    try:
        resultado = avaliar_expressao(expressao)
    except ExpressaoNaoSuportada:
        return "Expressão não suportada pela calculadora."
    except ZeroDivisionError:
        return "Não consegui calcular: divisão por zero."
    except OverflowError:
        return "Não consegui calcular essa expressão."
    return f"{expressao} = {resultado:g}"


# Cotações fixas só para estudo — num agente real, viriam de uma API (ver meu
# repo consumo-api-rest-python). Não são cotações reais nem atualizadas.
COTACAO_USD_BRL = 5.43
COTACAO_EUR_BRL = 5.85

# Quanto vale 1 unidade de cada moeda em BRL (valores fixos de estudo).
_COTACOES_EM_BRL = {"BRL": 1.0, "USD": COTACAO_USD_BRL, "EUR": COTACAO_EUR_BRL}
_SIMBOLOS = {"BRL": "R$", "USD": "US$", "EUR": "€"}


def ferramenta_conversor(valor: float, de: str, para: str) -> str:
    """Converte entre BRL, USD e EUR com cotação fixa de estudo."""
    if de not in _COTACOES_EM_BRL or para not in _COTACOES_EM_BRL:
        return f"Conversão {de}->{para} não suportada neste estudo."
    convertido = valor * _COTACOES_EM_BRL[de] / _COTACOES_EM_BRL[para]
    return (
        f"{_SIMBOLOS[de]} {valor:g} = {_SIMBOLOS[para]} {convertido:.2f} "
        "(cotação fixa de estudo)"
    )


def ferramenta_resumo(texto: str, max_frases: int = 2) -> str:
    """Resumo extrativo simples: primeiras frases do texto."""
    frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+", texto.strip()) if f.strip()]
    return " ".join(frases[:max_frases]) if frases else "Nada para resumir."


def _plural(quantidade: int, singular: str, plural: str) -> str:
    return f"{quantidade} {singular if quantidade == 1 else plural}"


def ferramenta_texto(texto: str) -> str:
    """Estatísticas do texto: palavras, frases e caracteres (com espaços)."""
    texto = texto.strip()
    if not texto:
        return "Nada para contar."
    palavras = len(texto.split())
    frases = len([f for f in re.split(r"[.!?]+", texto) if f.strip()])
    caracteres = len(texto)
    return (
        "Estatísticas: "
        f"{_plural(palavras, 'palavra', 'palavras')}, "
        f"{_plural(frases, 'frase', 'frases')}, "
        f"{_plural(caracteres, 'caractere', 'caracteres')}."
    )


def ferramenta_rag(pergunta: str, base: str = "exemplos") -> str:
    """RAG extrativo (rag.py): responde só da base, com citação, ou recusa."""
    import rag  # import tardio: rag.py também roda sozinho, sem o agente

    try:
        indice = rag.indexar_pasta(base)
    except FileNotFoundError:
        return f"Base de documentos não encontrada: {base}"
    if not indice.trechos:
        return f"Nenhum documento .md/.txt na base: {base}"
    return rag.responder(pergunta, indice)


FERRAMENTAS = {
    "calculadora": ferramenta_calculadora,
    "conversor": ferramenta_conversor,
    "resumo": ferramenta_resumo,
    "texto": ferramenta_texto,
    "rag": ferramenta_rag,
}

DESCRICOES = {
    "calculadora": "expressões aritméticas (+ - * / % **) e porcentagem, "
    "avaliadas via ast, sem eval",
    "conversor": "converte entre BRL, USD e EUR com cotação fixa de estudo",
    "resumo": "resumo extrativo: primeiras frases do texto ('resuma: <texto>')",
    "texto": "conta palavras, frases e caracteres "
    "('conte as palavras de: <texto>' ou 'estatísticas do texto: <texto>')",
    "rag": "responde só da base exemplos/ (.md/.txt) com citações [fonte], "
    "ou recusa sem evidência ('consulte a base: <pergunta>')",
}


# --------------------------------------------------------------------- agente
_MOEDAS = {
    "usd": "USD",
    "dólar": "USD",
    "dolar": "USD",
    "eur": "EUR",
    "euro": "EUR",
    "euros": "EUR",
    "brl": "BRL",
    "real": "BRL",
    "reais": "BRL",
}
_PADRAO_MOEDA = "|".join(sorted(_MOEDAS, key=len, reverse=True))

_PADRAO_TEXTO = re.compile(
    r"^(?:conte\s+(?:as\s+)?palavras(?:\s+(?:de|do\s+texto|deste\s+texto))?"
    r"|quantas\s+palavras\s+(?:tem|há)(?:\s+(?:em|no\s+texto))?"
    r"|estat[ií]sticas(?:\s+do\s+texto)?"
    r"|conte\s+o\s+texto)\s*:\s*(.*)$",
    re.IGNORECASE | re.DOTALL,
)


_PADRAO_RAG = re.compile(
    r"^(?:consulte|pergunte|busque|pesquise)\s+(?:n?[ao]\s+)?base\s*:\s*(.*)$"
    r"|^base\s*:\s*(.*)$",
    re.IGNORECASE | re.DOTALL,
)


@dataclass
class Agente:
    """Laço do agente: roteia o objetivo para uma ferramenta e registra os passos."""

    passos: list = field(default_factory=list)
    base_rag: str = "exemplos"

    def executar(self, objetivo: str) -> str:
        texto = objetivo.strip()
        baixo = texto.lower()
        logger.debug("objetivo: %r", texto)

        consulta = _PADRAO_RAG.match(texto)
        if consulta:
            pergunta = (consulta.group(1) or consulta.group(2)).strip()
            return self._usar("rag", pergunta, self.base_rag)

        conversao = re.search(
            rf"(\d+(?:[.,]\d+)?)\s*({_PADRAO_MOEDA})\s+para\s+({_PADRAO_MOEDA})",
            baixo,
        )
        if conversao:
            valor = float(conversao.group(1).replace(",", "."))
            return self._usar(
                "conversor", valor, _MOEDAS[conversao.group(2)], _MOEDAS[conversao.group(3)]
            )

        if baixo.startswith("resuma:"):
            return self._usar("resumo", texto.split(":", 1)[1].strip())

        estatisticas = _PADRAO_TEXTO.match(texto)
        if estatisticas:
            return self._usar("texto", estatisticas.group(1).strip())

        porcentagem = re.search(r"(\d+(?:[.,]\d+)?)\s*%\s*de\s*(\d+(?:[.,]\d+)?)", baixo)
        if porcentagem:
            expr = f"{porcentagem.group(1).replace(',', '.')}/100*{porcentagem.group(2).replace(',', '.')}"
            return self._usar("calculadora", expr)

        expressao = re.search(r"-?\s*\(?\s*\d[\d\s+\-*/().,%]*[\d)]|\d", texto)
        if expressao:
            return self._usar("calculadora", expressao.group(0).strip())

        self.passos.append("nenhuma ferramenta aplicável")
        logger.debug("nenhuma ferramenta aplicável")
        return (
            "Não sei resolver isso ainda. Tente: uma conta ('quanto é 15% de 200?'), "
            "uma conversão ('converta 100 USD para BRL'), 'resuma: <texto>', "
            "'conte as palavras de: <texto>' ou 'consulte a base: <pergunta>'."
        )

    def _usar(self, nome: str, *args) -> str:
        passo = f"ferramenta: {nome}{args}"
        self.passos.append(passo)
        logger.debug(passo)
        return FERRAMENTAS[nome](*args)


# ------------------------------------------------------------------------ CLI
def _mostrar_passos(passos: list) -> None:
    print("Passos:")
    for passo in passos:
        print(f"- {passo}")


def _listar_ferramentas() -> None:
    print("Ferramentas disponíveis:")
    for nome, descricao in DESCRICOES.items():
        print(f"- {nome}: {descricao}")


def _interativo(agente: Agente, mostrar_passos: bool) -> int:
    interativo = sys.stdin.isatty()
    if interativo:
        print("Modo interativo. Digite um objetivo ou 'sair' para encerrar.")
    while True:
        try:
            linha = input("Objetivo: " if interativo else "")
        except (EOFError, KeyboardInterrupt):
            if interativo:
                print()
            return 0
        objetivo = linha.strip()
        if objetivo.lower() in ("sair", "exit", "quit"):
            return 0
        if not objetivo:
            continue
        antes = len(agente.passos)
        print(agente.executar(objetivo))
        if mostrar_passos:
            _mostrar_passos(agente.passos[antes:])


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agente-ia",
        description="Agente de IA simples com ferramentas (estudo DIO Bradesco). "
        "A decisão é um roteador de regras; as cotações são fixas, de estudo.",
    )
    parser.add_argument(
        "objetivo",
        nargs="*",
        help="objetivo para o agente, ex.: 'quanto é 15%% de 200?'",
    )
    parser.add_argument(
        "--passos",
        action="store_true",
        help="mostra os passos do agente (qual ferramenta foi usada)",
    )
    parser.add_argument(
        "--interativo",
        "--chat",
        action="store_true",
        dest="interativo",
        help="modo conversa: lê objetivos da entrada até 'sair' ou EOF",
    )
    parser.add_argument(
        "--ferramentas",
        action="store_true",
        help="lista as ferramentas disponíveis e sai",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="mostra logs de depuração (roteamento e ferramenta usada)",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    if args.ferramentas:
        _listar_ferramentas()
        return 0

    agente = Agente()
    if args.interativo:
        return _interativo(agente, args.passos)

    if not args.objetivo:
        parser.print_help()
        return 2

    print(agente.executar(" ".join(args.objetivo)))
    if args.passos:
        _mostrar_passos(agente.passos)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
