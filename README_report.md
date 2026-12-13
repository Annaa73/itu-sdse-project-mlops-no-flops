# ITU BDS MLOps 2026 Project

An end-to-end MLOps project for automated training, model selection, packaging, and deployment of a binary image classifier for glass vial inspection.


## Group members

- Vincenzo Emanuele Piras – vinp@itu.dk
- Jan Peter Cardell – japc@itu.dk
- Anna Weronika Lekston – awle@itu.dk
- Miroslava Gemelova – mirg@itu.dk


## 1. Introduction

This project was developed as part of the *"Data Science in Production: MLOps and Software Engineering"* course at IT University of Copenhagen. Its primary focus is on applying software engineering principles and Machine Learning Operations (MLOps) practices to transform an existing machine learning application into a structured, reproducible, and production-oriented system.

The project builds upon an initial notebook-based application for binary image classification of glass vials.Rather than focusing on model development and optimization, the main objective is to establish an automated workflow covering the key stages of the machine learning lifecycle, from data preparation and model training to model selection, packaging, testing, and deployment.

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

- **DVC:** Manages dataset references and enables the retrieval of training and test data from an external object store.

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
├── notebooks/              # Original Jupyter notebooks
├── source_code/            # Modular Python application code
│
├── .dvcignore              # Files and directories ignored by DVC
├── .python-version         # Python version specification
├── README.md               # Project documentation/report **TO DO: UPDATE IT/CHANGE**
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

### 3.1. Application code

The <tt>source_code/</tt> directory contains the modular Python implementation of the application. It separates different responsibilities of the machine learning workflow, including data handling, preprocessing, configuration, model training, model selection, and deployment.

The <tt>notebooks/</tt> directory contains the original Jupyter notebooks from which the application was refactored. These are retained as a reference to the initial implementation.

### 3.2. Pipeline and automation

The pipeline orchestration is implemented in pipeline.go, using Dagger to coordinate the different stages of the machine learning workflow in containerized environments.

The <tt>.github/workflows/</tt> directory contains the GitHub Actions workflows that automate testing, pipeline execution, model validation, and deployment. The associated Go test files, pipeline_test.go and deploy_test.go, contain tests for the pipeline and deployment functionality.

### 3.3. Data and infrastructure

The <tt>data/</tt> directory contains the dataset used by the application, while <tt>.dvc/</tt> contains configuration and metadata used by DVC to manage data versioning and retrieval.

The <tt>infra/azure/</tt> directory contains the configuration used for deploying the model-serving application to Azure Container Apps. 

### 3.4. Configuration and dependencies

The project uses <tt>pyproject.toml</tt> and <tt>uv.lock</tt> to define and manage the Python environment and its dependencies. The <tt>.python-version</tt> file specifies the Python version used by the project.

Similarly, <tt>go.mod</tt> and <tt>go.sum</tt> manage the dependencies required by the Go-based Dagger pipeline and its tests.


## 4. Workflows

The repository makes use of two GitHub Workflows, one automating the entire process from data loading to webapp deployment, and another stopping at model selection.

### 4.1 Full Workflow
Two main blocks build the full workflow, contained in <tt>deployment_workflow.yml</tt>: pipeline execution and webapp deployment, with more details in the coming sections. <br>
Pipeline unit checks, validation of the resulting model, and deployment checks are also performed. <br>
It culminates with the creation / update of the Azure app.

The workflow is exclusively triggered by push events on the main branch, automating the update of the Azure app every time the codebase is changed.

### 4.2 Test Workflow
The workflow carried out by <tt>pr_checks.yml</tt> is essentially only the pipeline block of the full workflow, together with unit tests and model validation. The resulting image is not stored, and the Azure webapp is not updated.

This workflow is used to ensure that potential code changes do not result in fatal issues before being integrated in the repository, and is therefore triggered by pull request events: alongside human verification, it contributes to assess the safety of the proposed updates.


## 5. MLOps Pipeline

The Go-based Dagger Pipeline is a fundamental block of the automation, using the dvc-tracked data and the python code to ultimately build the Docker image containing the working model, ready to be used for deployment.

### 5.1 Pipeline Stages
The pipeline automatically carries out the following steps, which progressively build the final image:
1. data loading via DVC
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


## 7. Deployment and Serving

Deployment is the second, and final, main block of the full automation workflow. It starts from the ghcr.io image produced by the pipeline and integrates it in a running Azure webapp. <br>
It requires an Azure account, with needed account and app details stored either as GitHub Secrets and Variables, or inside the <tt>infra/azure/app.yaml</tt> file.

The concrete deployment implementation relies on a CLI Azure prompt, completed by some environmental variables such as image ghcr.io link, app name, and Azure account details. The command first ensures that the webapp already exists and, if that is the case, provides it with the newly created image; otherwise, a new webapp is created, also using the new image.


## 8. Challenges and Design Decisions


## 9. How to Run the Code


## 10. Conclusion and Reflections