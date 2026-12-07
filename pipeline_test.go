//go:build unit

//the first line of this file is a build tag
// it basically means this file is only compiled when the "unit" tag is set
// so running `go test` will skip tests in this file

package main

import "testing"

//test image refference (owner and sha), should crash if either is empty and return an error message
func TestImageReference(t *testing.T) {
	testCases := []struct {
		name        string 	//label (shown in test output)
		owner       string 	//input: image owner
		sha         string 	//input
		expectValue string	//expected image ref (empty if owner or sha were missing)
		expectError bool	//whether we expect imageReference to raise an error
	}{
		{"lowercases owner", "Mirka99", "mirka123", "ghcr.io/mirka99/model-serve:mirka123", false},
		{"already lowercase", "vince2", "password3", "ghcr.io/vince2/model-serve:password3", false},
		{"all uppercase", "JAN21", "sha4", "ghcr.io/jan21/model-serve:sha4", false},
		{"empty sha", "annaa77", "", "", true},
		{"empty owner", "", "abc123", "", true},
	}
	
	for _, tt := range testCases {
		t.Run(tt.name, func(t *testing.T) {
			// got = value we get from running the function
			got, err := imageReference(tt.owner, tt.sha)

			// (err != nil) is true when an error came back; it must match what we expected
			if (err != nil) != tt.expectError {
				t.Fatalf("err = %v, expectError %v", err, tt.expectError)	// Fatalf stops this subtest right away
			}
			// Compare the returned image reference with the expected one
			if got != tt.expectValue {										// (Errorf marks the test as failed but lets it continue)
				t.Errorf("got %q, expectValue %q", got, tt.expectValue)
			}
		})
	}
}

// Tests that the pipeline only publishes the image for a push to main
func TestShouldPublish(t *testing.T) {
	testCases := []struct {
		name        string
		event       string		// input: GitHub event type (e.g. "push", "pull_request")
		ref         string		// input: git ref that triggered the run
		expectValue bool		// expected result of shouldPublish
	}{
		{"Push to main", "push", "refs/heads/main", true},
		{"Push to other branch than main", "push", "refs/heads/randombranch", false},
		// For pull requests the ref looks like refs/pull/<number>/merge (<n> is a placeholder here)
		{"Pull request on main", "pull_request", "refs/pull/<n>/merge", false},
		{"Local execution", "", "", false}, //go run pipeline.go locally should not publish
	}

	for _, tt := range testCases {
		t.Run(tt.name, func(t *testing.T) {
			// out = value returned by the function under test
			out := shouldPublish(tt.event, tt.ref)

			if out != tt.expectValue {
				t.Errorf("expected %t, got %t", tt.expectValue, out)
			}
		})
	}
}
