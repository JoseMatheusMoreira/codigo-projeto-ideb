"""Executa novos experimentos de regressão com variáveis adicionais do Censo.

As variáveis de docentes e turmas foram investigadas anteriormente, mas ficaram
fora da primeira agregação municipal. Aqui elas são agregadas e testadas como
um bloco separado, sem substituir o baseline já registrado.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
BASE_PATH = PROCESSED / "base_ideb_censo_ibge_2024.csv"
CENSO_PATH = PROCESSED / "censo_escolar_2024_municipal_ativa_anos_iniciais_sem_nulos.csv"

EXTRA_FEATURES = [
    "total_doc_fund_ai",
    "media_doc_fund_ai",
    "mediana_doc_fund_ai",
    "total_tur_fund_ai",
    "media_tur_fund_ai",
    "mediana_tur_fund_ai",
    "prop_zero_doc_tur",
]


def regression_metrics(y_true: pd.Series, y_pred) -> dict[str, float]:
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": float(root_mean_squared_error(y_true, y_pred)),
        "R2": float(r2_score(y_true, y_pred)),
    }


def make_model(name: str, alpha: float = 1.0) -> Pipeline:
    if name == "ridge":
        estimator = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", Ridge(alpha=alpha)),
        ])
    elif name == "random_forest":
        estimator = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", RandomForestRegressor(
                n_estimators=300,
                max_depth=12,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1,
            )),
        ])
    elif name == "hist_gradient_boosting":
        estimator = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", HistGradientBoostingRegressor(
                max_iter=300,
                learning_rate=0.05,
                max_leaf_nodes=15,
                l2_regularization=1.0,
                random_state=42,
            )),
        ])
    else:
        estimator = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", DummyRegressor(strategy="mean")),
        ])
    return estimator


def aggregate_extra_censo() -> pd.DataFrame:
    censo = pd.read_csv(CENSO_PATH, sep=";", encoding="utf-8-sig")
    censo["CO_MUNICIPIO"] = pd.to_numeric(censo["CO_MUNICIPIO"], errors="raise").astype("int64")
    grouped = censo.groupby("CO_MUNICIPIO", as_index=False).agg(
        total_doc_fund_ai=("QT_DOC_FUND_AI", "sum"),
        media_doc_fund_ai=("QT_DOC_FUND_AI", "mean"),
        mediana_doc_fund_ai=("QT_DOC_FUND_AI", "median"),
        total_tur_fund_ai=("QT_TUR_FUND_AI", "sum"),
        media_tur_fund_ai=("QT_TUR_FUND_AI", "mean"),
        mediana_tur_fund_ai=("QT_TUR_FUND_AI", "median"),
        prop_zero_doc_tur=(
            "QT_DOC_FUND_AI",
            lambda values: ((values == 0) & (censo.loc[values.index, "QT_TUR_FUND_AI"] == 0)).mean(),
        ),
    )
    grouped.to_csv(RESULTS / "censo_doc_tur_municipal.csv", index=False, encoding="utf-8")
    return grouped


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    base = pd.read_csv(BASE_PATH)
    extra = aggregate_extra_censo()
    base["CO_MUNICIPIO"] = pd.to_numeric(base["CO_MUNICIPIO"], errors="raise").astype("int64")
    expanded = base.merge(extra, on="CO_MUNICIPIO", how="left", validate="one_to_one")
    if expanded[EXTRA_FEATURES].isna().any().any():
        raise ValueError("Há municípios sem as variáveis adicionais do Censo.")

    target = "VL_OBSERVADO_2025"
    id_col = "CO_MUNICIPIO"
    numeric = expanded.select_dtypes(include="number").columns.tolist()
    all_features = [c for c in numeric if c not in {id_col, target}]
    ideb = ["VL_OBSERVADO_2023"]
    ibge = [c for c in all_features if c.startswith(("PIB_", "POPULACAO_"))]
    censo = [c for c in all_features if c not in ideb + ibge + EXTRA_FEATURES]
    groups = {
        "ideb_censo_baseline": ideb + censo,
        "ideb_censo_extra": ideb + censo + EXTRA_FEATURES,
        "ideb_censo_ibge": ideb + censo + ibge,
        "ideb_censo_extra_ibge": ideb + censo + EXTRA_FEATURES + ibge,
    }

    X_train, X_temp, y_train, y_temp, id_train, id_temp = train_test_split(
        expanded[all_features], expanded[target], expanded[id_col], test_size=0.30, random_state=42
    )
    X_valid, X_test, y_valid, y_test, id_valid, id_test = train_test_split(
        X_temp, y_temp, id_temp, test_size=0.50, random_state=42
    )

    alpha_values = [0.01, 0.1, 1.0, 10.0, 100.0]
    validation_rows = []
    for group_name, columns in groups.items():
        for alpha in alpha_values:
            estimator = make_model("ridge", alpha)
            estimator.fit(X_train[columns], y_train)
            validation_rows.append({
                "familia": "ridge",
                "grupo": group_name,
                "alpha": alpha,
                "n_variaveis": len(columns),
                **regression_metrics(y_valid, estimator.predict(X_valid[columns])),
            })

    validation = pd.DataFrame(validation_rows).sort_values("RMSE")
    validation.to_csv(RESULTS / "treinos_ampliados_validacao.csv", index=False, encoding="utf-8")

    group_test_rows = []
    X_train_valid = pd.concat([X_train, X_valid])
    y_train_valid = pd.concat([y_train, y_valid])
    for group_name, columns in groups.items():
        best_group_row = validation[validation["grupo"] == group_name].iloc[0]
        group_model = make_model("ridge", float(best_group_row["alpha"]))
        group_model.fit(X_train_valid[columns], y_train_valid)
        group_test_rows.append({
            "familia": "ridge",
            "grupo": group_name,
            "alpha": float(best_group_row["alpha"]),
            **regression_metrics(y_test, group_model.predict(X_test[columns])),
        })
    group_test = pd.DataFrame(group_test_rows).sort_values("RMSE")
    group_test.to_csv(RESULTS / "treinos_ampliados_teste_por_grupo.csv", index=False, encoding="utf-8")

    best_group = validation.iloc[0]["grupo"]
    best_alpha = float(validation.iloc[0]["alpha"])
    best_columns = groups[best_group]

    family_rows = []
    for family in ["dummy", "ridge", "random_forest", "hist_gradient_boosting"]:
        estimator = make_model(family, best_alpha) if family == "ridge" else make_model(family)
        estimator.fit(X_train[best_columns], y_train)
        family_rows.append({
            "familia": family,
            "grupo": best_group,
            "alpha": best_alpha if family == "ridge" else None,
            **regression_metrics(y_valid, estimator.predict(X_valid[best_columns])),
        })
    family_validation = pd.DataFrame(family_rows).sort_values("RMSE")
    family_validation.to_csv(RESULTS / "treinos_ampliados_familias_validacao.csv", index=False, encoding="utf-8")
    best_family = family_validation.iloc[0]["familia"]
    final_model = make_model(best_family, best_alpha) if best_family == "ridge" else make_model(best_family)
    final_model.fit(pd.concat([X_train[best_columns], X_valid[best_columns]]), pd.concat([y_train, y_valid]))
    predictions = final_model.predict(X_test[best_columns])
    final_metrics = regression_metrics(y_test, predictions)

    pd.DataFrame({
        "CO_MUNICIPIO": id_test,
        "y_real": y_test,
        "y_predito": predictions,
        "erro": y_test - predictions,
    }).to_csv(RESULTS / "predicoes_teste_treino_ampliado.csv", index=False, encoding="utf-8")

    report = {
        "n_municipios": int(len(expanded)),
        "n_escolas_usadas_para_extras": int(len(pd.read_csv(CENSO_PATH, sep=";", encoding="utf-8-sig"))),
        "variaveis_adicionais_censo": EXTRA_FEATURES,
        "grupos_avaliados": {name: columns for name, columns in groups.items()},
        "criterio_selecao": "menor RMSE na validação",
        "melhor_grupo_validacao": best_group,
        "melhor_alpha_ridge_validacao": best_alpha,
        "melhor_familia_validacao": best_family,
        "teste_modelo_ampliado": final_metrics,
        "observacao_metodologica": "O grupo e o alpha foram selecionados com a Ridge. A comparação entre famílias usa o mesmo grupo de variáveis.",
    }
    (RESULTS / "treino_ampliado_relatorio.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
