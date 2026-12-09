package main

import (
	"context"
	"fmt"
	"os"
	"strings"

	"dagger.io/dagger"
)

func main() {
	ctx := context.Background()

	// Run the pipeline and stop execution if an error occurs.
	if err := Pipeline(ctx); err != nil {
		fmt.Println("Error:", err)
		panic(err)
	}
}

// Pipeline defines and executes the complete ML pipeline using Dagger.
func Pipeline(ctx context.Context) error {
	// Connect to the Dagger engine and close the connection when the pipeline finishes.
	client, err := dagger.Connect(ctx)
	if err != nil {
		return err
	}
	defer client.Close()

	// Create the base container with the project files and Python dependencies.
	python := baseContainer(client)

	// Stage 1: Data
	// Run the data preparation step and export the generated data directory.
	data := dataStage(python)
	if _, err := data.Directory("data").Export(ctx, "data"); err != nil {
		return err
	}

	// Stage 2: Train
	// Train the model and export the generated artifacts.
	train := trainStage(data)
	if _, err := train.Directory("artifacts").Export(ctx, "artifacts"); err != nil {
		return err
	}

	// Stage 3: Model Selection
	// Select the best model and export the resulting model files.
	selection := selectionStage(train)
	if _, err := selection.Directory("models").Export(ctx, "models"); err != nil {
		return err
	}

	// Stage 4: Deploy
	// Prepare the deployment container using the selected model.
	deploy := deployStage(selection)

	// Only publish the Docker image when the workflow is triggered by a push to main.
	if shouldPublish(
		os.Getenv("GITHUB_EVENT_NAME"),
		os.Getenv("GITHUB_REF"), //should be main
	) {
		// Authenticate with GitHub Container Registry using the GitHub token.
		secret := client.SetSecret("ghcr-token", os.Getenv("GITHUB_TOKEN"))
		// Build the image reference using the repository owner and commit SHA.
		//owner := strings.ToLower(os.Getenv("GITHUB_REPOSITORY_OWNER"))
		//ref := fmt.Sprintf("ghcr.io/%s/model-serve:%s", owner, os.Getenv("GITHUB_SHA"))
		ref, err := imageReference(
			os.Getenv("GITHUB_REPOSITORY_OWNER"),
			os.Getenv("GITHUB_SHA"),
		)
		if err != nil {
			return err
		}

		// Publish the deployment container to GitHub Container Registry.
		addr, err := deploy.
			WithRegistryAuth("ghcr.io", os.Getenv("GITHUB_ACTOR"), secret). 	//use secret to authenticate
			Publish(ctx, ref)
		if err != nil {
			return err
		}
		fmt.Println("published", addr)
	} else {
		// For other events and branches, verify that the deployment container builds successfully.
		if _, err := deploy.Sync(ctx); err != nil {
			return err
		}
	}

	return nil
}

// baseContainer creates the initial Python container used by all pipeline stages.
func baseContainer(client *dagger.Client) *dagger.Container {
	// Data and model outputs are created during the pipeline execution.
	project := client.Host().Directory(".", dagger.HostDirectoryOpts{
		Include: []string{
			".git",
			"source_code",
			"pyproject.toml",
			"uv.lock",
			".dvc",
			".dvcignore",
			"data/images/metadata.csv.dvc",
			"data/test/metadata.csv.dvc",
		},
	})

	// The base container uses the uv Python image and installs the project dependencies specified in the lockfile.
	python := client.Container().
		From("ghcr.io/astral-sh/uv:python3.13-bookworm").
		WithDirectory("/app", project).
		WithWorkdir("/app").
		WithExec([]string{"uv", "sync"})

	return python					//python = our base container
}

// dataStage runs the dataset module to prepare the data for model training.
func dataStage(python *dagger.Container) *dagger.Container {
	return python.WithExec([]string{"uv", "run", "python", "-m", "source_code.dataset"})	//run dataset from source_code
}

// trainStage runs the model training module using the prepared dataset.
func trainStage(data *dagger.Container) *dagger.Container {
	return data.WithExec([]string{"uv", "run", "python", "-m", "source_code.modeling.train"})
}

// selectionStage runs the model selection module to identify the best model.
func selectionStage(train *dagger.Container) *dagger.Container {
	return train.WithExec([]string{"uv", "run", "python", "-m", "source_code.modeling.model_selection"})
}

// deployStage prepares the selected model for deployment by exposing the serving port and setting the application entrypoint.
func deployStage(selection *dagger.Container) *dagger.Container {
	return selection.
		WithExposedPort(5001).
		WithEntrypoint([]string{"uv", "run", "--no-sync", "python", "-m", "source_code.modeling.deploy"})		//define what the container should do when it's started later
}

// Helper functions used to make the pipeline conditions easier to test.

// imageReference builds the GitHub Container Registry image reference using the repository owner and commit SHA as the image tag.
func imageReference(owner, sha string) (string, error) {
	if owner == "" || sha == "" {
		return "", fmt.Errorf("Owner and sha must be set (owner=%q, sha=%q)", owner, sha)
	}

	return fmt.Sprintf(
		"ghcr.io/%s/model-serve:%s",
		strings.ToLower(owner),
		sha), nil
}

// shouldPublish checks whether the current GitHub Actions event is a push to main.
func shouldPublish(event, ref string) bool {
	return event == "push" && ref == "refs/heads/main"
}
