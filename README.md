# Agente de IA em Python (estudo)

![Agente de IA em Python](docs/capa.svg)

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue) [![testes](https://github.com/ARGENTUM21/agente-ia-python/actions/workflows/testes.yml/badge.svg)](https://github.com/ARGENTUM21/agente-ia-python/actions/workflows/testes.yml) ![licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green) ![testes](https://img.shields.io/badge/testes-30%20testes-brightgreen)

Agente simples com ferramentas, feito como estudo do bootcamp
**Microsoft AI-103 — Azure AI (DIO)**, que estou cursando.

Ele demonstra o padrão básico de um agente: receber um objetivo, decidir
qual ferramenta usar, executar e responder. Para rodar sem chave de API nem
custo, a decisão aqui é um roteador de regras — a estrutura (ferramentas
registradas + laço de execução + registro dos passos) é a mesma que depois
recebe um LLM de verdade no lugar do roteador. Conforme o bootcamp avança,
este repo evolui junto.

Sou desenvolvedor Python (ADS, Estácio), de Aracaju/SE, focado em automação
de processos, APIs e IA aplicada.

## Como rodar

Sem dependências — só a biblioteca padrão do Python 3.10+:

```bash
python agente.py "quanto é 15% de 200?"
# 15/100*200 = 30

python agente.py "calcule 2 ** 10"
# 2 ** 10 = 1024

python agente.py "converta 100 USD para BRL"
# US$ 100 = R$ 543.00 (cotação fixa de estudo)

python agente.py "converta 100 EUR para BRL"
# € 100 = R$ 585.00 (cotação fixa de estudo)

python agente.py "resuma: Python automatiza tarefas repetitivas. Agentes de IA usam ferramentas para agir. Este é um estudo."
# Python automatiza tarefas repetitivas. Agentes de IA usam ferramentas para agir.

python agente.py "conte as palavras de: Olá mundo. Tudo bem?"
# Estatísticas: 4 palavras, 2 frases, 20 caracteres.
```

Opções da CLI (`python agente.py --help`):

```bash
python agente.py --ferramentas        # lista as ferramentas disponíveis
python agente.py --passos "quanto é 15% de 200?"
# 15/100*200 = 30
# Passos:
# - ferramenta: calculadora('15/100*200',)

python agente.py --interativo         # conversa até digitar 'sair' (ou --chat)
python agente.py -v "calcule 2 + 2"   # logs de depuração do roteamento
```

## Ferramentas

| Ferramenta    | O que faz                                             |
|---------------|-------------------------------------------------------|
| `calculadora` | Expressões aritméticas (`+ - * / % **`, parênteses, sinal unário) e porcentagem, avaliadas com um interpretador seguro via `ast` — sem `eval`; nomes e chamadas de função são rejeitados |
| `conversor`   | BRL ↔ USD ↔ EUR com cotação fixa de estudo (não é cotação real; num agente de verdade viria de uma API) |
| `resumo`      | Resumo extrativo: primeiras frases do texto (`resuma: <texto>`) |
| `texto`       | Conta palavras, frases e caracteres (`conte as palavras de: <texto>` ou `estatísticas do texto: <texto>`) |
| `rag`         | Responde só da base `exemplos/` (`.md`/`.txt`) com citações `[fonte]`, ou recusa sem evidência (`consulte a base: <pergunta>`) — ver seção RAG |

Se nenhuma ferramenta se aplica, o agente diz isso e sugere o que sabe fazer,
em vez de inventar resposta.

## RAG (busca em documentos com citações)

O `rag.py` indexa os documentos `.md`/`.txt` de uma pasta (a base de
exemplo fica em `exemplos/`), busca os trechos mais relevantes para a
pergunta com **TF-IDF** (similaridade de cosseno, só biblioteca padrão) e
responde **só com frases copiadas da base**, cada uma com a citação da
fonte. Sem evidência suficiente — pontuação baixa ou menos da metade dos
termos da pergunta no trecho — ele recusa em vez de inventar:

```bash
python rag.py "o que é TF-IDF e para que serve na busca?"
# - TF-IDF é uma técnica de busca lexical que pesa cada palavra pela frequência no documento e pela raridade na coleção. [rag.md]

python rag.py "qual a capital da França?"
# Não encontrei evidência suficiente na base para responder.

python rag.py --base exemplos --buscar "como Python automatiza tarefas?"
# mostra os trechos recuperados e a pontuação de cada um

python agente.py "consulte a base: o que é TF-IDF?"   # mesma busca, via agente
```

É um RAG de estudo: a busca é lexical (TF-IDF, sem embeddings) e a resposta
é extrativa (frases da base, sem LLM nem chave de API). A estrutura —
indexar, recuperar, responder com citações e recusar sem evidência — é a
mesma que depois recebe embeddings e um LLM de verdade.

A avaliação com perguntas-teste (fonte esperada ou recusa) roda com:

```bash
python eval_rag.py
# 7/7 casos passaram.
```

## Testes

30 testes (17 do agente + 13 do RAG), só com `unittest` da biblioteca
padrão (o CI roda em Python 3.11 e 3.12, sem instalar nada):

```bash
python -m unittest -v
```

## Próximos passos (bootcamp)

- Trocar o roteador de regras por um LLM com chamada de ferramentas;
- Ligar o conversor numa API de cotação de verdade;
- Memória de conversa entre execuções.

## Licença

MIT — ver [LICENSE](LICENSE).
