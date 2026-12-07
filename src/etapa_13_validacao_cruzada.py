"""Compara modelos por validacao cruzada sem consultar o conjunto de teste."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import KFold, train_test_split

from etapa_12_treinos_ampliados import (
    BASE_PATH,
    CENSO_PATH,
    EXTRA_FEATURES,
    aggregate_extra_censo,
    make_model,
    regression_metrics,
)


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"


def preparar_dados() -> tuple[
    pd.DataFrame,
    dict[str, list[str]],
    pd.DataFrame,
    pd.Series,
    pd.Series,
    pd.DataFrame,
]:
    """Monta os mesmos grupos do experimento ampliado e separa o teste."""
    base = pd.read_csv(BASE_PATH)
    extra = aggregate_extra_censo()
    base["CO_MUNICIPIO"] = pd.to_numeric(base["CO_MUNICIPIO"], errors="raise").astype("int64")
    expanded = base.merge(extra, on="CO_MUNICIPIO", how="left", validate="one_to_one")

    target = "VL_OBSERVADO_2025"
    id_col = "CO_MUNICIPIO"
    numeric = expanded.select_dtypes(include="number").columns.tolist()
    all_features = [col for col in numeric if col not in {id_col, target}]
    ideb = ["VL_OBSERVADO_2023"]
    ibge = [col for col in all_features if col.startswith(("PIB_", "POPULACAO_"))]
    censo = [col for col in all_features if col not in ideb + ibge + EXTRA_FEATURES]
    groups = {
        "ideb_censo_baseline": ideb + censo,
        "ideb_censo_extra": ideb + censo + EXTRA_FEATURES,
        "ideb_censo_ibge": ideb + censo + ibge,
        "ideb_censo_extra_ibge": ideb + censo + EXTRA_FEATURES + ibge,
    }

    features = expanded[all_features]
    target_values = expanded[target]
    ids = expanded[id_col]
    X_train, X_temp, y_train, y_temp, id_train, id_temp = train_test_split(
        features,
        target_values,
        ids,
        test_size=0.30,
        random_state=42,
    )
    X_valid, X_test, y_valid, y_test, id_valid, id_test = train_test_split(
        X_temp,
        y_temp,
        id_temp,
        test_size=0.50,
        random_state=42,
    )
    X_dev = pd.concat([X_train, X_valid])
    y_dev = pd.concat([y_train, y_valid])
    # O mesmo conjunto de teste usado nas etapas anteriores e os metadados dele.
    test_info = expanded.loc[id_test.index, [id_col, "SG_UF"]].copy()
    test_info["y_real"] = y_test
    test_info = test_info.reset_index(drop=True)
    y_test = y_test.reset_index(drop=True)
    X_test = X_test.reset_index(drop=True)
    return X_dev, groups, X_test, y_dev, y_test, test_info


def avaliar_cv(
    X_dev: pd.DataFrame,
    y_dev: pd.Series,
    groups: dict[str, list[str]],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Executa cinco partes sobre o desenvolvimento e retorna detalhe e resumo."""
    kfold = KFold(n_splits=5, shuffle=True, random_state=42)
    configs: list[tuple[str, str, float | None]] = []
    for group_name in groups:
        for alpha in [0.01, 0.1, 1.0, 10.0, 100.0]:
            configs.append((group_name, "ridge", alpha))
        configs.append((group_name, "hist_gradient_boosting", None))

    detail_rows: list[dict[str, float | int | str | None]] = []
    for group_name, family, alpha in configs:
        columns = groups[group_name]
        for fold, (train_idx, valid_idx) in enumerate(kfold.split(X_dev), start=1):
            model = make_model(family, alpha or 1.0)
            model.fit(X_dev.iloc[train_idx][columns], y_dev.iloc[train_idx])
            metrics = regression_metrics(
                y_dev.iloc[valid_idx], model.predict(X_dev.iloc[valid_idx][columns])
            )
            detail_rows.append({
                "grupo": group_name,
                "familia": family,
                "alpha": alpha,
                "fold": fold,
                "n_variaveis": len(columns),
                **metrics,
            })

    detail = pd.DataFrame(detail_rows)
    summary = (
        detail.groupby(["grupo", "familia", "alpha", "n_variaveis"], dropna=False)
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


def analisar_erros(predictions: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Resume erros no teste por faixa do alvo e por unidade federativa."""
    errors = predictions.copy()
    errors["erro"] = errors["y_real"] - errors["y_predito"]
    errors["erro_absoluto"] = errors["erro"].abs()
    quantiles = errors["y_real"].quantile([0, 0.25, 0.5, 0.75, 1]).drop_duplicates().tolist()
    if len(quantiles) > 2:
        labels = [f"Q{i}" for i in range(1, len(quantiles))]
        errors["faixa_ideb_real"] = pd.cut(
            errors["y_real"], bins=quantiles, labels=labels, include_lowest=True, duplicates="drop"
        )
    else:
        errors["faixa_ideb_real"] = "amostra_unica"

    by_range = errors.groupby("faixa_ideb_real", observed=False).agg(
        n_municipios=("y_real", "size"),
        IDEB_medio_real=("y_real", "mean"),
        IDEB_medio_predito=("y_predito", "mean"),
        erro_medio=("erro", "mean"),
        MAE=("erro_absoluto", "mean"),
    ).reset_index()
    by_uf = errors.groupby("SG_UF", observed=False).agg(
        n_municipios=("y_real", "size"),
        erro_medio=("erro", "mean"),
        MAE=("erro_absoluto", "mean"),
    ).reset_index().sort_values("MAE", ascending=False)
    return by_range, by_uf


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    X_dev, groups, test_frame, y_dev, y_test, test_info = preparar_dados()
    detail, summary = avaliar_cv(X_dev, y_dev, groups)
    detail.to_csv(RESULTS / "validacao_cruzada_detalhada.csv", index=False, encoding="utf-8")
    summary.to_csv(RESULTS / "validacao_cruzada_resumo.csv", index=False, encoding="utf-8")

    selected = summary.iloc[0]
    selected_group = str(selected["grupo"])
    selected_family = str(selected["familia"])
    selected_alpha = None if pd.isna(selected["alpha"]) else float(selected["alpha"])
    selected_columns = groups[selected_group]

    final_model = make_model(selected_family, selected_alpha or 1.0)
    final_model.fit(X_dev[selected_columns], y_dev)
    predictions = final_model.predict(test_frame[selected_columns])
    test_predictions = pd.DataFrame({
        "CO_MUNICIPIO": test_info["CO_MUNICIPIO"],
        "SG_UF": test_info["SG_UF"],
        "y_real": y_test,
        "y_predito": predictions,
    })
    by_range, by_uf = analisar_erros(test_predictions)
    test_predictions.to_csv(RESULTS / "predicoes_teste_validacao_cruzada.csv", index=False, encoding="utf-8")
    by_range.to_csv(RESULTS / "validacao_cruzada_erros_por_faixa.csv", index=False, encoding="utf-8")
    by_uf.to_csv(RESULTS / "validacao_cruzada_erros_por_uf.csv", index=False, encoding="utf-8")

    report = {
        "protocolo": "5-fold CV com embaralhamento no desenvolvimento; teste separado",
        "n_total_municipios": int(len(X_dev) + len(y_test)),
        "n_desenvolvimento": int(len(X_dev)),
        "n_teste": int(len(y_test)),
        "test_used_for_selection": False,
        "grupos_avaliados": {name: columns for name, columns in groups.items()},
        "criterio_selecao": "menor media_RMSE; desempate por desvio_RMSE e media_MAE",
        "configuracao_selecionada": {
            "grupo": selected_group,
            "familia": selected_family,
            "alpha": selected_alpha,
            "n_variaveis": len(selected_columns),
            "cv": {
                "MAE_medio": float(selected["media_MAE"]),
                "MAE_desvio": float(selected["desvio_MAE"]),
                "RMSE_medio": float(selected["media_RMSE"]),
                "RMSE_desvio": float(selected["desvio_RMSE"]),
                "R2_medio": float(selected["media_R2"]),
                "R2_desvio": float(selected["desvio_R2"]),
            },
        },
        "teste_avaliado_uma_vez": regression_metrics(y_test, predictions),
    }
    (RESULTS / "validacao_cruzada_modelo_final.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("\nTop 10 configurações por RMSE médio:")
    print(summary.head(10).to_string(index=False))
    print("\nErros por faixa:")
    print(by_range.to_string(index=False))


if __name__ == "__main__":
    main()
