"""Testes do agente. Rodar: python -m unittest -v"""

import unittest

from agente import Agente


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


if __name__ == "__main__":
    unittest.main()
