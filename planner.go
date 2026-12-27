package lauren

import (
	"maps"
	"slices"
	"strings"
)

type event struct {
	ID     string `json:"id"`
	Audit  string `json:"audit"`
	Kind   string `json:"kind"`
	Asset  string `json:"asset,omitempty"`
	Task   string `json:"task,omitempty"`
	Worker string `json:"worker,omitempty"`
	Parent string `json:"parent,omitempty"`
	Stamp  string `json:"stamp"`
	Data   object `json:"data"`
}
type test struct {
	control
	ID       string    `json:"test_id"`
	Asset    string    `json:"asset"`
	Status   string    `json:"status"`
	Results  []string  `json:"execution_history,omitempty"`
	Evidence []string  `json:"evidence_ids,omitempty"`
	Findings []string  `json:"finding_ids,omitempty"`
	Review   *followup `json:"language_review,omitempty"`
}
type task struct {
	ID         string   `json:"task"`
	Worker     string   `json:"worker"`
	Asset      string   `json:"asset"`
	Test       string   `json:"test_id"`
	Check      string   `json:"check"`
	Finding    string   `json:"finding,omitempty"`
	Status     string   `json:"status"`
	Purpose    string   `json:"purpose"`
	Files      []string `json:"files"`
	Review     []string `json:"review_fields"`
	Tools      []string `json:"allowed_tools"`
	Goal       string   `json:"goal"`
	Completion string   `json:"completion"`
	Reason     string   `json:"why"`
}
type finding struct {
	ID        string   `json:"finding_id"`
	Test      string   `json:"test_id"`
	Asset     string   `json:"asset"`
	Title     string   `json:"title"`
	Severity  string   `json:"severity"`
	Location  string   `json:"location"`
	Impact    string   `json:"impact"`
	Fix       string   `json:"fix"`
	Evidence  []string `json:"evidence_ids"`
	Status    string   `json:"status"`
	Treatment string   `json:"treatment"`
	Change    string   `json:"change,omitempty"`
}
type audit struct {
	ID       string     `json:"audit"`
	Key      string     `json:"key"`
	Version  string     `json:"version"`
	State    string     `json:"state"`
	Phase    string     `json:"phase"`
	Scope    setup      `json:"scope"`
	Metadata []metadata `json:"metadata"`
	Tests    []*test    `json:"tests"`
	Tasks    []*task    `json:"tasks"`
	Findings []*finding `json:"findings"`
	History  []event    `json:"history"`
	Initial  object     `json:"assessment_report,omitempty"`
}

func (a *audit) record(kind, parent, asset string, t *task, data object) string {
	e := event{ID: uid(), Audit: a.ID, Kind: kind, Parent: parent, Asset: asset, Stamp: now(), Data: data}
	if t != nil {
		e.Task = t.ID
		e.Worker = t.Worker
		e.Asset = t.Asset
	}
	a.History = append(a.History, e)
	return e.ID
}
func (a *audit) initialize(dir string, s setup) any {
	s.validate()
	a.Scope = s
	a.Metadata = inspect(dir, s)
	a.record("Audit", "", "", nil, object{"goal": s.Goal, "architecture": s.Architecture, "authorization_ref": s.Ref})
	for _, item := range s.Assets {
		a.record("Asset", "", item.Key, nil, object{"source": item.Source, "confidence": item.Confidence})
		for _, dep := range item.Depends {
			a.record("AssetRelationship", "", item.Key, nil, object{"target": dep, "relation": "depends-on", "source": item.Source, "confidence": item.Confidence})
		}
		for _, check := range item.Checks {
			a.addTest(item.Key, rules.Controls[check], nil)
		}
	}
	return object{"audit": a.ID, "state": a.State, "total": len(a.Tests), "metadata": a.Metadata}
}

func (a *audit) addTest(key string, c control, r *followup) {
	parent := ""
	if r != nil {
		parent = r.Origin
	}
	id := a.record("Test", parent, key, nil, object{"check": c.Check, "title": c.Title})
	a.Tests = append(a.Tests, &test{ID: id, Asset: key, control: c, Status: "PENDING", Review: r})
}
func (a *audit) asset(key string) asset {
	for _, item := range a.Scope.Assets {
		if item.Key == key {
			return item
		}
	}
	panic(refusal("Ativo inválido."))
}
func (a *audit) test(id string) *test {
	for _, item := range a.Tests {
		if item.ID == id {
			return item
		}
	}
	panic(refusal("Teste inválido."))
}
func (a *audit) finding(id string) *finding {
	for _, f := range a.Findings {
		if f.ID == id {
			return f
		}
	}
	panic(refusal("Achado inválido."))
}
func (a *audit) active() *task {
	if n := len(a.Tasks); n > 0 {
		t := a.Tasks[n-1]
		if t.Status == "RUNNING" || t.Status == "APPROVAL_REQUIRED" {
			return t
		}
	}
	return nil
}
func (a *audit) move(t *task, status string) {
	require((t.Status == "" && status == "PENDING") || slices.Contains(rules.TaskTransitions[t.Status], status), "Transição de tarefa inválida.")
	t.Status = status
	a.record("TaskState", "", t.Asset, t, object{"status": status})
}
func (a *audit) treatment(f *finding, state string, t *task, data object) {
	f.Treatment = state
	data["status"] = state
	a.record("Treatment", f.ID, f.Asset, t, data)
}

// A single Planner assigns tasks. Candidates stay in catalog order at equal risk.
func (a *audit) next() (*test, string, string) {
	var best *test
	rank := -1
	fid := ""
	purpose := "assessment"
	if a.Phase == "ASSESSMENT" {
		pending := map[string]bool{}
		affected := map[string]bool{}
		for _, test := range a.Tests {
			if test.Status == "PENDING" {
				pending[test.Asset] = true
			}
		}
		for _, f := range a.Findings {
			affected[f.Asset] = true
		}
		for _, test := range a.Tests {
			if test.Status != "PENDING" {
				continue
			}
			s := a.asset(test.Asset)
			if slices.ContainsFunc(s.Depends, func(k string) bool { return pending[k] }) {
				continue
			}
			n := s.Priority
			if affected[s.Key] || slices.ContainsFunc(s.Depends, func(k string) bool { return affected[k] }) {
				n++
			}
			if test.Review != nil {
				n = 0
			}
			if n > rank {
				best, rank = test, n
			}
		}
	} else {
		for _, f := range a.Findings {
			if f.Treatment != "OPEN" && f.Treatment != "RETEST_REQUIRED" {
				continue
			}
			n := 10 - slices.Index(rules.Severities, f.Severity)
			if n <= rank {
				continue
			}
			rank, best, fid = n, a.test(f.Test), f.ID
			purpose = "analysis"
			if f.Treatment == "RETEST_REQUIRED" {
				purpose = "retest"
			}
		}
	}
	return best, fid, purpose
}

func (a *audit) plan() any {
	if t := a.active(); t != nil {
		return object{"awaiting": t.ID, "worker": t.Worker, "status": t.Status}
	}
	item, fid, purpose := a.next()
	if item == nil {
		if a.Phase == "ASSESSMENT" {
			for _, v := range a.Tests {
				require(v.Status != "IN_PROGRESS" && v.Status != "PENDING", "Verifique as dependências.")
			}
			a.Initial = decode[object](encode(a.report()))
			a.record("AssessmentReport", "", "", nil, object{"tests": len(a.Tests), "findings": len(a.Findings)})
			if len(a.Findings) > 0 {
				a.Phase = "FINDING_REMEDIATION"
				return object{"phase": a.Phase, "state": a.State}
			}
		}
		for _, f := range a.Findings {
			if !slices.Contains(rules.Terminal, f.Treatment) {
				return object{"phase": a.Phase, "awaiting_decision": f.ID, "status": f.Treatment}
			}
		}
		a.State = "closed"
		a.record("State", "", "", nil, object{"state": "closed", "reason": "Checklist processado e decisões registradas."})
		return object{"state": "closed"}
	}
	worker := item.Worker
	if purpose == "analysis" {
		worker = "remediation"
	} else if purpose == "retest" {
		worker = "validation"
	}
	b := a.Scope.Limits
	used := 0
	for _, t := range a.Tasks {
		if t.Worker == worker {
			used++
		}
	}
	if len(a.Tasks) >= b.Cycles || (len(a.Tasks)+1)*rules.Cost > b.Tokens || used >= b.PerWorker {
		return object{"reason": "Orçamento esgotado. Solicitar decisão do operador.", "limited": true, "worker": worker}
	}
	asset := a.asset(item.Asset)
	files := asset.Files
	if item.Review != nil {
		files = []string{item.Review.File}
	}
	t := &task{ID: uid(), Worker: worker, Asset: item.Asset, Test: item.ID, Check: item.Base, Finding: fid, Purpose: purpose,
		Files: files, Tools: []string{"manual"}, Goal: a.Scope.Goal, Completion: item.Expected, Review: rules.Facets[asset.Depth], Reason: purpose + " · " + item.Title}
	if len(a.events("Discovery")) > 0 {
		t.Tools = []string{"local-project"}
	}
	reason := a.record("Decision", item.ID, item.Asset, nil, object{"reason": t.Reason, "priority": asset.Priority})
	a.Tasks = append(a.Tasks, t)
	a.record("Task", reason, item.Asset, t, object{"test_id": item.ID, "purpose": purpose, "finding": fid})
	a.move(t, "PENDING")
	if asset.Approval {
		a.move(t, "APPROVAL_REQUIRED")
	} else {
		a.move(t, "APPROVED")
		a.move(t, "RUNNING")
	}
	if purpose == "assessment" {
		item.Status = "IN_PROGRESS"
		item.Results = append(item.Results, t.ID)
	}
	if purpose == "analysis" {
		a.treatment(a.finding(fid), "UNDER_ANALYSIS", t, object{})
	}
	return t
}

func (a *audit) packet(t *task) any {
	require(t.Status == "RUNNING", "Aprovação pendente.")
	item := a.test(t.Test)
	context := []event{}
	// Limit context to explicitly linked, minimized evidence.
	links := item.Evidence
	if t.Finding != "" {
		links = a.finding(t.Finding).Evidence
	}
	if item.Review != nil && t.Finding == "" {
		links = []string{item.Review.Source, item.Review.Previous}
	}
	for _, e := range a.History {
		if slices.Contains(links, e.ID) {
			context = append(context, e)
		}
	}
	return object{"review_policy": maps.Clone(rules.ReviewPolicy), "contract": rules.Contract, "audit": a.ID, "task": t.ID, "asset": t.Asset, "worker": t.Worker,
		"assignment": t, "test": item, "language_profiles": profiles(t.Files), "instructions": read("agents/workers/" + t.Worker + ".md"),
		"context": context, "restrictions": "Apenas revisão manual de material autorizado e minimizado. Sem rede ou execução do projeto."}
}

func (a *audit) saveFinding(t *task, s issue, ids []string) *finding {
	fields(s.Title, s.Location, s.Impact, s.Fix)
	require(slices.Contains(rules.Severities, s.Severity), "Severidade inválida.")
	for _, f := range a.Findings {
		if f.Asset == t.Asset && strings.EqualFold(s.Title, f.Title) && s.Location == f.Location {
			f.Evidence = append(f.Evidence, ids...)
			if s.Status == "confirmed" {
				f.Status = s.Status
				f.Severity = s.Severity
			}
			a.record("FindingLink", f.ID, t.Asset, t, object{"test_id": t.Test, "evidence": ids, "status": s.Status})
			return f
		}
	}
	id := a.record("Finding", t.Test, t.Asset, t, object{"test_id": t.Test, "title": s.Title, "status": s.Status, "severity": s.Severity, "evidence": ids})
	f := &finding{id, t.Test, t.Asset, s.Title, s.Severity, s.Location, s.Impact, s.Fix, ids, s.Status, "OPEN", ""}
	a.Findings = append(a.Findings, f)
	return f
}
