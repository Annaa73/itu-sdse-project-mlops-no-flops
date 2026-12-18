# ITU BDS MLOps 2026 Project

An end-to-end MLOps project for automated training, model selection, packaging, and deployment of a binary image classifier for glass vial inspection.


## Group members

- Vincenzo Emanuele Piras – vinp@itu.dk
- Jan Peter Cardell – japc@itu.dk
- Anna Weronika Lekston – awle@itu.dk
- Miroslava Gemelova – mirg@itu.dk


## 1. Introduction

This project was developed as part of the *"Data Science in Production: MLOps and Software Engineering"* course at IT University of Copenhagen. Its primary focus is on applying software engineering principles and Machine Learning Operations (MLOps) practices to transform an existing machine learning application into a structured, reproducible, and production-oriented system.

The project builds upon an initial notebook-based application for binary image classification of glass vials. Rather than focusing on model development and optimization, the main objective is to establish an automated workflow covering the key stages of the machine learning lifecycle, from data preparation and model training to model selection, packaging, testing, and deployment.

To achieve this, the solution incorporates sectional code organization, pipeline orchestration, automated testing, and continuous integration and continuous deployment (CI/CD). Technologies such as DVC, MLflow, Dagger, GitHub Actions, Docker, and Azure are used to support data management, experiment tracking, workflow automation, model serving, and deployment.

Through these elements, the project demonstrates how software engineering and MLOps practices can be combined to reduce manual intervention, improve reproducibility, and facilitate the transition from experimentation to production.


## 2. Project Overview and Architecture

The project transforms the original notebook-based application into a modular Python codebase supported by an automated MLOps pipeline. The resulting solution combines several tools to manage data, execute the machine learning workflow, validate the resulting artifacts, and deploy the model as a service.

### 2.1. Refactoring and modularization

An important part of the project was restructuring the original monolithic Jupyter notebooks into a modular Python codebase. The original implementation combined several stages of the machine learning workflow within individual notebooks. These responsibilities were separated into dedicated Python modules, each handling a specific part of the application.

The resulting structure separates data handling, preprocessing, configuration, model training, model selection, and deployment into individual modules. This improves code organization, maintainability, and reusability, while making the different stages easier to test and integrate into an automated pipeline.

### 2.2. System architecture

The overall system consists of several interconnected components that together support the machine learning lifecycle:

- **Python application:** Contains the modular implementation of the different stages, including data preparation, model training, model selection, and model serving.

- **DVC:** Manages dataset references and enables the retrieval of training and test data from an external object store (using boto3).

- **MLflow:** Tracks training experiments and metrics, and supports model selection and model serving.

- **Dagger:** Orchestrates the pipeline stages through a Go-based pipeline, executing each stage in an isolated containerized environment.

- **GitHub Actions:** Automates the development and deployment workflows through CI/CD pipelines, triggering automated tests, pipeline execution, model validation, and deployment.

- **Docker and Azure Container Apps:** Docker is used to package the model-serving application and its dependencies into a container image, which is later deployed to Azure Container Apps.

The components are integrated into a workflow in which the data and model artifacts are passed between the different pipeline stages, ultimately producing a deployable model-serving application.


## 3. Repository Structure

The main directories and files are organized as follows:

```
itu-sdse-project-mlops-no-flops/
│
├── .dvc/                   # DVC configuration and metadata
├── .github/
│   └── workflows/          # GitHub Actions CI/CD workflows
│
├── data/                   # Dataset files and DVC-tracked data
├── docs/                   # Project documentation and diagrams
├── infra/
│   └── azure/              # Azure deployment configuration
│
├── artifacts/              # Image statistics, model statistics, class names (generated)
├── models/                 # Model artifact (generated)
├── notebooks/              # Original Jupyter notebooks
├── source_code/            # Modular Python application code
│
├── .dvcignore              # Files and directories ignored by DVC
├── .python-version         # Python version specification
├── README.md               # Project documentation/report
│
├── deploy_test.go          # Deployment-related tests
├── pipeline.go             # Dagger pipeline implementation
├── pipeline_test.go        # Pipeline unit tests
│
├── go.mod                  # Go module definition and dependencies
├── go.sum                  # Checksums for verifying Go dependencies
├── pyproject.toml          # Python project configuration and dependencies
├── requirements.txt        # Python dependencies
└── uv.lock                 # Locked Python dependency versions for reproducible environments
```
The artifacts/ and models/ directories are not visible in the fresh clone as those are only generated after the pipeline runs.

### 3.1. Application code

The <tt>source_code/</tt> directory contains the modular Python implementation of the application. It separates different responsibilities of the machine learning workflow, including data handling, preprocessing, configuration, model training, model selection, and deployment.

The <tt>notebooks/</tt> directory contains the original Jupyter notebooks from which the application was refactored. These are retained as a reference to the initial implementation.

### 3.2. Pipeline and automation

The pipeline orchestration is implemented in pipeline.go, using Dagger to coordinate the different stages of the machine learning workflow in containerized environments.

The <tt>.github/workflows/</tt> directory contains the GitHub Actions workflows that automate testing, pipeline execution, model validation, and deployment. The associated Go test files, pipeline_test.go and deploy_test.go, contain tests for the pipeline and deployment functionality.

### 3.3. Data and infrastructure

The <tt>data/</tt> directory contains the DVC files referencing the dataset metadata. The images are downloaded into this directory when the dataset stage runs, while <tt>.dvc/</tt> contains configuration and metadata used by DVC to manage data versioning and retrieval.

The <tt>infra/azure/</tt> directory contains the configuration used for deploying the model-serving application to Azure Container Apps. 

### 3.4. Configuration and dependencies

The project uses <tt>pyproject.toml</tt> and <tt>uv.lock</tt> to define and manage the Python environment and its dependencies. The <tt>.python-version</tt> file specifies the Python version used by the project.

Similarly, <tt>go.mod</tt> and <tt>go.sum</tt> manage the dependencies required by the Go-based Dagger pipeline and its tests.


## 4. Workflows

The repository makes use of two GitHub Action Workflows, one automating the entire process from data loading to webapp deployment, and another stopping at model selection. Both ensure that the pipeline generating the final model works, and both produce a model artifact object.

### 4.1 Full Workflow

Two main blocks build the full workflow, contained in <tt>deployment_workflow.yml</tt>: pipeline execution and webapp deployment, with more details in the coming sections. <br>
Pipeline unit checks, model artifact upload, validation of the resulting model, and deployment checks are also performed. <br>
It culminates with the creation / update of the Azure app.

The workflow is exclusively triggered by push events on the main branch, automating the update of the Azure app every time the codebase is changed and checks passed.

### 4.2 Test Workflow

The workflow carried out by <tt>pr_checks.yml</tt> is essentially only the pipeline block of the full workflow, together with unit tests, model artifact upload, and model validation. The resulting image is not stored, and the Azure webapp is not updated.

This workflow is used to ensure that potential code changes do not result in fatal issues before being integrated in the repository, and is therefore triggered by pull request events: alongside human verification, it contributes to assessment of the safety of the proposed updates.


## 5. MLOps Pipeline

The Go-based Dagger Pipeline is a fundamental block of the automation, using the dvc-tracked data and the python code to ultimately build the Docker image containing the working model, ready to be used for deployment.

### 5.1 Pipeline Stages

The pipeline automatically carries out the following steps, which progressively build the final image:
1. data loading via DVC and boto3
2. data preprocessing and model training
3. model selection
4. ghcr.io image uploading (if required)

We distinguish between two types of pipeline executions:

- **Deployment** is carried out every time new code is pushed on the main branch, triggering the full pipeline including step 4. inside the full workflow.

- **Testing** occurs when a pull request towards the main branch is opened, as an additional check ensuring that the pipeline code works without issues. In such runs, step 4. is not carried out and the final image is not stored after the code stops running.

A check for the execution type is embedded in the implementation, allowing for one unified versatile <tt>pipeline.go</tt> file.

### 5.2 Technical Details

The pipeline is built via modular Go functions, each tackling one of the stages presented above. A unified <tt>Pipeline()</tt> function assembles the final image through the use of these modular functions.

A few helper functions are also present. Their role is to carry out simple steps, such as building the reference link to which the final image will be uploaded, or verifying the type of execution.


## 6. Testing and Quality Assurance

Testing is automated in the GitHub Actions workflows at three levels:

- **Pipeline unit tests** (<tt>pipeline_test.go</tt>): check that the image reference is built correctly and that the image is only published on pushes to main. Run first in both workflows.
- **Model validation**: the trained model is checked by the provided validator (https://github.com/lasselundstenjensen/itu-sdse-project-model-validator). Runs in both workflows, and a failing model is not deployed.
- **Deployment tests** (<tt>deploy_test.go</tt>): check that the deployed app's endpoints respond correctly. Run only after deployment.


## 7. Deployment and Serving

Deployment is the second, and final, main block of the full automation workflow. It starts from the ghcr.io image produced by the pipeline and integrates it in a running Azure webapp. <br>
It requires an Azure account, with needed account and app details stored either as GitHub Secrets and Variables, or inside the <tt>infra/azure/app.yaml</tt> file.

The concrete deployment implementation relies on a CLI Azure prompt, completed by some environmental variables such as image ghcr.io link, app name, and Azure account details. The command first ensures that the webapp already exists and, if that is the case, provides it with the newly created image; otherwise, a new webapp is created, also using the new image.


## 8. How to Run the Code

### 8.1. Prerequisites

Before running the project, the following tools must be installed:

- Python 3.13 – for the machine learning application.
- uv – for Python dependency and environment management.
- Go 1.26.1 or newer – for the Dagger pipeline implementation.
- Docker – required by Dagger to execute containerized pipeline operations
- Git - for cloning the repository

### 8.2. Environment setup

First, clone the repository and navigate to its root directory:
```bash
git clone https://github.com/Annaa73/itu-sdse-project-mlops-no-flops.git
cd itu-sdse-project-mlops-no-flops
```
Install the Python dependencies using uv:
```bash
uv sync
```
This creates or updates the local Python environment based on the dependencies specified in pyproject.toml and uv.lock.

### 8.3. Running the MLOps pipeline

Make sure Docker Desktop is running on your machine.

The complete MLOps pipeline can be executed from the repository root using:
```bash
go run pipeline.go
```
This starts the Go-based Dagger pipeline, which coordinates the different stages of the workflow:
1. Data retrieval through DVC.
2. Data preprocessing and model training.
3. Model selection.
4. Container image creation and publishing (publishing only on pushes to main).

The pipeline saves the resulting model artifact to <tt>models/pickle_model/model.pkl</tt>.

The first execution takes several minutes and finishes without printing any message.

### 8.4. Running individual stages

The Python stages can also be executed individually when developing or debugging the application:
```bash
uv run python -m source_code.dataset
```
This executes the dataset preparation stage. The other Python modules can similarly be run independently, for example:
```bash
uv run python -m source_code.modeling.train
uv run python -m source_code.modeling.model_selection
```

### 8.5. Running tests
The tests can also be run individually from the repository root:
```bash
go test -tags unit .                              # pipeline unit tests
MODEL_URL=<app-url> go test -tags deployment .    # deployment tests
```
Tests are restricted by build tags, so <tt>go test .</tt> without a tag runs nothing.


## 9. Conclusion and Reflections

The main objective of this project was to transform an existing notebook-based image classification application into a more structured and automated MLOps system. Rather than focusing on improving the classification model itself, the project concentrated on applying software engineering principles to the machine learning lifecycle.

The resulting solution brings together several tools to support different stages of the workflow. The original notebooks were refactored into modular Python components, while DVC and MLflow support data management, experiment tracking, and model selection. A Go-based Dagger pipeline orchestrates main stages, and GitHub Actions automates testing and deployment workflows. Finally, Docker, GHCR, and Azure Container Apps provide the infrastructure for packaging and deploying the model-serving application.

One of the main takeaways from the project was the importance of treating a machine learning application as a software system rather than just a model. A working model is only one part of the solution: its surrounding infrastructure must also support reproducibility, maintainability, testing, and deployment. Separating the application into smaller modules and automating the workflow helped establish a clearer structure and reduced the need for manual execution of individual steps.

The project also demonstrated the complexity of integrating different tools into one workflow. Each component has its own configuration and responsibilities, and ensuring that data, model artifacts, dependencies, and execution environments work together requires careful coordination. In particular, implementing the pipeline and connecting it to the CI/CD workflows highlighted the importance of making the process consistent across local development, testing, and deployment.

Although the project establishes an end-to-end workflow, there are still opportunities for further improvement. Future work could include expanding the automated test coverage or improving monitoring and logging of the deployed application. 

Overall, the project provided practical experience in applying MLOps and software engineering concepts to an existing machine learning application. It demonstrated how modularization, pipeline orchestration, automated testing, and CI/CD can help move a machine learning solution from an experimental notebook environment towards a reproducible and deployable system.