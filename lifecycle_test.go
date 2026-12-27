package lauren

import (
	"reflect"
	"testing"
)

func (l lab) plan() *task {
	l.t.Helper()
	answer := l.run("plan", nil, false)
	task, ok := answer.(*task)
	if !ok {
		l.t.Fatalf("expected a task, got %v", answer)
	}
	return task
}

func (l lab) findings() []*finding {
	l.t.Helper()
	return l.run("report", nil, false).(object)["findings"].([]*finding)
}

func (l lab) events(kind string) []event {
	l.t.Helper()
	var matches []event
	for _, e := range l.run("history", nil, false).([]event) {
		if e.Kind == kind {
			matches = append(matches, e)
		}
	}
	return matches
}

func issueReply(t *task, title, level string) response {
	msg := reply(t)
	msg.Result.Outcome = "issue"
	msg.Result.Findings = []issue{{Title: title, Location: "a.go:4", Status: "confirmed", Impact: "Unconfirmed order", Fix: "Propagate error", Severity: level, Evidence: []int{0}}}
	return msg
}

func TestOrganizationalControlEvidence(t *testing.T) {
	for _, tc := range []struct {
		name, level, kind, outcome string
		refused                    bool
	}{
		{"unknown state", "UNKNOWN", "policy", "needs-validation", true},
		{"missing observation", "INSUFFICIENT_EVIDENCE", "", "blocked", false},
		{"missing proof cannot pass", "INSUFFICIENT_EVIDENCE", "policy", "approved", true},
		{"written policy", "DOCUMENTED", "policy", "needs-validation", false},
		{"policy is not implementation", "IMPLEMENTED", "policy", "needs-validation", true},
		{"implementation recorded", "IMPLEMENTED", "config", "needs-validation", false},
		{"configuration alone", "OPERATIONAL", "config", "approved", true},
		{"operational sample", "OPERATIONAL", "audit-record", "approved", false},
		{"operation is not test", "TESTED", "log", "approved", true},
		{"control exercised", "TESTED", "control-test", "approved", false},
		{"unproven absence", "ABSENT", "policy", "issue", true},
		{"absence verified", "ABSENT", "audit-record", "issue", false},
		{"ineffective", "INEFFECTIVE", "control-test", "issue", false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			l := fresh(t)
			s := config()
			s.Assets[0].Checks = []string{"iam.review"}
			l.run("init", s, false)
			assigned := l.plan()
			if assigned.Worker != "organizational" {
				t.Fatal(assigned)
			}
			msg := reply(assigned)
			if tc.outcome == "issue" {
				msg = issueReply(assigned, "Missing review", "HIGH")
			}
			r := &msg.Result
			r.Outcome, r.State, r.Sample = tc.outcome, tc.level, "Synthetic review window"
			if tc.kind == "" {
				r.Evidence = nil
			} else {
				r.Evidence[0].Kind = tc.kind
			}
			l.run("submit", msg, tc.refused)
			results := l.events("Result")
			if tc.refused {
				if len(results) != 0 || len(l.events("Evidence")) != 0 || len(l.findings()) != 0 {
					t.Fatal("rejected evidence persisted")
				}
				if current := l.run("plan", nil, false).(object)["awaiting"]; current != assigned.ID {
					t.Fatal("lost assignment")
				}
				return
			}
			if len(results) != 1 || results[0].Data["control_state"] != tc.level || results[0].Data["sample"] != r.Sample {
				t.Fatal(results)
			}
			rows := l.run("checklist", nil, false).(object)["tests"].([]*test)
			if len(rows) != 1 || rows[0].Status != rules.Outcomes[tc.outcome] {
				t.Fatal("unexpected checklist state")
			}
			if (len(l.findings()) == 1) != (tc.outcome == "issue") {
				t.Fatal("unexpected finding count")
			}
		})
	}
}

func TestLinkedFindingsAndRemediationOrder(t *testing.T) {
	l := fresh(t)
	s := config()
	s.Assets[0].Checks = []string{"code.validation", "code.process"}
	l.run("init", s, false)
	first := l.plan()
	suspected := issueReply(first, "Unfinished commit", "LOW")
	suspected.Result.Outcome = "needs-validation"
	suspected.Result.Findings[0].Status = "suspected"
	l.run("submit", suspected, false)
	original := l.findings()
	if len(original) != 1 || original[0].Status != "suspected" {
		t.Fatal("suspected finding not persisted")
	}
	fid := original[0].ID

	// A second test corroborates the same finding and reports another one.
	second := l.plan()
	msg := issueReply(second, "UNFINISHED COMMIT", "HIGH")
	other := issueReply(second, "Audit notification", "MEDIUM").Result.Findings[0]
	other.Evidence = []int{1}
	msg.Result.Findings = append(msg.Result.Findings, other)
	p := msg.Result.Evidence[0]
	p.Result = "Secondary sample"
	msg.Result.Evidence = append(msg.Result.Evidence, p)
	l.run("submit", msg, false)
	findings := l.findings()
	if len(findings) != 2 || findings[0].ID != fid || findings[0].Status != "confirmed" || findings[0].Severity != "HIGH" || len(findings[0].Evidence) != 2 {
		t.Fatal("deduplication lost supporting evidence")
	}
	links := l.events("FindingLink")
	if len(links) != 1 || links[0].Task != second.ID || links[0].Parent != fid {
		t.Fatal(links)
	}
	if stage := l.run("plan", nil, false).(object)["phase"]; stage != "FINDING_REMEDIATION" {
		t.Fatal(stage)
	}
	initial := l.run("assessment-report", nil, false)
	review := l.plan()
	if review.Finding != fid || review.Purpose != "analysis" {
		t.Fatal("highest risk should be first")
	}
	packet := l.run("packet", object{"task": review.ID, "worker": review.Worker}, false).(object)
	context := packet["context"].([]event)
	if len(context) != 2 || context[0].Task != first.ID || context[1].Task != second.ID || context[1].ID != findings[0].Evidence[1] {
		t.Fatal("packet must contain only the linked observations")
	}
	v := reply(review)
	v.Result.Validation = &validation{Status: "false-positive", Comparison: "Verified counterexample", Root: "Incorrect assumption", Impact: "None", Severity: "LOW", Evidence: []int{0}}
	l.run("submit", v, false)
	review = l.plan()
	if review.Finding != findings[1].ID {
		t.Fatal(review)
	}
	uncertain := reply(review)
	uncertain.Result.Outcome = "needs-validation"
	uncertain.Result.Evidence = nil
	uncertain.Result.Validation = &validation{Status: "unvalidated", Comparison: "No fresh sample", Root: "Unclear", Impact: "Pending", Severity: "MEDIUM", Evidence: []int{}}
	l.run("submit", uncertain, false)
	waiting := l.run("plan", nil, false).(object)
	if waiting["awaiting_decision"] != review.Finding || waiting["status"] != "VALIDATION_REQUIRED" {
		t.Fatal(waiting)
	}
	after := l.findings()
	if after[0].Treatment != "FALSE_POSITIVE" || after[1].Status != "confirmed" {
		t.Fatal("lost prior diagnosis")
	}
	d := decision{authorization: authorization{true, "operator"}, Finding: review.Finding, Reason: "Awaiting new sample", Status: "DEFERRED"}
	l.run("treat", d, false)
	if l.run("plan", nil, false).(object)["state"] != "closed" || !reflect.DeepEqual(initial, l.run("assessment-report", nil, false)) {
		t.Fatal("assessment must be frozen through remediation")
	}
}

func TestCancelledAnalysisAndIdempotentRetest(t *testing.T) {
	l := fresh(t)
	l.run("init", config(), false)
	l.run("submit", issueReply(l.plan(), "Incomplete transaction", "HIGH"), false)
	l.run("plan", nil, false)
	first := l.plan()
	d := decision{authorization: authorization{true, "operator"}, Task: first.ID, Worker: first.Worker, Finding: first.Finding, Reason: "Review interrupted"}
	l.run("cancel", d, false)
	if l.findings()[0].Treatment != "VALIDATION_REQUIRED" {
		t.Fatal("cancelled analysis was not preserved")
	}
	l.run("retry", d, true)
	d.Status = "OPEN"
	l.run("treat", d, false)
	analysis := l.plan()
	if analysis.ID == first.ID || analysis.Finding != first.Finding {
		t.Fatal("invalid recovery")
	}
	msg := reply(analysis)
	msg.Result.Outcome = "issue"
	msg.Result.Validation = &validation{Status: "confirmed", Comparison: "Same result", Root: "Commit failed", Impact: "Lost update", Severity: "HIGH", Evidence: []int{0}}
	l.run("submit", msg, false)
	d.Change = "fixture-v2"
	l.run("retest", d, true)
	for _, status := range []string{"APPROVAL_REQUIRED", "REMEDIATING", "FIXED"} {
		d.Status = status
		if status == "REMEDIATING" {
			l.run("treat", d, true) // the request is not a decision
			d.Ref = " " + config().Ref + " "
			l.run("treat", d, true) // permission to read is not permission to edit
			if l.findings()[0].Treatment != "APPROVAL_REQUIRED" {
				t.Fatal("an invalid approval changed the finding")
			}
			d.Ref = "approved-fixture-v2"
		}
		if status == "FIXED" {
			l.run("treat", d, true)
			d.Regression = "commit regression passed"
		}
		l.run("treat", d, false)
	}
	request := l.run("retest", d, false)
	if !reflect.DeepEqual(request, l.run("retest", d, false)) || len(l.events("RetestRequest")) != 1 {
		t.Fatal("duplicate retest")
	}
	retest := l.plan()
	if retest.Purpose != "retest" || retest.Finding != first.Finding {
		t.Fatal(retest)
	}
	failed := reply(retest)
	failed.Result.Outcome = "issue"
	failed.Result.Validation = &validation{Status: "still-vulnerable", Comparison: "Unchanged", Evidence: []int{0}}
	l.run("submit", failed, false)
	if l.findings()[0].Treatment != "REMEDIATION_PROPOSED" {
		t.Fatal("unsuccessful retest closed the finding")
	}
	for _, status := range []string{"APPROVAL_REQUIRED", "REMEDIATING"} {
		d.Status = status
		if status == "APPROVAL_REQUIRED" {
			d.Ref = "request-fixture-v3"
		} else {
			d.Ref = "approved-fixture-v2"
			l.run("treat", d, true) // a failed retest needs another decision
			d.Ref = "approved-fixture-v3"
		}
		l.run("treat", d, false)
	}
	d.Status = "FIXED"
	l.run("treat", d, true) // repeated change ID
	d.Change = "fixture-v3"
	l.run("treat", d, false)
	l.run("retest", d, false)
	if len(l.events("RetestRequest")) != 2 {
		t.Fatal("new change needs a separate retest")
	}
}

func TestRetryStopsAfterThreeAttempts(t *testing.T) {
	l := fresh(t)
	l.run("init", config(), false)
	for i := 1; i <= 3; i++ {
		assigned := l.plan()
		d := decision{authorization: authorization{true, "operator"}, Task: assigned.ID, Worker: assigned.Worker, Reason: "Missing sample"}
		l.run("fail", d, false)
		l.run("retry", d, i == 3)
	}
	if len(l.events("Retry")) != 2 || len(l.events("Task")) != 3 {
		t.Fatal("retry limit")
	}
}

func TestWorkerPolicyIsIndependentOfCaller(t *testing.T) {
	l := fresh(t)
	l.run("init", config(), false)
	task := l.plan()
	assigned := object{"task": task.ID, "worker": task.Worker}
	policy := func() map[string]string {
		return l.run("packet", assigned, false).(object)["review_policy"].(map[string]string)
	}
	want := map[string]string{
		"project_access": "read_only", "production_access": "forbidden",
		"customer_data": "synthetic_only", "credential_disclosure": "forbidden",
		"external_tests": "forbidden", "remediation": "explicit_user_approval_per_finding",
	}
	first := policy()
	if !reflect.DeepEqual(first, want) {
		t.Fatal(first)
	}
	first["production_access"] = "allowed"
	if !reflect.DeepEqual(policy(), want) {
		t.Fatal("worker changed policy")
	}
	l.run("packet", object{"task": task.ID, "worker": task.Worker, "review_policy": first}, true)
}
