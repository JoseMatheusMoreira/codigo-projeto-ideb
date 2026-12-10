"""Avalia transformacoes log1p sem consultar o conjunto de teste na selecao."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import KFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
BASE_PATH = PROCESSED / "base_ideb_censo_ibge_2024.csv"

TARGET = "VL_OBSERVADO_2025"
ID_COL = "CO_MUNICIPIO"
ALPHA_VALUES = [0.01, 0.1, 1.0, 10.0, 100.0]
LOG_CENSO_FEATURES = [
    "n_escolas",
    "total_matriculas_fund_ai",
    "media_matriculas_fund_ai",
    "mediana_matriculas_fund_ai",
]
LOG_IBGE_FEATURES = [
    "PIB_2023_mil_reais",
    "POPULACAO_2022",
    "PIB_PER_CAPITA_2023_APROX",
]


def metrics(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": float(root_mean_squared_error(y_true, y_pred)),
        "R2": float(r2_score(y_true, y_pred)),
    }


def make_model(columns: list[str], log_features: list[str], alpha: float) -> Pipeline:
    log_columns = [column for column in log_features if column in columns]
    linear_columns = [column for column in columns if column not in log_columns]
    transformers = []

    if log_columns:
        log_pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("log1p", FunctionTransformer(np.log1p, validate=False)),
            ("scaler", StandardScaler()),
        ])
        transformers.append(("log1p", log_pipeline, log_columns))
    if linear_columns:
        linear_pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ])
        transformers.append(("linear", linear_pipeline, linear_columns))

    return Pipeline([
        ("preprocessamento", ColumnTransformer(transformers=transformers)),
        ("modelo", Ridge(alpha=alpha)),
    ])


def preparar_dados() -> tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series, dict[str, list[str]], pd.DataFrame]:
    base = pd.read_csv(BASE_PATH)
    numeric = base.select_dtypes(include="number").columns.tolist()
    all_features = [column for column in numeric if column not in {ID_COL, TARGET}]
    ideb = ["VL_OBSERVADO_2023"]
    ibge = [column for column in all_features if column.startswith(("PIB_", "POPULACAO_"))]
    censo = [column for column in all_features if column not in ideb + ibge]
    groups = {
        "baseline_raw": {"columns": ideb + censo, "log_features": []},
        "baseline_log1p": {"columns": ideb + censo, "log_features": LOG_CENSO_FEATURES},
        "ibge_raw": {"columns": ideb + censo + ibge, "log_features": []},
        "ibge_log1p": {
            "columns": ideb + censo + ibge,
            "log_features": LOG_CENSO_FEATURES + LOG_IBGE_FEATURES,
        },
    }

    log_candidates = LOG_CENSO_FEATURES + LOG_IBGE_FEATURES
    if (base[log_candidates] < 0).any().any():
        raise ValueError("Há valores negativos nas variáveis selecionadas para log1p.")

    X_train, X_temp, y_train, y_temp, id_train, id_temp = train_test_split(
        base[all_features], base[TARGET], base[ID_COL], test_size=0.30, random_state=42
    )
    X_valid, X_test, y_valid, y_test, id_valid, id_test = train_test_split(
        X_temp, y_temp, id_temp, test_size=0.50, random_state=42
    )
    X_dev = pd.concat([X_train, X_valid])
    y_dev = pd.concat([y_train, y_valid])
    test_info = base.loc[id_test.index, [ID_COL, "SG_UF"]].reset_index(drop=True)
    return X_dev, y_dev, X_test.reset_index(drop=True), y_test.reset_index(drop=True), groups, test_info


def assimetria(base: pd.DataFrame) -> pd.DataFrame:
    columns = LOG_CENSO_FEATURES + LOG_IBGE_FEATURES
    return pd.DataFrame({"variavel": columns, "assimetria": [base[column].skew() for column in columns]})


def avaliar_cv(X_dev: pd.DataFrame, y_dev: pd.Series, groups: dict[str, dict[str, list[str]]]) -> tuple[pd.DataFrame, pd.DataFrame]:
    kfold = KFold(n_splits=5, shuffle=True, random_state=42)
    rows = []
    for experiment, definition in groups.items():
        columns = definition["columns"]
        for alpha in ALPHA_VALUES:
            for fold, (train_idx, valid_idx) in enumerate(kfold.split(X_dev), start=1):
                model = make_model(columns, definition["log_features"], alpha)
                model.fit(X_dev.iloc[train_idx][columns], y_dev.iloc[train_idx])
                result = metrics(y_dev.iloc[valid_idx], model.predict(X_dev.iloc[valid_idx][columns]))
                rows.append({
                    "experimento": experiment,
                    "alpha": alpha,
                    "fold": fold,
                    "n_variaveis": len(columns),
                    "variaveis_log1p": ", ".join(definition["log_features"]) or "nenhuma",
                    **result,
                })
    detail = pd.DataFrame(rows)
    summary = (
        detail.groupby(["experimento", "alpha", "n_variaveis", "variaveis_log1p"], dropna=False)
        .agg(
            media_MAE=("MAE", "mean"),
            desvio_MAE=("MAE", "std"),
            media_RMSE=("RMSE", "mean"),
            desvio_RMSE=("RMSE", "std"),
            media_R2=("R2", "mean"),
            desvio_R2=("R2", "std"),
        )
        .reset_index()
        .sort_values(["media_RMSE", "desvio_RMSE", "media_MAE"])
        .reset_index(drop=True)
    )
    return detail, summary


def erros_por_faixa(predictions: pd.DataFrame) -> pd.DataFrame:
    frame = predictions.copy()
    frame["erro"] = frame["y_real"] - frame["y_predito"]
    frame["erro_absoluto"] = frame["erro"].abs()
    frame["faixa_ideb_real"] = pd.qcut(frame["y_real"], 4, duplicates="drop")
    return frame.groupby("faixa_ideb_real", observed=True).agg(
        n_municipios=("y_real", "size"),
        IDEB_medio_real=("y_real", "mean"),
        IDEB_medio_predito=("y_predito", "mean"),
        erro_medio=("erro", "mean"),
        MAE=("erro_absoluto", "mean"),
    ).reset_index()


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    base = pd.read_csv(BASE_PATH)
    skewness = assimetria(base)
    skewness.to_csv(RESULTS / "transformacoes_assimetria.csv", index=False, encoding="utf-8")

    X_dev, y_dev, X_test, y_test, groups, test_info = preparar_dados()
    detail, summary = avaliar_cv(X_dev, y_dev, groups)
    detail.to_csv(RESULTS / "transformacoes_cv_detalhada.csv", index=False, encoding="utf-8")
    summary.to_csv(RESULTS / "transformacoes_cv_resumo.csv", index=False, encoding="utf-8")

    selected = summary.iloc[0]
    selected_experiment = str(selected["experimento"])
    selected_alpha = float(selected["alpha"])
    definition = groups[selected_experiment]
    final_model = make_model(definition["columns"], definition["log_features"], selected_alpha)
    final_model.fit(X_dev[definition["columns"]], y_dev)
    predictions = final_model.predict(X_test[definition["columns"]])
    test_predictions = pd.DataFrame({
        "CO_MUNICIPIO": test_info[ID_COL],
        "SG_UF": test_info["SG_UF"],
        "y_real": y_test,
        "y_predito": predictions,
    })
    test_predictions.to_csv(RESULTS / "predicoes_teste_transformacoes.csv", index=False, encoding="utf-8")
    erros = erros_por_faixa(test_predictions)
    erros.to_csv(RESULTS / "transformacoes_erros_por_faixa.csv", index=False, encoding="utf-8")

    report = {
        "protocolo": "5-fold CV no desenvolvimento; teste separado e avaliado uma vez",
        "n_desenvolvimento": int(len(X_dev)),
        "n_teste": int(len(y_test)),
        "test_used_for_selection": False,
        "transformacoes_avaliadas": {
            name: definition["log_features"] for name, definition in groups.items()
        },
        "criterio_selecao": "menor media_RMSE; desempate por desvio_RMSE e media_MAE",
        "configuracao_selecionada": {
            "experimento": selected_experiment,
            "alpha": selected_alpha,
            "variaveis_log1p": definition["log_features"],
            "cv": {
                "MAE_medio": float(selected["media_MAE"]),
                "MAE_desvio": float(selected["desvio_MAE"]),
                "RMSE_medio": float(selected["media_RMSE"]),
                "RMSE_desvio": float(selected["desvio_RMSE"]),
                "R2_medio": float(selected["media_R2"]),
                "R2_desvio": float(selected["desvio_R2"]),
            },
        },
        "teste_avaliado_uma_vez": metrics(y_test, predictions),
    }
    (RESULTS / "transformacoes_modelo_final.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("\nAssimetria das candidatas:")
    print(skewness.to_string(index=False))
    print("\nResumo das configurações:")
    print(summary.head(12).to_string(index=False))
    print("\nErros por faixa:")
    print(erros.to_string(index=False))


if __name__ == "__main__":
    main()
