package lauren

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net/http"
	"os"
	"regexp"
	"slices"
	"time"
)

type advice struct {
	Provider string   `json:"provider"`
	Status   string   `json:"status"`
	Priority []string `json:"priority,omitempty"`
}

var modelName = regexp.MustCompile(`^[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,119}$`)

func noRedirect(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }

// One bounded request per fresh run. No repository text, filenames, findings,
// user prompts, tokens from the target, or tool permissions are sent to a model.
func prioritize(ctx context.Context, provider, model string, plan *selection, transport http.RoundTripper) advice {
	a := advice{Provider: provider, Status: "offline"}
	if provider == "off" {
		return a
	}
	prompt := "Prioritize up to five listed control IDs for defensive engineering review. Return only JSON of the form {\"priority\":[\"id\"]}. Allowed IDs: " + string(encode(plan.Checks))
	url := "http://127.0.0.1:11434/api/generate"
	payload := object{"model": model, "prompt": prompt, "format": "json", "stream": false, "options": object{"num_predict": 256}}
	var key string
	if provider == "openai" {
		key = os.Getenv("OPENAI_API_KEY")
		if key == "" {
			a.Status = "missing-key"
			return a
		}
		url = "https://api.openai.com/v1/responses"
		payload = object{"model": model, "input": prompt, "store": false, "max_output_tokens": 512, "text": object{"format": object{"type": "json_object"}}}
	}
	client := http.Client{Transport: transport, CheckRedirect: noRedirect, Timeout: 15 * time.Second}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, url, bytes.NewReader(encode(payload)))
	check(err)
	req.Header.Set("Content-Type", "application/json")
	if key != "" {
		req.Header.Set("Authorization", "Bearer "+key)
	}
	a.Status = "unavailable"
	res, err := client.Do(req)
	if err != nil {
		return a
	}
	defer res.Body.Close()
	if res.StatusCode != http.StatusOK {
		return a
	}
	raw, err := io.ReadAll(io.LimitReader(res.Body, 65537))
	if err != nil || len(raw) > 65536 {
		return a
	}
	a.Status = "invalid-response"
	var body struct {
		Done             bool
		Response, Status string
		Output           []struct {
			Type    string
			Content []struct{ Type, Text string }
		}
	}
	if json.Unmarshal(raw, &body) != nil {
		return a
	}
	var answer string
	if provider == "openai" && body.Status == "completed" {
		for _, item := range body.Output {
			for _, part := range item.Content {
				if item.Type == "message" && part.Type == "output_text" {
					answer += part.Text
				}
			}
		}
	} else if provider == "ollama" && body.Done {
		answer = body.Response
	}
	var proposal struct {
		Priority []string `json:"priority"`
	}
	dec := json.NewDecoder(bytes.NewBufferString(answer))
	dec.DisallowUnknownFields()
	if dec.Decode(&proposal) != nil || dec.Decode(new(any)) != io.EOF || len(proposal.Priority) == 0 || len(proposal.Priority) > 5 {
		return a
	}
	order := []string{}
	for _, id := range proposal.Priority {
		if !slices.Contains(plan.Checks, id) || slices.Contains(order, id) {
			return a
		}
		order = append(order, id)
	}
	for _, id := range plan.Checks {
		if !slices.Contains(order, id) {
			order = append(order, id)
		}
	}
	plan.Checks = order
	a.Priority = proposal.Priority
	a.Status = "applied"
	return a
}
