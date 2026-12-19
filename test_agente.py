"""Testes do agente. Rodar: python -m unittest -v"""

import io
import unittest
from contextlib import redirect_stdout

from agente import (
    Agente,
    ExpressaoNaoSuportada,
    avaliar_expressao,
    ferramenta_calculadora,
    main,
)


class TestAgente(unittest.TestCase):
    def test_porcentagem(self):
        agente = Agente()
        self.assertIn("= 30", agente.executar("quanto é 15% de 200?"))
        self.assertTrue(agente.passos[0].startswith("ferramenta: calculadora"))

    def test_expressao(self):
        self.assertIn("= 14", Agente().executar("calcule 2 + 3 * 4"))

    def test_conversao(self):
        resposta = Agente().executar("converta 100 USD para BRL")
        self.assertIn("R$ 543.00", resposta)

    def test_resumo(self):
        texto = "resuma: Python automatiza tarefas. Agentes usam ferramentas. Terceira frase fora."
        resposta = Agente().executar(texto)
        self.assertIn("Python automatiza", resposta)
        self.assertNotIn("Terceira", resposta)

    def test_sem_ferramenta_explica_limites(self):
        resposta = Agente().executar("qual a capital da França?")
        self.assertIn("Não sei resolver", resposta)

    def test_calculadora_rejeita_codigo(self):
        resposta = Agente().executar("calcule __import__('os')")
        self.assertNotIn("os", resposta.split("=")[-1])


class TestAvaliadorAst(unittest.TestCase):
    def test_potencia_e_parenteses(self):
        self.assertEqual(avaliar_expressao("2 ** 10"), 1024)
        self.assertEqual(avaliar_expressao("(2 + 3) * 4"), 20)
        self.assertIn("= 1024", Agente().executar("calcule 2 ** 10"))

    def test_unario_e_modulo(self):
        self.assertEqual(avaliar_expressao("-5 + 3"), -2)
        self.assertEqual(avaliar_expressao("10 % 3"), 1)

    def test_divisao_por_zero(self):
        with self.assertRaises(ZeroDivisionError):
            avaliar_expressao("1 / 0")
        self.assertIn("divisão por zero", ferramenta_calculadora("1 / 0"))
        self.assertIn("divisão por zero", Agente().executar("calcule 1 / 0"))

    def test_rejeita_nomes_e_chamadas(self):
        for expressao in ("__import__('os')", "x + 1", "abs(-1)", "'a' * 3"):
            with self.subTest(expressao=expressao):
                with self.assertRaises(ExpressaoNaoSuportada):
                    avaliar_expressao(expressao)
                self.assertIn("não suportada", ferramenta_calculadora(expressao))


class TestFerramentaTexto(unittest.TestCase):
    def test_conte_as_palavras(self):
        resposta = Agente().executar("conte as palavras de: Olá mundo. Tudo bem?")
        self.assertIn("4 palavras", resposta)
        self.assertIn("2 frases", resposta)
        self.assertIn("20 caracteres", resposta)

    def test_estatisticas_do_texto(self):
        agente = Agente()
        resposta = agente.executar("estatísticas do texto: Python é legal")
        self.assertIn("3 palavras", resposta)
        self.assertIn("1 frase", resposta)
        self.assertTrue(agente.passos[0].startswith("ferramenta: texto"))


class TestConversorEuro(unittest.TestCase):
    def test_euro_para_real(self):
        resposta = Agente().executar("converta 100 EUR para BRL")
        self.assertIn("R$ 585.00", resposta)
        self.assertIn("cotação fixa de estudo", resposta)

    def test_real_para_euro(self):
        resposta = Agente().executar("converta 585 reais para euros")
        self.assertIn("€ 100.00", resposta)


class TestCli(unittest.TestCase):
    def _rodar_main(self, argv):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = main(argv)
        return codigo, saida.getvalue()

    def test_ferramentas(self):
        codigo, saida = self._rodar_main(["--ferramentas"])
        self.assertEqual(codigo, 0)
        for nome in ("calculadora", "conversor", "resumo", "texto"):
            self.assertIn(nome, saida)

    def test_passos(self):
        codigo, saida = self._rodar_main(["--passos", "calcule", "2", "+", "3"])
        self.assertEqual(codigo, 0)
        self.assertIn("2 + 3 = 5", saida)
        self.assertIn("Passos:", saida)
        self.assertIn("ferramenta: calculadora", saida)

    def test_sem_objetivo_mostra_ajuda(self):
        codigo, saida = self._rodar_main([])
        self.assertEqual(codigo, 2)
        self.assertIn("--ferramentas", saida)


if __name__ == "__main__":
    unittest.main()
