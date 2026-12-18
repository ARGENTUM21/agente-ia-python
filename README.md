# Agente de IA em Python (estudo)

Agente simples com ferramentas, feito como estudo do bootcamp
**Bradesco — Agentes de IA do Zero a Prática (DIO)**, que estou cursando.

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

python agente.py "converta 100 USD para BRL"
# US$ 100 = R$ 543.00 (cotação de estudo)

python agente.py "resuma: Python automatiza tarefas repetitivas. Agentes de IA usam ferramentas para agir. Este é um estudo."
# Python automatiza tarefas repetitivas. Agentes de IA usam ferramentas para agir.
```

## Ferramentas

| Ferramenta    | O que faz                                             |
|---------------|-------------------------------------------------------|
| `calculadora` | Expressões aritméticas e porcentagem (entrada validada, sem `eval` livre) |
| `conversor`   | USD ↔ BRL com cotação fixa de estudo (num agente real viria de API) |
| `resumo`      | Resumo extrativo: primeiras frases do texto           |

Se nenhuma ferramenta se aplica, o agente diz isso e sugere o que sabe fazer,
em vez de inventar resposta.

## Testes

```bash
python -m unittest -v
```

## Próximos passos (bootcamp)

- Trocar o roteador de regras por um LLM com chamada de ferramentas;
- Ligar o conversor numa API de cotação de verdade;
- Memória de conversa entre execuções.
