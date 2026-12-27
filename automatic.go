package lauren

import (
	"context"
	"flag"
	"fmt"
	"io"
	"maps"
	"net/http"
	"os"
	"path/filepath"
	"slices"
	"strings"
)

type options struct {
	Project, State, ID, Depth, Format, Provider, Model string
	Resume, AllowAI, NoBanner                          bool
}

func parseAudit(args []string) options {
	require(len(args) > 0 && !strings.HasPrefix(args[0], "-"), "Use lauren audit CAMINHO. Escolha somente um projeto local autorizado.")
	o := options{Project: args[0]}
	f := flag.NewFlagSet("audit", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	f.StringVar(&o.State, "state", "", "")
	f.StringVar(&o.ID, "audit", "", "")
	f.StringVar(&o.Depth, "depth", "", "")
	f.StringVar(&o.Format, "format", "text", "")
	f.StringVar(&o.Provider, "provider", "off", "")
	f.StringVar(&o.Model, "model", "", "")
	f.BoolVar(&o.Resume, "resume", false, "")
	f.BoolVar(&o.NoBanner, "no-banner", false, "")
	f.BoolVar(&o.AllowAI, "allow-ai", false, "")
	require(f.Parse(args[1:]) == nil && f.NArg() == 0, "Opção inválida. Consulte lauren --help.")
	o.Depth = strings.ToUpper(o.Depth)
	require(o.Depth == "" || len(rules.Facets[o.Depth]) > 0, "Use standard, deep ou expert.")
	require(among(o.Format, "json text"), "Use text ou json.")
	require((o.Provider == "off" && o.Model == "" && !o.AllowAI) ||
		(among(o.Provider, "openai ollama") && o.AllowAI && !o.Resume && modelName.MatchString(o.Model)),
		"Para priorização opcional use --provider openai ou ollama, --model NOME e --allow-ai apenas em novas auditorias.")
	require(!o.Resume || o.ID != "", "Para retomar indique --audit ID --resume.")
	if o.ID == "" {
		o.ID = "auto-" + uid()[:16]
	}
	short(o.ID)
	if o.State == "" {
		home, e := os.UserHomeDir()
		check(e)
		o.State = filepath.Join(home, ".lauren")
	}
	return o
}

type localRun struct {
	options
	Summary discovery `json:"discovery"`
	Plan    selection `json:"selection"`
	Advice  advice    `json:"advice"`
}

func (r *localRun) transact(op string, fn func(*audit, string) any) any {
	// Explicit invocation authorizes read-only discovery of this path, never edits,
	// external probes, AI calls without opt-in, or closure of a manual case.
	result, err := withState(op, r.Project, r.State, r.ID, encode(authorization{true, "cli-local"}), fn)
	if err != nil {
		panic(refusal(err.Error()))
	}
	return result
}

func (r *localRun) start(ctx context.Context, transport http.RoundTripper) {
	action := "init"
	if r.Resume {
		action = "resume-local"
	}
	r.transact(action, func(a *audit, dir string) any {
		r.Project = dir
		r.Summary = discover(dir, maxEntries)
		if r.Resume {
			events := a.events("Discovery")
			require(len(events) == 1 && events[0].Data["runtime"] == version, "Escolha uma auditoria automática da mesma versão.")
			saved := events[0].Data
			require(saved["fingerprint"] == hash(encode(r.Summary)), "Inventário alterado. Inicie outra auditoria para este recorte.")
			require(r.Depth == "" || r.Depth == saved["depth"], "Profundidade diferente da auditoria original.")
			r.Depth, _ = saved["depth"].(string)
			require(len(rules.Facets[r.Depth]) > 0, "Profundidade inválida no estado salvo.")
			r.Plan = decode[selection](encode(saved["selection"]))
			r.Advice = decode[advice](encode(saved["advice"]))
			return nil
		}
		if r.Depth == "" {
			r.Depth = "DEEP"
		}
		r.Plan = r.Summary.selectChecks(r.Depth)
		r.Advice = prioritize(ctx, r.Provider, r.Model, &r.Plan, transport)
		s := setup{authorization: authorization{true, "cli-local"}, Goal: "Verificar controles locais e classificar lacunas de evidência.",
			Architecture: "Inventário de projeto local", Assets: []asset{{Key: "project", Kind: "application", Source: "Inventário estático autorizado",
				Files: []string{}, Checks: r.Plan.Checks, Confidence: "observed", Depth: r.Depth}}}
		a.initialize(dir, s)
		a.record("Discovery", "", "project", nil, object{"runtime": version, "depth": r.Depth, "inventory": r.Summary, "selection": r.Plan,
			"advice": r.Advice, "fingerprint": hash(encode(r.Summary))})
		return nil
	})
}

type progress struct {
	Done, Total, Pending, Passed, Unclear, Evidence, Findings, Remediated int
	Check, Worker, Status                                                 string
}

func (a *audit) progress(t *task) progress {
	c := a.report()["counts"].(map[string]int)
	p := progress{Total: len(a.Tests), Pending: c["PENDING"] + c["IN_PROGRESS"], Passed: c["PASSED"], Unclear: c["NEEDS_REVIEW"],
		Evidence: len(a.events("Evidence")), Findings: len(a.Findings)}
	p.Done = p.Total - p.Pending
	for _, f := range a.Findings {
		if f.Treatment == "VERIFIED" {
			p.Remediated++
		}
	}
	if t != nil {
		p.Check = t.Check
		p.Worker = t.Worker
		p.Status = a.test(t.Test).Status
	}
	return p
}

// Keep one commit boundary per result. Never consume a manual assignment,
// cross the remediation boundary or bypass a pause or a budget.
func (r *localRun) step(observations map[string]observation) (progress, bool) {
	p := r.transact("local-step", func(a *audit, _ string) any {
		discoveries := a.events("Discovery")
		require(len(discoveries) == 1 && discoveries[0].Data["fingerprint"] == hash(encode(r.Summary)), "O inventário mudou.")
		if a.State == "closed" || a.Phase != "ASSESSMENT" {
			return a.progress(nil)
		}
		require(a.State == "open" && a.active() == nil, "Auditoria pausada ou com atribuição ativa. Consulte o histórico.")
		next := a.plan()
		t, ok := next.(*task)
		if !ok {
			require(a.Initial != nil, "Orçamento ou autorização pendente. Consulte o painel.")
			return a.progress(nil)
		}
		require(t.Purpose == "assessment" && t.Status == "RUNNING" && r.Plan.Reasons[t.Check] != "", "Tarefa fora do plano automático.")
		require(slices.Equal(t.Tools, []string{"local-project"}), "Ferramenta fora da autorização local.")
		a.record("ToolExecution", t.Test, t.Asset, t, object{"adapter": "local-project", "check": t.Check, "snapshot": r.Summary.Digest})
		a.submit(localResponse(t, r.Plan.Reasons[t.Check], observations, r.Summary.Digest))
		return a.progress(t)
	}).(progress)
	return p, p.Check == ""
}

// Keep stdout machine-readable. Refresh one line on interactive terminals,
// and emit append-only progress for pipes, files and CI.
func isTerminal(w io.Writer) bool {
	f, ok := w.(*os.File)
	if !ok || os.Getenv("TERM") == "dumb" {
		return false
	}
	info, err := f.Stat()
	return err == nil && info.Mode()&os.ModeCharDevice != 0
}

func (p progress) display(w io.Writer, interactive bool) {
	if interactive {
		filled := 12 * p.Done / p.Total
		fmt.Fprintf(w, "\r\x1b[2K[%s%s] %d/%d OK %d REV %d EV %d FIX %d/%d %.22s",
			strings.Repeat("=", filled), strings.Repeat(".", 12-filled), p.Done, p.Total, p.Passed, p.Unclear, p.Evidence, p.Remediated, p.Findings, p.Check)
		return
	}
	fmt.Fprintf(w, "[%d/%d %3d%%] %-12s %-25s · %s · evidências %d · aprovados %d · revisão %d · correções verificadas %d/%d\n",
		p.Done, p.Total, p.Done*100/p.Total, p.Status, p.Check, p.Worker, p.Evidence, p.Passed, p.Unclear, p.Remediated, p.Findings)
}

func (r *localRun) run(ctx context.Context, transport http.RoundTripper, live io.Writer) object {
	interactive, restore := prepareConsole(live, isTerminal(live))
	defer restore()
	r.banner(live, interactive)
	fmt.Fprintf(live, "Lauren · %s · Inventário local\n", r.ID)
	if r.Provider != "off" {
		fmt.Fprintln(live, "Priorização opcional com", r.Provider, "· até 15 s")
	}
	r.start(ctx, transport)
	d := r.Summary
	fmt.Fprintf(live, "Arquivos %d · Conteúdo lido %d · Exclusões %d · Falhas de leitura %d · Limite %t\n", d.Files, d.Read, d.Excluded, d.Unreadable, d.Limited)
	fmt.Fprintf(live, "Linguagens %v · Frameworks %v · Profundidade %s · IA %s/%s\n", slices.Sorted(maps.Keys(d.Languages)), d.Frameworks, r.Depth, r.Advice.Provider, r.Advice.Status)
	if interactive {
		fmt.Fprintln(live, "OK aprovados · REV revisão · EV evidências · FIX correções verificadas")
		defer fmt.Fprintln(live)
	}
	observations := d.observations()
	for {
		require(ctx.Err() == nil, "Interrompida entre itens. Use --audit ID --resume.")
		p, done := r.step(observations)
		if done {
			break
		}
		p.display(live, interactive)
	}
	return r.transact("local-report", func(a *audit, _ string) any {
		return a.report()
	}).(object)
}

func renderReport(report object) string {
	var b strings.Builder
	counts := report["counts"].(map[string]int)
	fmt.Fprintf(&b, "Lauren · %s · %s\nProcessados %d/%d · Aprovados %d · Revisão %d · Bloqueados %d · Achados %d\n",
		report["audit"], report["state"], report["processed"], report["total"], counts["PASSED"], counts["NEEDS_REVIEW"], counts["BLOCKED"], len(report["findings"].([]*finding)))
	b.WriteString("O progresso mede o checklist selecionado. As conclusões valem apenas para a amostra local.\n")
	items := map[string]*test{}
	for _, item := range report["tests"].([]*test) {
		items[item.ID] = item
	}
	for _, e := range report["results"].([]event) {
		item := items[e.Parent]
		fmt.Fprintf(&b, "\n[%s] %s · %s · %s\n  %s\n  %s\n", item.Status, item.Check, item.Title, e.Worker, e.Data["summary"], e.Data["recommendation"])
	}
	return b.String()
}

func automatic(args []string, out, live io.Writer, transport http.RoundTripper) (value any, err error) {
	defer recoverRefusal(&value, &err)
	r := localRun{options: parseAudit(args)}
	report := r.run(context.Background(), transport, live)
	if r.Format == "json" {
		return fmt.Fprintln(out, string(encode(report)))
	}
	return fmt.Fprint(out, renderReport(report))
}

func runAudit(args []string, out, live io.Writer) int {
	_, err := automatic(args, out, live, &http.Transport{DisableKeepAlives: true})
	if err != nil {
		fmt.Fprintln(live, "Auditoria interrompida.", err)
		return 2
	}
	return 0
}
