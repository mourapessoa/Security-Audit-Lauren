package lauren

import (
	"slices"
	"strings"
)

type step struct {
	File     string          `json:"file"`
	Topic    string          `json:"topic"`
	State    string          `json:"state,omitempty"`
	Observed string          `json:"observed"`
	Evidence *int            `json:"evidence,omitempty"`
	Progress map[string]bool `json:"progress,omitempty"`
}
type completion struct {
	Steps []step `json:"steps"`
	Limit int    `json:"limit"`
}
type followup struct {
	Origin   string `json:"origin_test_id"`
	Source   string `json:"source"`
	Previous string `json:"previous"`
	File     string `json:"file"`
	Topic    string `json:"topic"`
	Phase    string `json:"phase"`
	Round    int    `json:"round"`
	Limit    int    `json:"limit"`
}

func (s step) status() string {
	if s.Progress == nil {
		require(among(s.State, "complete partial missing unknown not-applicable"), "Estado inválido.")
		return s.State
	}
	p := s.Progress
	require(s.State == "" && len(p) == 3, "Progresso inválido.")
	for _, name := range []string{"required", "started", "finished"} {
		_, ok := p[name]
		require(ok, "Campo obrigatório ausente.")
	}
	if !p["required"] {
		return "not-applicable"
	}
	require(!p["finished"] || p["started"], "Conclusão sem início.")
	if p["finished"] {
		return "complete"
	}
	if p["started"] {
		return "partial"
	}
	return "missing"
}

// The Planner alone expands observed gaps. The main checklist gets priority.
// All stopping decisions and extra checks are preserved across process exits.
func (a *audit) adapt(item *test, t *task, r result, ids []string, previous string) {
	if item.Review != nil {
		require(r.Completion == nil, "Revisão aninhada recusada.")
		if item.Review.Phase == "refinement" {
			return
		}
		f := *item.Review
		f.Previous = previous
		a.advanceReview(item.control, t, f, r.Outcome, len(ids) > 0)
		return
	}
	if r.Completion == nil {
		return
	}
	c := r.Completion
	if c.Limit == 0 {
		c.Limit = 10
	}
	require(c.Limit >= 5 && c.Limit <= 10 && len(c.Steps) > 0 && len(c.Steps) <= rules.MaxRefinements, "Use 5 a 10 passagens e até 100 etapas.")
	seen := map[string]bool{}
	for _, s := range c.Steps {
		key := s.File + "\x00" + s.Topic
		require(!seen[key] && slices.Contains(t.Files, s.File) && rules.Topics[language(s.File)][s.Topic].Expected != "", "Etapa repetida ou fora do perfil.")
		seen[key] = true
		text(s.Observed)
		state := s.status()
		require(state != "unknown" || r.Outcome != "approved", "Etapa sem comprovação.")
		a.record("Completion", item.ID, item.Asset, t, object{"step": s, "state": state, "limit": c.Limit})
		if state != "partial" && state != "missing" {
			continue
		}
		require(among(r.Outcome, "needs-validation issue") && s.Evidence != nil, "Uma lacuna exige observação técnica.")
		i := *s.Evidence
		require(i >= 0 && i < len(ids), "Evidência inválida.")
		p := r.Evidence[i]
		require(among(p.Kind, "code config control-test trace audit-record") && p.Validation != "hypothesis" && p.Confidence != "low" &&
			(p.Artifact == s.File || strings.HasPrefix(p.Artifact, s.File+":")), "Prova insuficiente ou de outro arquivo.")
		a.advanceReview(item.control, t, followup{Origin: item.ID, Source: ids[i], Previous: previous, File: s.File, Topic: s.Topic, Limit: c.Limit}, r.Outcome, true)
	}
}
func (a *audit) advanceReview(c control, t *task, f followup, outcome string, proof bool) {
	topic := rules.Topics[language(f.File)][f.Topic]
	passed, refinements := true, 0
	for _, item := range a.Tests {
		r := item.Review
		if r == nil {
			continue
		}
		if r.Phase == "refinement" {
			refinements++
			if item.Asset == t.Asset && r.Topic == f.Topic && r.File == f.File {
				return
			}
		} else if r.Origin == f.Origin && r.File == f.File && r.Topic == f.Topic && item.Status != "PASSED" {
			passed = false
		}
	}
	reason := ""
	switch {
	case outcome == "issue":
		reason = "Achado registrado."
	case !proof || outcome == "blocked" || outcome == "not-applicable":
		reason = "Sem evidência para outra passagem."
	case f.Round >= f.Limit:
		reason = "Limite atingido."
	case f.Round >= 5 && passed:
		reason = "Cinco passagens sem divergência."
	}
	if reason == "" {
		c.Title = rules.Passes[f.Round]
		f.Round++
		f.Phase = "review"
	} else {
		refine := proof && f.Round > 0 && outcome != "blocked" && outcome != "not-applicable" && refinements < rules.MaxRefinements
		a.record("ReviewEnd", f.Origin, t.Asset, t, object{"reason": reason, "rounds": f.Round, "refinement": refine})
		if !refine {
			return
		}
		c.Title = topic.Refine
		f.Phase = "refinement"
	}
	c.Expected = topic.Expected
	c.Description = c.Title
	a.addTest(t.Asset, c, &f)
}
