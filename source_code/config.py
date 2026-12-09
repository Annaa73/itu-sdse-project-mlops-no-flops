# ----------------------------- TRAINING:

# Training hyperparameters and settings.
NUM_EPOCHS = 5
BATCH_SIZE = 32
LEARNING_RATE = 0.0003
THRESHOLD = 0.5
EARLY_STOP_PATIENCE = 2
SCHEDULER_PATIENCE = 3
RANDOM_STATE = 42

# Image dimensions and normalization values.
IMAGE_SIZE = (64, 64)
NUM_CLASSES = 2
TRANSFORM_MEAN = [0.485, 0.456, 0.406]
TRANSFORM_STD = [0.229, 0.224, 0.225]


# ----------------------------- PATHS:

# Paths are relative to the project root.
ARTIFACT_DIR = "artifacts"
MLFLOW_STATE_DIR = "mlflow-state"
IMAGE_DATA_DIR = "./data/images/raw"
METADATA_PATH = "./data/images/metadata.csv"
PYTORCH_MODEL_PATH = ARTIFACT_DIR + "/vial_cnn_model.pth"
MODEL_RESULTS_PATH = ARTIFACT_DIR + "/model_results.json"
DRIFT_BASELINE_STATS_PATH = ARTIFACT_DIR + "/drift_baseline_stats.json"
CLASS_NAMES_PATH = ARTIFACT_DIR + "/class_names.json"
IMAGE_STATISTICS_PATH = ARTIFACT_DIR + "/image_statistics.json"
INFERENCE_LOG_PATH = ARTIFACT_DIR + "/inference_log.json"


# ----------------------------- MLFLOW:

# MLflow tracking uses a local SQLite database, so no separate tracking server is required.
EXPERIMENT_NAME = "vial_image_classification"
MODEL_NAME = "cnn_model"
MLFLOW_TRACKING_URI = f"sqlite:///{MLFLOW_STATE_DIR}/mlflow.db"
MLFLOW_ARTIFACT_LOCATION = "./mlflow-state/artifacts"


# ----------------------------- DATASET:

# Base URL and S3 configuration for the dataset stored in Hetzner Object Storage.

BASE_URL = "https://itudsip.hel1.your-objectstorage.com/data"
S3_ENDPOINT = "https://itudsip.hel1.your-objectstorage.com"
S3_BUCKET = "data"


# ----------------------------- DEPLOYMENT:

# Model registry and drift detection settings.
ARTIFACT_PATH = "model_pyfunc"
DRIFT_DEFAULT_DAYS = 7
DRIFT_KS_PVALUE_THRESHOLD = 0.05

# Directory containing the exported model used in the Docker image.
MODEL_PATH = "models/model"

# Ports and host address used by the serving setup.
PORT = 5001
UPSTREAM_PORT = 5002
UPSTREAM_HOST = "127.0.0.1"

# Where the endpoint lives in production.
PROD_ENDPOINT = "https://mlops-itu-jtk.ondigitalocean.app"


# ----------------------------- Unused Variables:

# MAX_DATE = "2024-01-31"
# MIN_DATE = "2024-01-01"
# ORIGINAL_IMAGE_SIZE = (1600, 768)
# TEST_DATA_DIR = "./data/test"
# MODEL_VERSION = 1   # Fallback model version.
