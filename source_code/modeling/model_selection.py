# Imports
# ----------------

import shutil
import tempfile
import mlflow
import json
import time
import cloudpickle
import source_code

from pprint import pprint
from pathlib import Path
from datetime import datetime, timezone
from mlflow.tracking import MlflowClient
from source_code.helper import setup_mlflow_tracking

from source_code.config import (
    EXPERIMENT_NAME,
    MODEL_NAME
)

from source_code.config import (
    MODEL_RESULTS_PATH,
    ARTIFACT_PATH,
    MODEL_PATH
)

# ----------------


# Function Definition
# ----------------

def get_production_model(client):
    """Fetch the current production model, by alias or by stage.

    Returns (model_uri, version, run_id) or (None, None, None) if there is
    no model in production yet.
    """
    # First, try to get the model with the alias "Production"
    try:
        model = client.get_model_version_by_alias(name=MODEL_NAME, alias="Production")
        if model:
            print('Production model name: ', MODEL_NAME)
            print('Production model version:', model.version)
            print('Production model run id:', model.run_id)
            return f"models:/{MODEL_NAME}@Production", model.version, model.run_id
    except Exception:
        pass

    # Fall back to checking stage="Production"
    for model in client.search_model_versions(f"name='{MODEL_NAME}'"):
        if dict(model).get('current_stage') == 'Production':
            print('Production model name: ', MODEL_NAME)
            print('Production model version:', model.version)
            print('Production model run id:', model.run_id)
            return f"models:/{MODEL_NAME}/{model.version}", model.version, model.run_id

    print('No model in production')
    return None, None, None


def wait_for_deployment(model_name, version, client, stage='Staging', max_attempts=20):
    
    """
    Continuously check model status until either it changes to the target stage or the max
    number of attempts is reached.

    Returns
    -------
    status : bool
        Variable encoding the success of the model stage transition.
        True if the model stage changes to the target stage, False otherwise.
    """

    status = False

    for attempt in range(max_attempts):
        
        model_version_details = dict(client.get_model_version(name=model_name, version=version))

        # break the loop on first successful check: transition completed
        if model_version_details['current_stage'] == stage:
            print(f'Transition completed to {stage}')
            status = True
            break
        
        else:
            print(f"Waiting for transition to {stage} (current: {model_version_details['current_stage']})")
            time.sleep(2)  # wait 2 sec before next attempt
    
    return status


def resolve_model_uri(client):
    """Resolve which model to serve: Production alias, else the newest
    registered version, else the latest run's artifact."""
    
    # 1. check for Production alias model
    try:
        mv = client.get_model_version_by_alias(name=MODEL_NAME, alias="Production")
        source = getattr(mv, "source", None) or mv.storage_location
        return source, f"{MODEL_NAME} version {mv.version} (Production alias)"
    except Exception:
        pass

    # 2. (no Production alias found) check for newest version
    try:
        versions = client.search_model_versions(f"name='{MODEL_NAME}'")
        if versions:
            mv = max(versions, key=lambda v: int(v.version))
            source = getattr(mv, "source", None) or mv.storage_location
            return source, f"{MODEL_NAME} version {mv.version} (newest registered; no Production alias)"
    except Exception:
        pass

    # 3. if neither 1. or 2. work, use the latest run's artifact
    runs = mlflow.search_runs(experiment_names=[EXPERIMENT_NAME], max_results=1, order_by=["start_time DESC"])
    if runs.empty:
        raise RuntimeError(f"No registered {MODEL_NAME} model and no runs in experiment {EXPERIMENT_NAME} - nothing to export")
    return f"runs:/{runs.iloc[0].run_id}/{ARTIFACT_PATH}", "latest run artifact (nothing registered)"

# ----------------


def main():

    setup_mlflow_tracking(EXPERIMENT_NAME)
    print("MLflow tracking URI:", mlflow.get_tracking_uri())


    # 1. model selection
    #    choose most suitable model from candidates,
    #    test F1 score is the discriminant

    experiment = mlflow.get_experiment_by_name(EXPERIMENT_NAME)
    experiment_ids = [experiment.experiment_id]
    experiment_ids

    # The best run of the experiment is the one with the highest test F1-score
    experiment_best = mlflow.search_runs(
        experiment_ids=experiment_ids,
        order_by=["metrics.test_f1_score DESC"],
        max_results=1,
    ).iloc[0]
    print("Best run:", experiment_best["run_id"])
    print("Test F1-score:", experiment_best.get("metrics.test_f1_score"))
    experiment_best

    with open(MODEL_RESULTS_PATH, "r") as f:
        model_results = json.load(f)
    pprint(model_results["classification_report"])

    client = MlflowClient()


    # 2. compare production model with best trained model
    #    promote best trained model if it shows better metrics than production model,
    #    otherwise keep current production model.
    #    if no production model is found, immediately promote best trained model

    production_model_uri, prod_model_version, prod_model_run_id = get_production_model(client= client)

    train_model_score = experiment_best.get("metrics.test_f1_score")
    if train_model_score is None:
        train_model_score = experiment_best.get("metrics.f1_score")

    model_status = {}
    run_id = None

    if production_model_uri is not None:
        prod_run = mlflow.get_run(prod_model_run_id)
        prod_model_score = prod_run.data.metrics.get("test_f1_score") or prod_run.data.metrics.get("f1_score")

        model_status["current"] = train_model_score
        model_status["prod"] = prod_model_score

        print("Comparing models:")
        print(f"  Current best (training): {train_model_score}")
        print(f"  Production: {prod_model_score}")

        if train_model_score > prod_model_score:
            print("New model is better. Promoting the new model.")
            run_id = experiment_best["run_id"]
        else:
            print("Current production model is better. Keeping it.")
            # !!! POTENTIAL ISSUE: original code does not store the current
            #     production model run_id, leaving the variable set to None.
            #     In step 3., we use run_id to retrieve the model, which does
            #     then not find the production model
    else:
        print("No model in production. The trained model will be promoted.")
        run_id = experiment_best["run_id"]

    print(f"Selected run: {run_id}")


    # 3. promote best model (selected in step 2.)

    # Find the registered version that belongs to the winning run
    versions = [mv for mv in client.search_model_versions(f"name='{MODEL_NAME}'") if mv.run_id == run_id]
    if not versions:
        print("Run was not registered yet, registering it now")

        # !!! POTENTIAL ISSUE: see comment in step 2. for why this code might crash due to the run_id value
        model_details = mlflow.register_model(f"runs:/{run_id}/{ARTIFACT_PATH}", name=MODEL_NAME)
        version = model_details.version
    else:
        version = versions[0].version

    print(f"Promoting {MODEL_NAME} version {version}")

    # Always via Staging
    model_version_details = dict(client.get_model_version(name=MODEL_NAME, version=version))
    if model_version_details['current_stage'] != 'Staging':
        client.transition_model_version_stage(
            name=MODEL_NAME,
            version=version,
            stage="Staging",
            archive_existing_versions=True,
        )
        wait_for_deployment(model_name= MODEL_NAME, version= version, client= client, stage= 'Staging')

    # And to Production (we only get here if the comparison above decided we should)
    if run_id is not None:
        client.transition_model_version_stage(
            name=MODEL_NAME,
            version=version,
            stage="Production",
            archive_existing_versions=True,
        )
        wait_for_deployment(model_name= MODEL_NAME, version= version, client= client, stage= 'Production')
        client.set_registered_model_alias(name=MODEL_NAME, alias="Production", version=str(version))
        client.set_model_version_tag(MODEL_NAME, version, "deployed_to", "production")
        print(f"{MODEL_NAME} version {version} is now in Production")


    # 4. save the serving model to the "models/model" directory
    #    model version and training timestamp are also stored

    model_uri, description = resolve_model_uri(client= client)
    print(f"Exporting: {description}")
    print(f"  Source: {model_uri}")

    Path(MODEL_PATH).parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=Path(MODEL_PATH).parent) as tmp:
        download_dir = mlflow.artifacts.download_artifacts(artifact_uri=model_uri, dst_path=tmp)
        if Path(MODEL_PATH).exists():
            shutil.rmtree(MODEL_PATH)
        shutil.move(str(download_dir), MODEL_PATH)
    print(f"  Exported to: {Path(MODEL_PATH).resolve()}")


    # 5. save the serving model also via cloudpickle
    #    done to compy with requirements of the model validator action,
    #    it is stored in the "models/pickle_model" directory

    # load model
    pyfunc_model = mlflow.pyfunc.load_model(MODEL_PATH)
    model = pyfunc_model.unwrap_python_model()

    # save model with cloudpickle
    cloudpickle.register_pickle_by_value(source_code)
    pkl_path = Path("models/pickle_model/model.pkl")
    pkl_path.parent.mkdir(parents=True, exist_ok=True)
    with open(pkl_path, "wb") as f:
        cloudpickle.dump(model, f)


    # 6. Bake the version info into the export for the /version endpoint
    try:
        prod_mv = client.get_model_version_by_alias(name=MODEL_NAME, alias="Production")
        trained_at = datetime.fromtimestamp(client.get_run(prod_mv.run_id).info.start_time / 1000, tz=timezone.utc).isoformat()
        version_info = {"model_version": str(prod_mv.version), "trained_at": trained_at}
    except Exception:
        version_info = {"model_version": str(version), "trained_at": None}

    with open(Path(MODEL_PATH) / "version.json", "w") as f:
        json.dump(version_info, f, indent=2)
    print("Version info:", version_info)

if __name__ == "__main__":
    main()