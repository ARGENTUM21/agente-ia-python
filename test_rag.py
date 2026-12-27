"""Testes do RAG. Rodar: python -m unittest -v (ou pytest)."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import eval_rag
from agente import Agente
from rag import SEM_EVIDENCIA, indexar_pasta, main, responder, tokenizar


class TestRag(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.indice = indexar_pasta("exemplos")

    def test_indexa_md_e_txt(self):
        fontes = {t.fonte for t in self.indice.trechos}
        self.assertEqual(fontes, {"python.md", "rag.md", "agentes.txt"})

    def test_busca_ordena_por_relevancia(self):
        resultados = self.indice.buscar("o que é TF-IDF na busca?")
        self.assertTrue(resultados)
        self.assertEqual(resultados[0].trecho.fonte, "rag.md")
        pontuacoes = [r.pontuacao for r in resultados]
        self.assertEqual(pontuacoes, sorted(pontuacoes, reverse=True))

    def test_resposta_extrativa_com_citacao(self):
        resposta = responder(
            "Como Python ajuda a automatizar tarefas repetitivas?", self.indice
        )
        self.assertIn("[python.md]", resposta)
        # Extrativa: a frase vem literal da base, não é texto gerado.
        self.assertIn("Python ajuda a automatizar tarefas repetitivas", resposta)

    def test_recusa_sem_evidencia(self):
        for pergunta in ("Qual a capital da França?",
                         "Como fazer bolo de chocolate?"):
            with self.subTest(pergunta=pergunta):
                self.assertEqual(responder(pergunta, self.indice), SEM_EVIDENCIA)

    def test_recusa_pergunta_so_de_stopwords(self):
        self.assertEqual(responder("o que é isso?", self.indice), SEM_EVIDENCIA)

    def test_tokenizar_ignora_acento_e_plural(self):
        self.assertEqual(tokenizar("As Tarefas e as automações"),
                         ["tarefa", "automacao"])
        self.assertEqual(tokenizar("automação"), tokenizar("automacao"))

    def test_pasta_inexistente(self):
        with self.assertRaises(FileNotFoundError):
            indexar_pasta("pasta-que-nao-existe")

    def test_base_temporaria_ignora_outras_extensoes(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "nota.md").write_text(
                "# Nota\n\nO servidor reinicia toda madrugada.\n", encoding="utf-8"
            )
            Path(pasta, "ignorado.csv").write_text(
                "servidor,madrugada\n", encoding="utf-8"
            )
            indice = indexar_pasta(pasta)
        self.assertEqual([t.fonte for t in indice.trechos], ["nota.md"])
        self.assertIn("[nota.md]",
                      responder("quando o servidor reinicia?", indice))


class TestRagNoAgente(unittest.TestCase):
    def test_ferramenta_rag_via_agente(self):
        agente = Agente()
        resposta = agente.executar("consulte a base: o que é TF-IDF?")
        self.assertIn("[rag.md]", resposta)
        self.assertTrue(agente.passos[0].startswith("ferramenta: rag"))

    def test_agente_recusa_fora_da_base(self):
        resposta = Agente().executar("base: qual a capital da França?")
        self.assertEqual(resposta, SEM_EVIDENCIA)


class TestCliRag(unittest.TestCase):
    def _rodar_main(self, argv):
        saida, erros = io.StringIO(), io.StringIO()
        with redirect_stdout(saida), redirect_stderr(erros):
            codigo = main(argv)
        return codigo, saida.getvalue(), erros.getvalue()

    def test_cli_responde_com_citacao(self):
        codigo, saida, _ = self._rodar_main(["o", "que", "é", "TF-IDF?"])
        self.assertEqual(codigo, 0)
        self.assertIn("[rag.md]", saida)

    def test_cli_base_inexistente(self):
        codigo, _, erros = self._rodar_main(["--base", "nada", "pergunta?"])
        self.assertEqual(codigo, 2)
        self.assertIn("não encontrada", erros)

    def test_avaliacao_passa(self):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = eval_rag.avaliar()
        self.assertEqual(codigo, 0)
        self.assertIn(f"{len(eval_rag.CASOS)}/{len(eval_rag.CASOS)}", saida.getvalue())


if __name__ == "__main__":
    unittest.main()
