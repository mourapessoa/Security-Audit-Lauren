package lauren

import (
	"bytes"
	"flag"
	"fmt"
	"io"
	"os"
	"slices"
	"strings"
)

const version = "1.2.4"

type decision struct {
	authorization
	Task       string `json:"task,omitempty"`
	Worker     string `json:"worker,omitempty"`
	Reason     string `json:"reason,omitempty"`
	Status     string `json:"status,omitempty"`
	Finding    string `json:"finding,omitempty"`
	Change     string `json:"change,omitempty"`
	Regression string `json:"regression,omitempty"`
}

func (a *audit) decide(op string, d decision) any {
	d.authorize()
	switch op {
	case "pause", "resume":
		text(d.Reason)
		require(op == "pause" && a.State == "open" || op == "resume" && a.State == "paused", "Transição inválida.")
		if op == "pause" {
			a.State = "paused"
		} else {
			a.State = "open"
		}
		a.record("State", "", "", nil, object{"state": a.State, "reference": d.Ref, "reason": d.Reason})
		return object{"state": a.State}
	case "cancel", "fail":
		t := a.active()
		text(d.Reason)
		require(t != nil && t.ID == d.Task && t.Worker == d.Worker, "Tarefa inválida.")
		status := "CANCELLED"
		if op == "fail" {
			status = "FAILED"
		}
		a.move(t, status)
		if t.Purpose == "assessment" {
			a.test(t.Test).Status = "BLOCKED"
		} else {
			a.treatment(a.finding(t.Finding), "VALIDATION_REQUIRED", t, object{"reason": d.Reason})
		}
		a.record("Result", t.Test, t.Asset, t, object{"outcome": "blocked", "limitation": d.Reason, "reference": d.Ref, "test_id": t.Test})
		return object{"status": status}
	case "retry":
		text(d.Reason)
		require(a.Phase == "ASSESSMENT" && a.active() == nil, "Aguarde a tarefa atual.")
		for _, item := range a.Tests {
			n := len(item.Results)
			if item.Status == "BLOCKED" && n > 0 && n < 3 && item.Results[n-1] == d.Task {
				item.Status = "PENDING"
				a.record("Retry", item.ID, item.Asset, nil, object{"task": d.Task, "reason": d.Reason, "reference": d.Ref})
				return object{"status": item.Status, "test_id": item.ID}
			}
		}
		panic(refusal("Tentativa inválida ou esgotada."))
	case "approve":
		t := a.active()
		require(t != nil && t.ID == d.Task && t.Worker == d.Worker && t.Status == "APPROVAL_REQUIRED", "Aprovação inválida.")
		a.record("Gate", "", t.Asset, t, object{"reference": d.Ref})
		a.move(t, "APPROVED")
		a.move(t, "RUNNING")
		return t
	}
	require(a.Phase == "FINDING_REMEDIATION", "Conclua a avaliação.")
	f := a.finding(d.Finding)
	if op == "retest" {
		text(d.Change)
		for _, e := range a.History {
			if e.Kind == "RetestRequest" && e.Parent == f.ID && e.Data["change"] == d.Change {
				return object{"request": e.ID}
			}
		}
		require(f.Treatment == "FIXED" && d.Change == f.Change, "Registre correção e regressão antes do reteste.")
		id := a.record("RetestRequest", f.ID, f.Asset, nil, object{"change": d.Change, "reference": d.Ref})
		a.treatment(f, "RETEST_REQUIRED", nil, object{"reference": d.Ref})
		return object{"request": id}
	}
	text(d.Reason)
	require(slices.Contains(rules.Transitions[f.Treatment], d.Status), "Transição de tratamento inválida.")
	if d.Status == "REMEDIATING" {
		const msg = "Informe uma aprovação nova e específica para esta correção."
		d.Ref = strings.TrimSpace(d.Ref)
		require(d.Ref != strings.TrimSpace(a.Scope.Ref), msg)
		for _, event := range a.events("Treatment") {
			if event.Data["status"] == "APPROVAL_REQUIRED" || event.Data["status"] == "REMEDIATING" {
				ref, _ := event.Data["reference"].(string)
				require(d.Ref != strings.TrimSpace(ref), msg)
			}
		}
	}
	data := object{"reference": d.Ref, "reason": d.Reason}
	if d.Status == "FIXED" {
		fields(d.Change, d.Regression)
		for _, e := range a.History {
			require(!(e.Kind == "RetestRequest" && e.Parent == f.ID && e.Data["change"] == d.Change), "Use uma nova referência de alteração.")
		}
		f.Change = d.Change
		data["change"] = d.Change
		data["regression"] = d.Regression
	}
	a.treatment(f, d.Status, nil, data)
	return object{"finding": d.Finding, "status": d.Status}
}

func (a *audit) report() object {
	counts := map[string]int{"PENDING": 0, "IN_PROGRESS": 0}
	for _, s := range rules.Outcomes {
		counts[s] = 0
	}
	for _, item := range a.Tests {
		counts[item.Status]++
	}
	treatments := map[string]string{}
	for _, f := range a.Findings {
		treatments[f.ID] = f.Treatment
	}
	report := object{"audit": a.ID, "state": a.State, "phase": a.Phase, "total": len(a.Tests), "counts": counts,
		"reviewed": counts["PASSED"] + counts["FAILED"], "processed": len(a.Tests) - counts["PENDING"] - counts["IN_PROGRESS"],
		"remediation": treatments, "findings": a.Findings, "evidence": a.events("Evidence"), "results": a.events("Result"),
		"validations": a.events("Validation"), "tasks": len(a.Tasks), "reserved_tokens": len(a.Tasks) * rules.Cost}
	if events := a.events("Discovery"); len(events) > 0 {
		snapshot := events[0].Data
		report["discovery"] = snapshot["inventory"]
		report["selection"] = snapshot["selection"]
		report["advice"] = snapshot["advice"]
		report["depth"] = snapshot["depth"]
		report["tests"] = a.Tests
	}
	return report
}
func (a *audit) events(kind string) []event {
	events := []event{}
	for _, e := range a.History {
		if e.Kind == kind {
			events = append(events, e)
		}
	}
	return events
}
func (a *audit) execute(project, op string, raw []byte) any {
	switch op {
	case "init":
		return a.initialize(project, decode[setup](raw))
	case "inventory":
		return object{"assets": a.Scope.Assets, "metadata": a.Metadata, "policy": a.Scope.Policy}
	case "checklist":
		report := a.report()
		report["tests"] = a.Tests
		return report
	case "runtime":
		files := []string{}
		for _, s := range a.Scope.Assets {
			files = append(files, s.Files...)
		}
		return runtimeInfo(files)
	case "report", "dashboard":
		return a.report()
	case "assessment-report":
		require(a.Initial != nil, "Avaliação ainda aberta.")
		return a.Initial
	case "graph":
		return object{"assets": a.Scope.Assets, "relationships": a.events("AssetRelationship"), "tests": a.Tests, "tasks": a.Tasks, "findings": a.Findings, "exploration": a.History}
	case "history":
		return a.History
	case "evidence":
		return a.events("Evidence")
	case "pause", "resume":
		return a.decide(op, decode[decision](raw))
	}
	require(a.State == "open", "Auditoria pausada ou encerrada.")
	switch op {
	case "plan":
		require(len(a.events("Discovery")) == 0, "Retome o fluxo automático com audit e --resume.")
		decode[struct{}](raw)
		return a.plan()
	case "packet":
		addr := decode[struct{ Task, Worker string }](raw)
		t := a.active()
		require(t != nil && t.ID == addr.Task && t.Worker == addr.Worker, "Atribuição inválida.")
		return a.packet(t)
	case "approve", "treat", "retest", "cancel", "fail", "retry":
		return a.decide(op, decode[decision](raw))
	case "budget":
		in := decode[struct {
			authorization
			Limits limits `json:"limits"`
		}](raw)
		in.authorize()
		in.Limits.normalize()
		a.Scope.Limits = in.Limits
		a.record("Budget", "", "", nil, object{"reference": in.Ref, "limits": in.Limits})
		return in.Limits
	case "submit":
		return a.submit(decode[response](raw))
	}
	panic(refusal("Operação indisponível no modo Go."))
}

const help = `Lauren Security Intelligence — Go
lauren version | catalog | demo | skill
lauren audit CAMINHO [--depth standard|deep|expert] [--format text|json] [--no-banner]
  [--state DIR] [--audit ID] [--resume] [--provider openai|ollama --model NOME --allow-ai]
Em terminal de texto, --no-banner oculta o escudo e NO_COLOR=1 desativa as cores.
Somente projeto local autorizado. Sem rede por padrão. IA opcional para priorizar controles.
lauren OPERAÇÃO --project RAIZ --state DIRETÓRIO_PRIVADO --audit ID
JSON em stdin. Sem entrada vale {}. Ações de leitura não executam o projeto.
init runtime inventory plan approve packet submit cancel fail retry checklist evidence history graph
pause resume budget dashboard assessment-report treat retest report
`

func Run(args []string, in io.Reader, out, diagnostics io.Writer) int {
	if len(args) == 0 || args[0] == "--help" || args[0] == "help" {
		fmt.Fprint(out, help)
		return 0
	}
	var data any
	var err error
	switch args[0] {
	case "audit":
		return runAudit(args[1:], out, diagnostics)
	case "version":
		data = object{"version": version, "contract": rules.Contract, "runtime": "go"}
	case "catalog":
		data = object{"controls": rules.Controls, "languages": rules.Languages}
	case "skill":
		fmt.Fprint(out, read("references/go-only.md"))
		return 0
	case "demo":
		data, err = demo()
	default:
		flags := flag.NewFlagSet("lauren", flag.ContinueOnError)
		flags.SetOutput(io.Discard)
		root := flags.String("project", "", "")
		state := flags.String("state", "", "")
		id := flags.String("audit", "", "")
		if flags.Parse(args[1:]) != nil || flags.NArg() != 0 {
			fmt.Fprint(diagnostics, help)
			return 2
		}
		var raw []byte
		if f, ok := in.(*os.File); ok {
			if st, e := f.Stat(); e == nil && st.Mode()&os.ModeCharDevice != 0 {
				in = bytes.NewReader(nil)
			}
		}
		raw, err = io.ReadAll(io.LimitReader(in, 131073))
		if err != nil || len(raw) > 131072 {
			fmt.Fprintln(diagnostics, "Entrada inválida. Limite de 128 KiB.")
			return 2
		}
		if len(bytes.TrimSpace(raw)) == 0 {
			raw = []byte("{}")
		}
		data, err = transact(args[0], *root, *state, *id, raw)
	}
	if err != nil {
		fmt.Fprintln(diagnostics, "Operação recusada.", err)
		return 2
	}
	if _, err = fmt.Fprintln(out, string(encode(data))); err != nil {
		return 2
	}
	return 0
}
