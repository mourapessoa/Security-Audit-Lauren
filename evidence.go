package lauren

import (
	"slices"
	"strings"
)

type proof struct {
	Kind        string `json:"kind"`
	Artifact    string `json:"artifact"`
	Description string `json:"description"`
	Result      string `json:"result"`
	Tool        string `json:"tool"`
	Confidence  string `json:"confidence"`
	Validation  string `json:"validation"`
}
type issue struct {
	Title    string `json:"title"`
	Location string `json:"location"`
	Status   string `json:"status"`
	Impact   string `json:"impact"`
	Fix      string `json:"fix"`
	Severity string `json:"severity"`
	Evidence []int  `json:"evidence"`
}
type validation struct {
	Status     string `json:"status"`
	Comparison string `json:"comparison"`
	Root       string `json:"root_cause,omitempty"`
	Severity   string `json:"severity,omitempty"`
	Impact     string `json:"impact,omitempty"`
	Evidence   []int  `json:"evidence"`
}
type result struct {
	Outcome        string            `json:"outcome"`
	Summary        string            `json:"summary"`
	Recommendation string            `json:"recommendation"`
	Limitation     string            `json:"limitation"`
	Confidence     string            `json:"confidence"`
	Review         map[string]string `json:"review,omitempty"`
	Evidence       []proof           `json:"evidence,omitempty"`
	Findings       []issue           `json:"findings,omitempty"`
	Validation     *validation       `json:"validation,omitempty"`
	Completion     *completion       `json:"completion,omitempty"`
	State          string            `json:"control_state,omitempty"`
	Sample         string            `json:"sample,omitempty"`
}
type response struct {
	Contract string `json:"contract"`
	Task     string `json:"task"`
	Worker   string `json:"worker"`
	Result   result `json:"result"`
}

func among(s, words string) bool { return slices.Contains(strings.Fields(words), s) }
func (p proof) verified() bool   { return p.Validation == "verified" && p.Confidence != "low" }
func (r result) support(indexes []int, ids []string, strong bool) []string {
	require(len(indexes) > 0, "Vincule evidências à decisão.")
	var refs []string
	ok := false
	for _, i := range indexes {
		require(i >= 0 && i < len(ids) && !slices.Contains(refs, ids[i]), "Referência de evidência inválida.")
		refs = append(refs, ids[i])
		ok = ok || r.Evidence[i].verified()
	}
	require(!strong || ok, "A conclusão exige evidência verificada com confiança suficiente.")
	return refs
}
func (a *audit) submit(msg response) any {
	require(msg.Contract == rules.Contract, "Contrato inválido.")
	digest := hash(encode(msg))
	for _, e := range a.History {
		if e.Kind == "Result" && e.Task == msg.Task {
			require(e.Data["submission"] == digest, "Já existe um retorno diferente para esta tarefa.")
			return receipt(e)
		}
	}
	t := a.active()
	require(t != nil && t.Status == "RUNNING" && t.ID == msg.Task && t.Worker == msg.Worker, "Tarefa não atribuída a este Worker.")
	r := msg.Result
	outcome := r.Outcome
	fields(r.Summary, r.Recommendation, r.Limitation)
	require(rules.Outcomes[outcome] != "" && among(r.Confidence, "low medium high"), "Resultado ou confiança inválida.")
	require(len(r.Evidence) <= 32 && len(r.Findings) <= 32, "Limite de evidências ou achados excedido.")
	for k := range r.Review {
		require(slices.Contains(t.Review, k), "Campo de revisão inesperado.")
	}
	if outcome == "approved" || outcome == "issue" {
		for _, k := range t.Review {
			text(r.Review[k])
		}
	}
	ids, fids := []string{}, []string{}
	for _, p := range r.Evidence {
		fields(p.Artifact, p.Description, p.Result)
		short(p.Tool)
		require(among(p.Kind, "code config control-test metadata log trace audit-record policy") && among(p.Validation, "observed verified hypothesis") && among(p.Confidence, "low medium high"), "Evidência fora do contrato.")
		if p.Kind == "code" || p.Kind == "config" {
			name, _, _ := strings.Cut(p.Artifact, ":")
			require(slices.Contains(t.Files, name), "Prova fora da atribuição.")
		}
		ids = append(ids, a.record("Evidence", t.Test, t.Asset, t, object{"proof": p, "record_sha256": hash(encode(p))}))
	}
	require(outcome != "approved" || slices.ContainsFunc(r.Evidence, proof.verified), "Falta evidência verificada.")
	item := a.test(t.Test)
	if t.Purpose == "assessment" {
		require(r.Validation == nil, "Validação sem achado.")
		if t.Worker == "organizational" && outcome != "not-applicable" {
			r.organization()
		}
		require(r.Completion == nil || t.Worker != "organizational", "Etapas de código exigem controle técnico.")
		confirmed := false
		for _, s := range r.Findings {
			require(among(s.Status, "confirmed suspected hypothesis unvalidated"), "Estado do achado inválido.")
			refs := r.support(s.Evidence, ids, s.Status == "confirmed")
			f := a.saveFinding(t, s, refs)
			require(!slices.Contains(fids, f.ID), "Achado duplicado.")
			fids = append(fids, f.ID)
			confirmed = confirmed || s.Status == "confirmed"
		}
		require((outcome == "issue") == confirmed && (len(fids) == 0 || confirmed || outcome == "needs-validation"), "Achados e resultado incompatíveis.")
		item.Status = rules.Outcomes[outcome]
		item.Evidence = ids
		item.Findings = fids
	} else {
		require(r.Completion == nil && len(r.Findings) == 0 && r.Validation != nil, "Use validação do achado original.")
		a.validateFinding(t, r, ids)
		fids = append(fids, t.Finding)
	}
	if outcome == "blocked" {
		a.move(t, "BLOCKED")
	} else {
		a.move(t, "COMPLETED")
	}
	a.record("Result", t.Test, t.Asset, t, object{"submission": digest, "outcome": outcome, "summary": r.Summary, "confidence": r.Confidence,
		"recommendation": r.Recommendation, "limitation": r.Limitation, "review": r.Review, "control_state": r.State, "sample": r.Sample,
		"evidence": ids, "findings": fids, "test_id": t.Test})
	e := a.History[len(a.History)-1]
	if t.Purpose == "assessment" {
		a.adapt(item, t, r, ids, e.ID)
	}
	return receipt(e)
}
func receipt(e event) object {
	return object{"result": e.ID, "findings": e.Data["findings"], "evidence": e.Data["evidence"]}
}
func (r result) organization() {
	text(r.Sample)
	ok := false
	for _, p := range r.Evidence {
		if !p.verified() || p.Kind == "policy" {
			continue
		}
		if r.State == "TESTED" && p.Kind != "control-test" {
			continue
		}
		if r.State == "OPERATIONAL" && !among(p.Kind, "log control-test audit-record") {
			continue
		}
		ok = true
	}
	switch r.State {
	case "INSUFFICIENT_EVIDENCE":
		require(among(r.Outcome, "blocked needs-validation"), "Evidência insuficiente.")
	case "DOCUMENTED", "IMPLEMENTED":
		require(r.Outcome == "needs-validation" && (r.State != "IMPLEMENTED" || ok), "Validar operação do controle.")
	case "OPERATIONAL", "TESTED":
		require(ok && r.Outcome != "issue", "Falta evidência operacional.")
	case "INEFFECTIVE", "ABSENT":
		require(ok && r.Outcome == "issue", "Falta prova da deficiência.")
	default:
		require(false, "Informe control_state e sample.")
	}
}

func (a *audit) validateFinding(t *task, r result, ids []string) {
	f := a.finding(t.Finding)
	v := r.Validation
	text(v.Comparison)
	want := map[string]string{"confirmed": "issue", "still-vulnerable": "issue", "partial": "issue", "fixed": "approved", "false-positive": "approved", "unvalidated": "needs-validation"}
	require(want[v.Status] == r.Outcome, "Resultado incompatível com a validação.")
	if t.Purpose == "analysis" {
		require(among(v.Status, "confirmed false-positive unvalidated"), "A análise inicial não encerra correções.")
		fields(v.Root, v.Impact)
		require(slices.Contains(rules.Severities, v.Severity), "Severidade inválida.")
		f.Severity = v.Severity
	}
	var refs []string
	if v.Status != "unvalidated" || len(v.Evidence) > 0 {
		refs = r.support(v.Evidence, ids, v.Status != "unvalidated")
	}
	state := "REMEDIATION_PROPOSED"
	switch v.Status {
	case "fixed":
		state = "VERIFIED"
	case "false-positive":
		state = "FALSE_POSITIVE"
	case "unvalidated":
		state = "VALIDATION_REQUIRED"
	}
	if v.Status != "unvalidated" {
		f.Status = v.Status
	}
	f.Evidence = append(f.Evidence, refs...)
	a.record("Validation", f.ID, t.Asset, t, object{"status": v.Status, "comparison": v.Comparison, "evidence": refs, "root_cause": v.Root, "impact": v.Impact, "recommendation": r.Recommendation})
	a.treatment(f, state, t, object{"reason": v.Comparison})
}
