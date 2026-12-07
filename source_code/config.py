# ----------------------------- TRAINING:

# Date range used for the training dataset.
max_date = "2024-01-31"
min_date = "2024-01-01"

# Training hyperparameters and settings.num_epochs = 5
batch_size = 32
learning_rate = 0.0003
threshold = 0.5
early_stop_patience = 2
scheduler_patience = 3
random_state = 42

# Image dimensions and normalization values.
image_size = (64, 64)
original_image_size = (1600, 768)
num_classes = 2
transform_mean = [0.485, 0.456, 0.406]
transform_std = [0.229, 0.224, 0.225]


# ----------------------------- PATHS:

# Paths are relative to the project root.
artifact_dir = "artifacts"
mlflow_state_dir = "mlflow-state"
image_data_dir = "./data/images/raw"
metadata_path = "./data/images/metadata.csv"
test_data_dir = "./data/test"
pytorch_model_path = artifact_dir + "/vial_cnn_model.pth"
model_results_path = artifact_dir + "/model_results.json"
drift_baseline_stats_path = artifact_dir + "/drift_baseline_stats.json"
class_names_path = artifact_dir + "/class_names.json"
image_statistics_path = artifact_dir + "/image_statistics.json"
inference_log_path = artifact_dir + "/inference_log.json"


# ----------------------------- MLFLOW:

# MLflow tracking uses a local SQLite database, so no separate tracking server is required.
experiment_name = "vial_image_classification"
model_name = "cnn_model"
mlflow_tracking_uri = f"sqlite:///{mlflow_state_dir}/mlflow.db"
mlflow_artifact_location = "./mlflow-state/artifacts"


# ----------------------------- DATASET:

# Base URL and S3 configuration for the dataset stored in Hetzner Object Storage.

BASE_URL = "https://itudsip.hel1.your-objectstorage.com/data"
S3_ENDPOINT = "https://itudsip.hel1.your-objectstorage.com"
S3_BUCKET = "data"


# ----------------------------- DEPLOYMENT:

# Model registry and drift detection settings.
artifact_path = "model_pyfunc"
model_version = 1   # Fallback model version.
drift_default_days = 7
drift_ks_pvalue_threshold = 0.05

# Directory containing the exported model used in the Docker image.
export_dir = "models/model"
model_path = export_dir

# Ports and host address used by the serving setup.
port = 5001
upstream_port = 5002
upstream_host = "127.0.0.1"

# Where the endpoint lives in production.
PROD_ENDPOINT = "https://mlops-itu-jtk.ondigitalocean.app"