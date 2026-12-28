import json
import unittest
from unittest.mock import patch

import requests

from main import buscar_dados


REGISTRO = {"countryiso3code": "BRA", "date": "2024", "value": 84.46}


def resposta(conteudo, status=200):
    retorno = requests.Response()
    retorno.status_code = status
    retorno._content = conteudo if isinstance(conteudo, bytes) else json.dumps(conteudo).encode()
    return retorno


@patch("main.requests.get")
class ColetaTests(unittest.TestCase):
    def test_normaliza_dados_e_ignora_observacao_sem_valor(self, get):
        get.return_value = resposta([{}, [REGISTRO, dict(REGISTRO, date="2023", value=None)]])
        dados = buscar_dados()
        self.assertEqual(dados.values.tolist(), [["Brasil", 2024, 84.46]])
        self.assertEqual(get.call_args.kwargs["timeout"], 30)

    def test_erro_http_tem_precedencia_sobre_json_invalido(self, get):
        get.return_value = resposta(b"indisponivel", status=503)
        with self.assertRaises(requests.HTTPError):
            buscar_dados()

    def test_rejeita_conteudo_nao_json(self, get):
        get.return_value = resposta(b"<html>erro</html>")
        with self.assertRaisesRegex(ValueError, "JSON inválido"):
            buscar_dados()

    def test_rejeita_estrutura_inesperada(self, get):
        for conteudo in (None, {}, [{"message": []}], [None, []], [{}, None], [{}, {}]):
            with self.subTest(conteudo=conteudo), self.assertRaisesRegex(ValueError, "Resposta inesperada"):
                get.return_value = resposta(conteudo)
                buscar_dados()

    def test_rejeita_registro_incompleto_ou_pais_desconhecido(self, get):
        for item in (None, {"value": 10}, dict(REGISTRO, countryiso3code="XXX"),
                     dict(REGISTRO, countryiso3code=[])):
            with self.subTest(item=item), self.assertRaisesRegex(ValueError, "[Rr]egistro 2"):
                get.return_value = resposta([{}, [REGISTRO, item]])
                buscar_dados()

    def test_nao_trunca_ano_nem_converte_booleano_em_percentual(self, get):
        for item in (dict(REGISTRO, date=2023.5), dict(REGISTRO, value=True)):
            with self.subTest(item=item), self.assertRaises(ValueError):
                get.return_value = resposta([{}, [item]])
                buscar_dados()

    def test_resposta_sem_observacoes_uteis(self, get):
        for itens in ([], [dict(REGISTRO, value=None)]):
            with self.subTest(itens=itens), self.assertRaisesRegex(RuntimeError, "Nenhum dado"):
                get.return_value = resposta([{}, itens])
                buscar_dados()
