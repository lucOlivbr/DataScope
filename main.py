from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import requests

from qualidade_dados import validar_dados

# Dados do Banco Mundial: população que utiliza a internet (%)
URL = (
    "https://api.worldbank.org/v2/country/"
    "BRA;ARG;CHL/indicator/IT.NET.USER.ZS"
)
PAISES = {"BRA": "Brasil", "ARG": "Argentina", "CHL": "Chile"}


def buscar_dados() -> pd.DataFrame:
    """Valida a resposta do Banco Mundial antes de gerar arquivos locais."""
    resposta = requests.get(
        URL,
        params={"format": "json", "date": "2000:2024", "per_page": 1000},
        timeout=30,
    )
    resposta.raise_for_status()
    try:
        conteudo = resposta.json()
    except ValueError as erro:
        raise ValueError("O Banco Mundial retornou JSON inválido.") from erro

    if not (
        isinstance(conteudo, list)
        and len(conteudo) == 2
        and isinstance(conteudo[0], dict)
        and isinstance(conteudo[1], list)
    ):
        raise ValueError("Resposta inesperada do Banco Mundial: esperados metadados e lista de dados.")

    registros = []
    for indice, item in enumerate(conteudo[1], start=1):
        if not isinstance(item, dict) or not {"countryiso3code", "date", "value"} <= item.keys():
            raise ValueError(f"Registro {indice} do Banco Mundial incompleto ou inválido.")
        codigo = item["countryiso3code"]
        if not isinstance(codigo, str) or codigo not in PAISES:
            raise ValueError(f"País inválido no registro {indice} do Banco Mundial.")
        if item["value"] is not None:
            registros.append({
                "País": PAISES[codigo],
                "Ano": item["date"],
                "Acesso à Internet (%)": item["value"],
            })

    if not registros:
        raise RuntimeError("Nenhum dado disponível.")
    return validar_dados(pd.DataFrame(registros))


def main():
    print("Buscando dados reais do Banco Mundial...")
    df = buscar_dados()
    Path("dados").mkdir(exist_ok=True)

    df.to_csv(
        "dados/acesso_internet.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("Base de dados CSV salva com sucesso!")

    for pais, grupo in df.groupby("País"):
        plt.plot(
            grupo["Ano"],
            grupo["Acesso à Internet (%)"],
            label=pais
        )

    plt.title("Evolução do acesso à internet")
    plt.xlabel("Ano")
    plt.ylabel("População conectada (%)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig("grafico_internet.png", dpi=160)

    print("Gráfico gerado com sucesso!")


if __name__ == "__main__":
    main()
