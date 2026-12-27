package lauren

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net/http"
	"slices"
	"strings"
	"testing"
)

type fakeHTTP func(*http.Request) (*http.Response, error)

func (f fakeHTTP) RoundTrip(req *http.Request) (*http.Response, error) { return f(req) }
func providerResponse(status int, body string) *http.Response {
	return &http.Response{StatusCode: status, Header: http.Header{"Location": {"https://redirect.invalid"}}, Body: io.NopCloser(strings.NewReader(body))}
}

func TestProviderBoundaries(t *testing.T) {
	t.Setenv("OPENAI_API_KEY", "fixture-only")
	for _, provider := range []string{"openai", "ollama"} {
		t.Run(provider, func(t *testing.T) {
			l := fresh(t)
			fixtureFiles(t, l.project, map[string]string{"agent/private-file.go": "package sample\n// private-content"})
			params := []string{l.project, "--audit", "demo", "--state", l.state, "--model", "test:latest", "--provider", provider, "--allow-ai", "--format", "json"}
			var out, live bytes.Buffer
			calls := 0
			transport := fakeHTTP(func(req *http.Request) (*http.Response, error) {
				calls++
				defer req.Body.Close()
				body, err := io.ReadAll(req.Body)
				if err != nil {
					t.Fatal(err)
				}
				var request object
				if json.Unmarshal(body, &request) != nil || request["model"] != "test:latest" || req.Method != "POST" || strings.Contains(string(body), "private-") || strings.Contains(string(body), "fixture-only") || strings.Contains(string(body), l.project) || !strings.Contains(string(body), "ai.agency") {
					t.Fatal("unexpected payload")
				}
				answer := `{"priority":["ai.agency"]}`
				if provider == "openai" {
					if req.URL.String() != "https://api.openai.com/v1/responses" || req.Header.Get("Authorization") != "Bearer fixture-only" || request["store"] != false || request["input"] == nil {
						t.Fatal("openai contract")
					}
					part := object{"type": "output_text", "text": answer}
					message := object{"type": "message", "content": []object{part}}
					return providerResponse(200, string(encode(object{"status": "completed", "output": []object{message}}))), nil
				}
				if req.URL.String() != "http://127.0.0.1:11434/api/generate" || req.Header.Get("Authorization") != "" || request["stream"] != false || request["prompt"] == nil {
					t.Fatal("ollama contract")
				}
				return providerResponse(200, string(encode(object{"done": true, "response": answer}))), nil
			})
			_, err := automatic(params, &out, &live, transport)
			if err != nil || calls != 1 || strings.Contains(out.String(), "fixture-only") {
				t.Fatal(err, calls)
			}
			var report struct {
				Advice advice
				Tests  []*test
			}
			if json.Unmarshal(out.Bytes(), &report) != nil || report.Advice.Status != "applied" || report.Tests[0].Check != "ai.agency" || report.Tests[0].Status != "NEEDS_REVIEW" {
				t.Fatal("provider cannot approve")
			}
			if _, err = automatic([]string{l.project, "--audit", "demo", "--state", l.state, "--resume"}, io.Discard, io.Discard, transport); err != nil || calls != 1 {
				t.Fatal("provider called on resume", err)
			}
		})
	}
}

func TestInvalidAdviceKeepsPlan(t *testing.T) {
	t.Setenv("OPENAI_API_KEY", "")
	plan := selection{Checks: []string{"code.snapshot", "code.tests"}}
	saved := slices.Clone(plan.Checks)
	if a := prioritize(t.Context(), "openai", "mock", &plan, nil); a.Status != "missing-key" {
		t.Fatal(a)
	}
	for _, tc := range []struct {
		code         int
		body, status string
	}{
		{0, "", "unavailable"}, {302, "", "unavailable"}, {503, "", "unavailable"},
		{200, strings.Repeat("x", 65537), "unavailable"}, {200, "not json", "invalid-response"},
		{200, `{"done":false,"response":"{}"}`, "invalid-response"},
		{200, `{"done":true,"response":"{\"priority\":[\"unknown\"]}"}`, "invalid-response"},
		{200, `{"done":true,"response":"{\"priority\":[\"code.tests\",\"code.tests\"]}"}`, "invalid-response"},
		{200, `{"done":true,"response":"{\"priority\":[\"code.tests\"],\"skip\":true}"}`, "invalid-response"},
	} {
		calls := 0
		a := prioritize(t.Context(), "ollama", "test", &plan, fakeHTTP(func(*http.Request) (*http.Response, error) {
			calls++
			if tc.code == 0 {
				return nil, context.DeadlineExceeded
			}
			return providerResponse(tc.code, tc.body), nil
		}))
		if calls != 1 || a.Status != tc.status || !slices.Equal(plan.Checks, saved) {
			t.Fatal(a, calls)
		}
	}
}

func TestIndependentProgress(t *testing.T) {
	a := audit{Findings: []*finding{{Treatment: "OPEN"}, {Treatment: "VERIFIED"}}}
	if p := a.progress(nil); p.Findings != 2 || p.Remediated != 1 || p.Done != 0 {
		t.Fatal(p)
	}
}
