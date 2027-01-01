"""Enregistre chaque essai dans MLflow : ses réglages, ses notes et sa durée.

Pour voir les essais dans le navigateur : .venv\\Scripts\\mlflow ui --backend-store-uri sqlite:///mlflow.db
"""
import logging
import os
from pathlib import Path

os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")  # MLflow n'envoie rien à ses auteurs
EXPERIENCE = "bon-appel"


def noter_essais(base: Path, essais: list[dict]) -> None:
    """Chaque essai : {"nom", "etiquettes", "reglages", "notes", "par_passage" (facultatif)}.

    Un essai déjà enregistré avec le même nom est remplacé : relancer un programme ne crée pas de doublon.
    """
    logging.disable(logging.INFO)  # seuls les avertissements s'affichent
    import mlflow

    mlflow.set_tracking_uri(f"sqlite:///{base.as_posix()}")
    if mlflow.get_experiment_by_name(EXPERIENCE) is None:
        # Adresse neutre : la même base sert sur le PC et sur Colab, et aucun fichier n'y est attaché.
        mlflow.create_experiment(EXPERIENCE, artifact_location="mlflow-artifacts:/bon-appel")
    mlflow.set_experiment(EXPERIENCE)
    anciens = {r.info.run_name: r.info.run_id for r in mlflow.search_runs(output_format="list")}
    for essai in essais:
        if ancien := anciens.get(essai["nom"]):
            mlflow.delete_run(ancien)
        with mlflow.start_run(run_name=essai["nom"]):
            mlflow.set_tags(essai["etiquettes"])
            mlflow.log_params(essai["reglages"])
            mlflow.log_metrics(essai["notes"])
            for passage, f1 in enumerate(essai.get("par_passage", []), start=1):
                mlflow.log_metric("f1_moyen_par_passage", f1, step=passage)
