"""Integra os arquivos municipais do IBGE à base do projeto.

Os arquivos de entrada são baixados manualmente das tabelas 5938 e 9514 do
SIDRA e ficam em ``data/raw``. O PIB per capita é calculado como PIB de 2023
dividido pela população do Censo 2022; portanto, é um indicador aproximado.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
PIB_FILE = RAW / "pib_municipios_2023.csv"
POP_FILE = RAW / "censo_2022.csv"


def municipality_key(series: pd.Series) -> pd.Series:
    return series.astype("string").map(normalize_municipality)


def normalize_municipality(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = text.upper().strip()
    text = re.sub(r"\s*\(([A-Z]{2})\)$", r" - \1", text)
    text = re.sub(r"\s*[-–—]\s*", " - ", text)
    text = re.sub(r"\s+", " ", text).strip()
    aliases = {
        "SAO LUIZ - RR": "SAO LUIZ DO ANAUA - RR",
        "ACU - RN": "ASSU - RN",
        "ARES - RN": "AREZ - RN",
        "UNAS - BA": "UNA - BA",
    }
    return aliases.get(text, text)


def numeric_value(value: object) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(" ", "")
    if "," in text and "." not in text:
        text = text.replace(",", ".")
    else:
        text = text.replace(".", "").replace(",", ".")
    return pd.to_numeric(text, errors="coerce")


def read_pib() -> pd.DataFrame:
    pib = pd.read_csv(
        PIB_FILE,
        sep=";",
        skiprows=4,
        header=None,
        names=["NO_MUNICIPIO_MANUAL", "PIB_2023_mil_reais"],
    )
    pib["PIB_2023_mil_reais"] = pib["PIB_2023_mil_reais"].map(numeric_value)
    pib["chave_municipio"] = municipality_key(pib["NO_MUNICIPIO_MANUAL"])
    pib = pib[pib["PIB_2023_mil_reais"].notna()].copy()
    return pib[["chave_municipio", "NO_MUNICIPIO_MANUAL", "PIB_2023_mil_reais"]]


def read_population() -> pd.DataFrame:
    population = pd.read_csv(
        POP_FILE,
        sep=";",
        skiprows=6,
        header=None,
        names=["NO_MUNICIPIO_MANUAL", "forma_idade", "POPULACAO_2022"],
    )
    population["POPULACAO_2022"] = population["POPULACAO_2022"].map(numeric_value)
    population["chave_municipio"] = municipality_key(population["NO_MUNICIPIO_MANUAL"])
    population = population[population["POPULACAO_2022"].notna()].copy()
    return population[["chave_municipio", "POPULACAO_2022"]]


def build_ibge_table(base: pd.DataFrame) -> tuple[pd.DataFrame, int, int]:
    pib = read_pib()
    population = read_population()
    if pib["chave_municipio"].duplicated().any():
        raise ValueError("O arquivo de PIB possui municípios duplicados.")
    if population["chave_municipio"].duplicated().any():
        raise ValueError("O arquivo de população possui municípios duplicados.")

    manual = pib.merge(population, on="chave_municipio", how="outer", validate="one_to_one")
    if manual[["PIB_2023_mil_reais", "POPULACAO_2022"]].isna().any().any():
        raise ValueError("Há municípios sem PIB ou população nos arquivos manuais.")

    base_lookup = base[["CO_MUNICIPIO", "NO_MUNICIPIO", "SG_UF"]].copy()
    base_lookup["chave_municipio"] = municipality_key(
        base_lookup["NO_MUNICIPIO"] + " - " + base_lookup["SG_UF"]
    )
    joined = base_lookup.merge(manual, on="chave_municipio", how="left", validate="one_to_one")
    missing = int(joined["PIB_2023_mil_reais"].isna().sum())
    if missing:
        raise ValueError(f"{missing} municípios da base do projeto não foram encontrados nos arquivos do IBGE.")

    ibge = joined[["CO_MUNICIPIO", "NO_MUNICIPIO_MANUAL", "PIB_2023_mil_reais", "POPULACAO_2022"]].copy()
    ibge = ibge.rename(columns={"NO_MUNICIPIO_MANUAL": "NO_MUNICIPIO"})
    ibge["NO_MUNICIPIO"] = ibge["NO_MUNICIPIO"].str.replace(
        r"\s*\(([A-Z]{2})\)$", r" - \1", regex=True
    )
    ibge["PIB_2023_mil_reais"] = ibge["PIB_2023_mil_reais"].astype("int64")
    ibge["POPULACAO_2022"] = ibge["POPULACAO_2022"].astype("int64")
    ibge["PIB_PER_CAPITA_2023_APROX"] = (
        ibge["PIB_2023_mil_reais"] * 1000 / ibge["POPULACAO_2022"]
    )
    return ibge, len(pib), len(population)


def main() -> dict:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)

    if not PIB_FILE.exists() or not POP_FILE.exists():
        raise FileNotFoundError(
            "Coloque pib_municipios_2023.csv e censo_2022.csv em data/raw antes de executar a etapa 8."
        )

    base = pd.read_csv(PROCESSED / "base_ideb_censo_2024.csv")
    base["CO_MUNICIPIO"] = pd.to_numeric(base["CO_MUNICIPIO"], errors="raise").astype("int64")
    ibge, pib_rows, population_rows = build_ibge_table(base)

    if ibge["CO_MUNICIPIO"].duplicated().any():
        raise ValueError("A base IBGE ficou com municípios duplicados.")
    if (ibge["POPULACAO_2022"] <= 0).any():
        raise ValueError("Há população não positiva na base IBGE.")

    ibge.to_csv(PROCESSED / "ibge_municipios_2022_2023.csv", index=False, encoding="utf-8")
    integrada = base.merge(ibge, on="CO_MUNICIPIO", how="left", validate="one_to_one")
    integrada.to_csv(PROCESSED / "base_ideb_censo_ibge_2024.csv", index=False, encoding="utf-8")

    report = {
        "pib_linhas_arquivo_manual": int(pib_rows),
        "populacao_linhas_arquivo_manual": int(population_rows),
        "ibge_linhas_integradas": int(len(ibge)),
        "base_antes": int(len(base)),
        "base_depois": int(len(integrada)),
        "municipios_sem_ibge": int(integrada["PIB_2023_mil_reais"].isna().sum()),
        "chaves_duplicadas_ibge": int(ibge["CO_MUNICIPIO"].duplicated().sum()),
        "observacao_pib_per_capita": "PIB 2023 / população do Censo 2022; indicador aproximado por diferença de ano.",
    }
    (RESULTS / "integracao_ibge.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
