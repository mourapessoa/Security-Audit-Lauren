// Package lauren implements the portable, supervised subset of security-audit/v1.
package lauren

import (
	"embed"
	"encoding/json"
	"io/fs"
	"path"
	"regexp"
	"slices"
	"strings"
)

const base = ".agents/skills/security-audit/"

// Keep the exact same catalog, routing, review prompts and transitions in both runtimes.
//
//go:embed .agents/skills/security-audit/references/go-only.md
//go:embed .agents/skills/security-audit/references/runtime.json .agents/skills/security-audit/agents/workers/*.md
//go:embed .agents/skills/security-audit/references/*-languages.md .agents/skills/security-audit/references/go-rust.md .agents/skills/security-audit/references/kotlin-java.md
//go:embed .agents/skills/security-audit/references/vulnerability-checklist.md .agents/skills/security-audit/references/organizational-security.md .agents/skills/security-audit/references/distributed-security.md
//go:embed .agents/skills/security-audit/references/checklist-bigtry.md .agents/skills/security-audit/references/big-checklistTry-down.md
var bundle embed.FS

type object = map[string]any
type adapter struct {
	Extensions, Manifests  []string
	Tool, Tests, Reference string
}
type policy struct {
	ReviewPolicy                  map[string]string `json:"review_policy"`
	Contract                      string
	Cost                          int
	Languages                     map[string]adapter
	Workers, Overrides, Outcomes  map[string]string
	Defaults, Facets, Transitions map[string][]string
	TaskTransitions               map[string][]string `json:"task_transitions"`
	Severities, Terminal, Passes  []string
	MaxRefinements                int `json:"max_refinements"`
}
type control struct {
	Check       string `json:"check"`
	Base        string `json:"base"`
	Title       string `json:"title"`
	Description string `json:"description"`
	Expected    string `json:"expected_result"`
	Worker      string `json:"worker"`
	Profile     string `json:"profile,omitempty"`
}
type topic struct {
	Expected string `json:"expected"`
	Refine   string `json:"refine"`
}
type catalog struct {
	policy
	Controls map[string]control
	Order    []string
	Topics   map[string]map[string]topic
}

func read(name string) string { return reference(bundle, name) }

func reference(source fs.FS, name string) string {
	b, err := fs.ReadFile(source, base+name)
	if err != nil {
		panic("missing embedded reference")
	}
	return string(b)
}

var rules = loadCatalog(bundle)

func loadCatalog(source fs.FS) catalog {
	c := catalog{Controls: map[string]control{}, Topics: map[string]map[string]topic{}}
	if json.Unmarshal([]byte(reference(source, "references/runtime.json")), &c.policy) != nil {
		panic("invalid runtime policy")
	}
	add := func(v control) {
		if c.Controls[v.Check].Check != "" || v.Worker == "" {
			panic("inconsistent control")
		}
		c.Order = append(c.Order, v.Check)
		c.Controls[v.Check] = v
	}
	for _, doc := range []string{"vulnerability-checklist", "organizational-security", "distributed-security"} {
		for _, row := range table(source, doc+".md") {
			key := row[0]
			worker := c.Overrides[key]
			if worker == "" {
				worker = c.Workers[domain(key)]
			}
			add(control{key, key, row[1], row[2], row[3], worker, ""})
		}
	}
	pattern := regexp.MustCompile("(?m)^- \\[ \\] \\*\\*([A-Z]{2}-[0-9]{3})\\*\\* \x60([^\x60]+)\x60 · (.+)\\. (.+\\.)$")
	for _, group := range []struct {
		file, profile string
		count         int
	}{
		{"checklist-bigtry.md", "bigtry", 300}, {"big-checklistTry-down.md", "bigtry-down", 100},
	} {
		matches := pattern.FindAllStringSubmatch(reference(source, "references/"+group.file), -1)
		if len(matches) != group.count {
			panic("incomplete catalog")
		}
		for _, m := range matches {
			v := c.Controls[m[2]]
			v.Check = domain(m[2]) + "." + strings.ToLower(m[1])
			v.Title, v.Description, v.Profile = m[3], m[3]+". "+m[4], group.profile
			add(v)
		}
	}
	for name, a := range c.Languages {
		c.Topics[name] = map[string]topic{}
		for _, r := range table(source, a.Reference) {
			if domain(r[0]) == name {
				c.Topics[name][r[0]] = topic{r[1], r[2]}
			}
		}
	}
	return c
}
func table(source fs.FS, doc string) (rows [][]string) {
	for _, line := range strings.Split(reference(source, "references/"+doc), "\n") {
		if !strings.HasPrefix(line, "| \x60") {
			continue
		}
		columns := strings.Split(strings.Trim(line, "|"), "|")
		for i, s := range columns {
			columns[i] = strings.Trim(strings.TrimSpace(s), "\x60")
		}
		rows = append(rows, columns)
	}
	return
}
func domain(s string) string { part, _, _ := strings.Cut(s, "."); return part }

func expand(kind string, checks []string) []string {
	defaults, ok := rules.Defaults[kind]
	require(ok, "Tipo de ativo desconhecido.")
	if checks == nil {
		checks = defaults
	}
	require(len(checks) > 0 && len(checks) <= 128, "Selecione controles aplicáveis.")
	seen := map[string]bool{}
	var out []string
	for _, key := range checks {
		found := false
		for _, id := range rules.Order {
			v := rules.Controls[id]
			if key == "" || !(id == key || v.Profile == key || (v.Profile == "" && domain(id) == key)) {
				continue
			}
			found = true
			if !seen[id] {
				seen[id] = true
				out = append(out, id)
			}
		}
		require(found, "Controle desconhecido.")
	}
	return out
}

func language(file string) string {
	for name, a := range rules.Languages {
		if slices.Contains(a.Extensions, path.Ext(file)) || slices.Contains(a.Manifests, path.Base(file)) {
			return name
		}
	}
	return ""
}

func profiles(files []string) map[string]object {
	out := map[string]object{}
	for _, file := range files {
		lang := language(file)
		if lang == "" {
			continue
		}
		if out[lang] == nil {
			out[lang] = object{"files": []string{}, "topics": rules.Topics[lang], "test_format": rules.Languages[lang].Tests}
		}
		out[lang]["files"] = append(out[lang]["files"].([]string), file)
	}
	return out
}
