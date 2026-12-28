"""RAG extrativo com TF-IDF, só biblioteca padrão (sem chave de API).

Indexa documentos ``.md``/``.txt`` de uma pasta, busca os trechos mais
relevantes para a pergunta por similaridade de cosseno sobre vetores
TF-IDF e monta a resposta só com frases copiadas da base, cada uma com
citação ``[fonte]``. Sem evidência suficiente, recusa em vez de inventar.

É um RAG de estudo: a busca é lexical (TF-IDF, sem embeddings) e a
"geração" é extrativa (frases da base, sem LLM). A estrutura — indexar,
recuperar, responder com citações e recusar sem evidência — é a mesma
que depois recebe embeddings e um LLM de verdade.

Uso:
    python rag.py "como Python automatiza tarefas?"
    python rag.py --base exemplos "o que é TF-IDF?"
    python rag.py --buscar "o que é TF-IDF?"   # mostra trechos e pontuações
"""

import argparse
import math
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

SEM_EVIDENCIA = "Não encontrei evidência suficiente na base para responder."

# Evidência mínima: cosseno acima do limiar e pelo menos metade dos
# termos da pergunta presentes no trecho (um verbo comum sozinho, como
# "fazer" em "como fazer bolo?", não basta para responder).
LIMIAR_PADRAO = 0.10
COBERTURA_MINIMA = 0.5

_EXTENSOES = {".md", ".txt"}

# Palavras vazias do português: não ajudam a distinguir documentos.
_STOPWORDS = {
    "a", "ao", "aos", "as", "com", "como", "da", "das", "de", "do", "dos",
    "e", "em", "essa", "esse", "esta", "este", "eu", "foi", "ha", "isso",
    "ja", "lhe", "mais", "mas", "me", "muito", "na", "nas", "no", "nos",
    "o", "os", "ou", "para", "pela", "pelo", "por", "qual", "quais",
    "quando", "que", "quem", "se", "sem", "ser", "seu", "sua", "tambem",
    "um", "uma", "uns", "umas", "voce",
}


def tokenizar(texto: str) -> list[str]:
    """Minúsculas, sem acentos, sem stopwords, plural simples normalizado."""
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", texto.lower())
        if not unicodedata.combining(c)
    )
    tokens = []
    for token in re.findall(r"[a-z0-9]+", sem_acento):
        if token in _STOPWORDS:
            continue
        if token.endswith("oes"):
            token = token[:-3] + "ao"  # "automações" -> "automacao"
        elif len(token) > 4 and token.endswith("s"):
            token = token[:-1]  # "tarefas" -> "tarefa", "fontes" -> "fonte"
        tokens.append(token)
    return tokens


@dataclass(frozen=True)
class Trecho:
    fonte: str  # caminho relativo à base, ex.: "python.md"
    texto: str
    titulo: str = ""  # título do documento: ajuda a busca, não vira resposta


@dataclass(frozen=True)
class Resultado:
    trecho: Trecho
    pontuacao: float  # similaridade de cosseno, 0..1


def _dividir_trechos(fonte: str, texto: str) -> list[Trecho]:
    """Um trecho por parágrafo; títulos Markdown entram no trecho seguinte."""
    trechos, titulo = [], ""
    for bloco in re.split(r"\n\s*\n", texto):
        bloco = bloco.strip()
        if not bloco:
            continue
        if bloco.startswith("#") and "\n" not in bloco:
            titulo = bloco.lstrip("#").strip()
            continue
        # Junta linhas do parágrafo e tira marcação simples de Markdown.
        limpo = re.sub(r"[*_`>]", "", " ".join(bloco.split()))
        trechos.append(Trecho(fonte, limpo, titulo))
        titulo = ""
    return trechos


class IndiceTFIDF:
    """Índice TF-IDF em memória sobre os trechos dos documentos."""

    def __init__(self, trechos: list[Trecho]):
        self.trechos = trechos
        contagens = [Counter(tokenizar(f"{t.titulo} {t.texto}")) for t in trechos]
        total = len(trechos)
        frequencia_documentos = Counter()
        for contagem in contagens:
            frequencia_documentos.update(contagem.keys())
        self._idf = {
            termo: math.log((1 + total) / (1 + df)) + 1
            for termo, df in frequencia_documentos.items()
        }
        self._vetores = [self._vetorizar(c) for c in contagens]

    def _vetorizar(self, contagem: Counter) -> dict[str, float]:
        vetor = {
            termo: (1 + math.log(n)) * self._idf[termo]
            for termo, n in contagem.items()
            if termo in self._idf
        }
        norma = math.sqrt(sum(peso * peso for peso in vetor.values()))
        return {termo: peso / norma for termo, peso in vetor.items()} if norma else {}

    def buscar(self, pergunta: str, k: int = 3) -> list[Resultado]:
        """Trechos mais relevantes para a pergunta, do maior para o menor."""
        consulta = self._vetorizar(Counter(tokenizar(pergunta)))
        if not consulta:
            return []
        resultados = [
            Resultado(trecho, sum(peso * vetor.get(termo, 0.0)
                                  for termo, peso in consulta.items()))
            for trecho, vetor in zip(self.trechos, self._vetores, strict=True)
        ]
        resultados = [r for r in resultados if r.pontuacao > 0]
        resultados.sort(key=lambda r: r.pontuacao, reverse=True)
        return resultados[:k]


def indexar_pasta(pasta: str | Path) -> IndiceTFIDF:
    """Indexa todos os ``.md``/``.txt`` da pasta (recursivo, ordem estável)."""
    base = Path(pasta)
    if not base.is_dir():
        raise FileNotFoundError(f"pasta da base não encontrada: {pasta}")
    trechos = []
    for arquivo in sorted(base.rglob("*")):
        if arquivo.is_file() and arquivo.suffix.lower() in _EXTENSOES:
            fonte = arquivo.relative_to(base).as_posix()
            trechos += _dividir_trechos(
                fonte, arquivo.read_text(encoding="utf-8", errors="replace")
            )
    return IndiceTFIDF(trechos)


def _frases(texto: str) -> list[str]:
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+", texto) if f.strip()]


def responder(
    pergunta: str,
    indice: IndiceTFIDF,
    k: int = 3,
    limiar: float = LIMIAR_PADRAO,
    max_frases: int = 2,
) -> str:
    """Resposta extrativa: frases da base com citação, ou recusa sem evidência."""
    termos = set(tokenizar(pergunta))
    evidencias = [
        r for r in indice.buscar(pergunta, k)
        if r.pontuacao >= limiar
        and termos
        and len(termos & set(tokenizar(f"{r.trecho.titulo} {r.trecho.texto}")))
        >= COBERTURA_MINIMA * len(termos)
    ]
    if not evidencias:
        return SEM_EVIDENCIA
    candidatas = []
    for ordem, resultado in enumerate(evidencias):
        for frase in _frases(resultado.trecho.texto):
            acertos = len(termos & set(tokenizar(frase)))
            if acertos:
                # Mais termos da pergunta primeiro; empate fica com a busca.
                candidatas.append((-acertos, ordem, frase, resultado.trecho.fonte))
    if not candidatas:
        return SEM_EVIDENCIA
    # Frase com um termo só é fraca em pergunta longa; mantém se for a única.
    fortes = [c for c in candidatas if -c[0] >= 2]
    if fortes and len(termos) > 2:
        candidatas = fortes
    candidatas.sort()
    linhas, vistas = [], set()
    for _, _, frase, fonte in candidatas:
        if frase not in vistas:
            vistas.add(frase)
            linhas.append(f"- {frase} [{fonte}]")
        if len(linhas) == max_frases:
            break
    return "\n".join(linhas)


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rag",
        description="RAG extrativo com TF-IDF (só biblioteca padrão): "
        "responde só com frases da base, citando a fonte, ou recusa.",
    )
    parser.add_argument("pergunta", nargs="+", help="pergunta para a base")
    parser.add_argument(
        "--base", default="exemplos",
        help="pasta com os documentos .md/.txt (padrão: exemplos)",
    )
    parser.add_argument(
        "-k", type=int, default=3, help="quantos trechos recuperar (padrão: 3)"
    )
    parser.add_argument(
        "--buscar", action="store_true",
        help="mostra os trechos recuperados e as pontuações, sem responder",
    )
    args = parser.parse_args(argv)

    try:
        indice = indexar_pasta(args.base)
    except FileNotFoundError as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 2
    if not indice.trechos:
        print(f"Erro: nenhum documento .md/.txt em {args.base}", file=sys.stderr)
        return 2

    pergunta = " ".join(args.pergunta)
    if args.buscar:
        resultados = indice.buscar(pergunta, args.k)
        if not resultados:
            print(SEM_EVIDENCIA)
        for resultado in resultados:
            print(f"{resultado.pontuacao:.3f} [{resultado.trecho.fonte}] "
                  f"{resultado.trecho.texto}")
        return 0
    print(responder(pergunta, indice, k=args.k))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
