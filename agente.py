"""Agente de IA simples com ferramentas (estudo do bootcamp DIO Bradesco).

Demonstra o padrão básico de um agente: receber um objetivo, decidir qual
ferramenta usar, executar, observar o resultado e responder. Para rodar sem
chave de API nem custo, a "decisão" aqui é um roteador de regras simples —
a estrutura (ferramentas registradas + laço de execução + registro dos
passos) é a mesma que depois recebe um LLM de verdade no lugar do roteador.

Uso:
    python agente.py "quanto é 15% de 200?"
    python agente.py "converta 100 USD para BRL"   # usa cotação fixa de estudo
    python agente.py "resuma: <texto longo...>"
"""

import re
import sys
from dataclasses import dataclass, field


# ---------------------------------------------------------------- ferramentas
def ferramenta_calculadora(expressao: str) -> str:
    """Avalia uma expressão aritmética simples (+ - * / % e parênteses)."""
    if not re.fullmatch(r"[0-9+\-*/(). %]+", expressao):
        return "Expressão não suportada pela calculadora."
    # "15% de 200" chega aqui já convertido para "15/100*200" pelo roteador.
    try:
        resultado = eval(expressao, {"__builtins__": {}}, {})  # entrada validada acima
    except (SyntaxError, ZeroDivisionError):
        return "Não consegui calcular essa expressão."
    return f"{expressao} = {resultado:g}"


# Cotação fixa só para estudo — num agente real, viria de uma API (ver meu
# repo consumo-api-rest-python).
COTACAO_USD_BRL = 5.43


def ferramenta_conversor(valor: float, de: str, para: str) -> str:
    if (de, para) == ("USD", "BRL"):
        return f"US$ {valor:g} = R$ {valor * COTACAO_USD_BRL:.2f} (cotação de estudo)"
    if (de, para) == ("BRL", "USD"):
        return f"R$ {valor:g} = US$ {valor / COTACAO_USD_BRL:.2f} (cotação de estudo)"
    return f"Conversão {de}->{para} não suportada neste estudo."


def ferramenta_resumo(texto: str, max_frases: int = 2) -> str:
    """Resumo extrativo simples: primeiras frases do texto."""
    frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+", texto.strip()) if f.strip()]
    return " ".join(frases[:max_frases]) if frases else "Nada para resumir."


FERRAMENTAS = {
    "calculadora": ferramenta_calculadora,
    "conversor": ferramenta_conversor,
    "resumo": ferramenta_resumo,
}


# --------------------------------------------------------------------- agente
@dataclass
class Agente:
    """Laço do agente: roteia o objetivo para uma ferramenta e registra os passos."""

    passos: list = field(default_factory=list)

    def executar(self, objetivo: str) -> str:
        texto = objetivo.strip()
        baixo = texto.lower()

        conversao = re.search(
            r"(\d+(?:[.,]\d+)?)\s*(usd|dólar|dolar|brl|real|reais)\s+para\s+(usd|dólar|dolar|brl|real|reais)",
            baixo,
        )
        if conversao:
            valor = float(conversao.group(1).replace(",", "."))
            de = "USD" if conversao.group(2) in ("usd", "dólar", "dolar") else "BRL"
            para = "USD" if conversao.group(3) in ("usd", "dólar", "dolar") else "BRL"
            return self._usar("conversor", valor, de, para)

        if baixo.startswith("resuma:"):
            return self._usar("resumo", texto.split(":", 1)[1].strip())

        porcentagem = re.search(r"(\d+(?:[.,]\d+)?)\s*%\s*de\s*(\d+(?:[.,]\d+)?)", baixo)
        if porcentagem:
            expr = f"{porcentagem.group(1).replace(',', '.')}/100*{porcentagem.group(2).replace(',', '.')}"
            return self._usar("calculadora", expr)

        expressao = re.search(r"[\d][\d\s+\-*/().]*[\d)]", texto)
        if expressao:
            return self._usar("calculadora", expressao.group(0).strip())

        self.passos.append("nenhuma ferramenta aplicável")
        return (
            "Não sei resolver isso ainda. Tente: uma conta ('quanto é 15% de 200?'), "
            "uma conversão ('converta 100 USD para BRL') ou 'resuma: <texto>'."
        )

    def _usar(self, nome: str, *args) -> str:
        self.passos.append(f"ferramenta: {nome}{args}")
        return FERRAMENTAS[nome](*args)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    agente = Agente()
    print(agente.executar(" ".join(sys.argv[1:])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
