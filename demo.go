package lauren

import (
	"fmt"
	"os"
	"path/filepath"
)

// A synthetic finalization contract. The first revision ignores the commit result.
// No source from the receiving project is compiled or invoked.
func finalize(commitOK, propagate bool) bool {
	return !propagate || commitOK
}

func demo() (any, error) {
	dir, err := os.MkdirTemp("", "lauren-demo-")
	if err != nil {
		return nil, fmt.Errorf("Sem área temporária.")
	}
	defer os.RemoveAll(dir)
	return runDemo(dir)
}

func runDemo(dir string) (output any, err error) {
	project, state := filepath.Join(dir, "project"), filepath.Join(dir, "state")
	if os.Mkdir(project, 0700) != nil || os.WriteFile(filepath.Join(project, "go.mod"), []byte("module example.invalid/demo\ngo 1.25\n"), 0600) != nil {
		return nil, fmt.Errorf("Falha na fixture.")
	}
	defer func() {
		if v := recover(); v != nil {
			output = nil
			err = fmt.Errorf("Falha na validação do laboratório.")
		}
	}()
	call := func(action string, msg any) any {
		if msg == nil {
			msg = object{}
		}
		data, err := transact(action, project, state, "demo", encode(msg))
		check(err)
		return data
	}
	auth := authorization{true, "lab"}
	setup := setup{authorization: auth, Goal: "Verificar finalização da compra fictícia", Architecture: "Laboratório Go", Inspect: true, Policy: "go-only",
		Assets: []asset{{Key: "orders", Kind: "application", Source: "fixture", Confidence: "observed", Files: []string{"go.mod"}, Checks: []string{"business.payment", "code.validation"}}}}
	call("init", setup)
	submit := func(t *task, ok bool) receiptData {
		actual := fmt.Sprintf("Sucesso informado com erro de commit = %t", finalize(false, ok))
		r := result{Summary: actual, Limitation: "Apenas amostra sintética.", Recommendation: "Condicionar o sucesso ao commit.", Confidence: "high", Review: map[string]string{"condition": "Resultado do commit.", "variations": "Sucesso e falha.", "boundaries": "Resposta final."},
			Evidence: []proof{{"control-test", "fixture:orders", "Esperado sucesso somente após confirmação.", actual, "lab", "high", "verified"}}}
		if t.Check == "code.validation" {
			valid := func(units int) bool { return units > 0 && units <= 5 }
			require(!valid(0) && valid(1) && valid(5) && !valid(6), "Validação inesperada.")
			r.Summary = "Apenas 1 e 5 aceitos na amostra 0, 1, 5 e 6."
			r.Evidence[0].Description = "Intervalo de quantidades aceitas entre 1 e 5."
			r.Evidence[0].Result = r.Summary
			r.Recommendation = "Manter limites no serviço."
			r.Review = map[string]string{"condition": "Quantidade permitida.", "variations": "Vizinhos dos limites.", "boundaries": "1 e 5 inclusivos."}
		}
		require(finalize(true, ok), "Confirmação inesperada.")
		r.Outcome = "approved"
		if t.Check == "business.payment" && finalize(false, ok) {
			r.Outcome = "issue"
		}
		if t.Purpose == "assessment" && r.Outcome == "issue" {
			r.Findings = []issue{{"Sucesso antecipado", "fixture:orders", "confirmed", "Pedido inconsistente.", "Propagar o erro.", "HIGH", []int{0}}}
		} else if t.Purpose != "assessment" {
			status := "confirmed"
			if ok {
				status = "fixed"
			}
			r.Validation = &validation{status, actual, "Retorno de commit ignorado.", "HIGH", "Pedido inconsistente.", []int{0}}
		}
		return decode[receiptData](encode(call("submit", response{rules.Contract, t.ID, t.Worker, r})))
	}
	first := call("plan", nil).(*task)
	id := submit(first, false).Findings[0]
	call("pause", decision{authorization: auth, Reason: "Interrupção simulada."})
	call("resume", decision{authorization: auth, Reason: "Retomar."})
	second := call("plan", nil).(*task)
	require(first.ID != second.ID, "Atribuição repetida.")
	submit(second, true)
	call("plan", nil)
	submit(call("plan", nil).(*task), false)
	for _, status := range []string{"APPROVAL_REQUIRED", "REMEDIATING", "FIXED"} {
		call("treat", decision{authorization: authorization{true, "lab-" + status}, Status: status, Finding: id, Reason: "Laboratório", Change: "fixture-v2", Regression: "Teste de erro de commit."})
	}
	call("retest", decision{authorization: auth, Finding: id, Change: "fixture-v2"})
	submit(call("plan", nil).(*task), true)
	call("plan", nil)
	report := call("report", nil).(object)
	require(report["state"] == "closed" && report["remediation"].(map[string]string)[id] == "VERIFIED", "Demonstração incompleta.")
	report["environment"] = "synthetic"
	return report, nil
}

type receiptData struct {
	Result   string   `json:"result"`
	Findings []string `json:"findings"`
	Evidence []string `json:"evidence"`
}
