"""Avaliação do RAG: perguntas-teste sobre a base de exemplos.

Cada caso espera uma fonte citada (e um trecho da resposta) ou a recusa,
quando a base não tem evidência. Rodar: python eval_rag.py
Sai com código 1 se algum caso falhar.
"""

from rag import SEM_EVIDENCIA, indexar_pasta, responder

# (pergunta, fonte esperada ou None para recusa, trecho esperado ou None)
CASOS = [
    ("Como Python ajuda a automatizar tarefas repetitivas?",
     "python.md", "tarefas repetitivas"),
    ("O que a biblioteca padrão do Python traz?",
     "python.md", "biblioteca padrão"),
    ("O que é TF-IDF e para que serve na busca?",
     "rag.md", "busca lexical"),
    ("Por que citar a fonte de cada frase?",
     "rag.md", "conferir a resposta"),
    ("Como um agente de IA usa ferramentas?",
     "agentes.txt", "ferramenta"),
    ("Qual a capital da França?", None, None),
    ("Como fazer bolo de chocolate?", None, None),
]


def avaliar(base: str = "exemplos") -> int:
    indice = indexar_pasta(base)
    acertos = 0
    for pergunta, fonte, trecho in CASOS:
        resposta = responder(pergunta, indice)
        if fonte is None:
            ok = resposta == SEM_EVIDENCIA
            esperado = "recusa"
        else:
            ok = f"[{fonte}]" in resposta and trecho in resposta
            esperado = f"[{fonte}]"
        acertos += ok
        print(f"{'OK  ' if ok else 'FALHA'} {pergunta} (esperado: {esperado})")
        if not ok:
            print(f"      resposta: {resposta}")
    print(f"\n{acertos}/{len(CASOS)} casos passaram.")
    return 0 if acertos == len(CASOS) else 1


if __name__ == "__main__":
    raise SystemExit(avaliar())
