# Agente de IA em Python (estudo)

![Agente de IA em Python](docs/capa.svg)

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue) [![testes](https://github.com/ARGENTUM21/agente-ia-python/actions/workflows/testes.yml/badge.svg)](https://github.com/ARGENTUM21/agente-ia-python/actions/workflows/testes.yml) ![licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green) ![testes](https://img.shields.io/badge/testes-17%20testes-brightgreen)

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

Se nenhuma ferramenta se aplica, o agente diz isso e sugere o que sabe fazer,
em vez de inventar resposta.

## Testes

17 testes, só com `unittest` da biblioteca padrão (o CI roda em Python
3.11 e 3.12, sem instalar nada):

```bash
python -m unittest -v
```

## Próximos passos (bootcamp)

- Trocar o roteador de regras por um LLM com chamada de ferramentas;
- Ligar o conversor numa API de cotação de verdade;
- Memória de conversa entre execuções.

## Licença

MIT — ver [LICENSE](LICENSE).
