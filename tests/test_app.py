import shutil
import tempfile
import unittest
from pathlib import Path

import streamlit as st
from streamlit.testing.v1 import AppTest


class InsightTests(unittest.TestCase):
    def test_lideranca_respeita_o_filtro_em_empate_e_diferencas_pequenas(self):
        # Usar o fluxo real de leitura do CSV, sem tocar na base do projeto.
        with tempfile.TemporaryDirectory() as pasta:
            app = Path(pasta) / "app.py"
            shutil.copyfile(Path(__file__).resolve().parents[1] / "app.py", app)
            csv = app.parent / "dados" / "acesso_internet.csv"
            csv.parent.mkdir()
            csv.write_text(
                "País,Ano,Acesso à Internet (%)\n"
                "Brasil,2024,50\nChile,2024,50\n"
                "Brasil,2023,50.003\nChile,2023,50\n"
                "Brasil,2022,49.997\nChile,2022,50\n",
                encoding="utf-8",
            )
            st.cache_data.clear()
            self.addCleanup(st.cache_data.clear)
            painel = AppTest.from_file(str(app), default_timeout=15).run()
            self.assertFalse(painel.exception)
            painel.multiselect[0].set_value(["Chile"]).run()
            for ano in (2024, 2023, 2022):
                with self.subTest(ano=ano):
                    painel.selectbox[0].set_value(ano).run()
                    self.assertFalse(painel.exception)
                    self.assertEqual(painel.metric[0].value, "Chile")
                    texto = next(m.value for m in painel.markdown if 'class="insight"' in m.value)
                    self.assertIn(f"Em {ano},", texto)
                    self.assertIn("50.00% (Chile)", texto)
                    self.assertIn("Brasil, como referência", texto)

            painel.multiselect[0].set_value(["Brasil"]).run()
            self.assertFalse(painel.exception)
            self.assertTrue(any("o Brasil atingiu o maior percentual" in m.value for m in painel.markdown))
