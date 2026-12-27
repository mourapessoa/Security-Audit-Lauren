package lauren

import (
	"testing"
)

func progressMessage(t *task, required, started, finished bool) response {
	msg := reply(t)
	msg.Result.Outcome = "needs-validation"
	index := 0
	msg.Result.Completion = &completion{Steps: []step{{
		File: "a.go", Topic: "go.transaction", Observed: "Commit observation", Evidence: &index,
		Progress: map[string]bool{"required": required, "started": started, "finished": finished},
	}}}
	return msg
}

func TestCompletionFromProgress(t *testing.T) {
	for _, tc := range []struct {
		status                                   string
		required, started, finished, opensReview bool
	}{
		{"not-applicable", false, false, false, false},
		{"complete", true, true, true, false},
		{"partial", true, true, false, true},
		{"missing", true, false, false, true},
	} {
		t.Run(tc.status, func(t *testing.T) {
			l := fresh(t)
			l.run("init", config(), false)
			task := l.plan()
			msg := progressMessage(task, tc.required, tc.started, tc.finished)
			l.run("submit", msg, false)
			records := l.events("Completion")
			if len(records) != 1 || records[0].Data["state"] != tc.status || records[0].Data["limit"] != float64(10) {
				t.Fatal(records)
			}
			rows := l.run("checklist", nil, false).(object)["tests"].([]*test)
			if tc.opensReview {
				if len(rows) != 2 || rows[1].Review == nil || rows[1].Review.Origin != task.Test || rows[1].Review.Round != 1 {
					t.Fatal("missing linked follow-up")
				}
			} else if len(rows) != 1 {
				t.Fatal("unexpected follow-up")
			}
		})
	}
}

func TestIncompleteProgressRejectedAtomically(t *testing.T) {
	l := fresh(t)
	l.run("init", config(), false)
	assigned := l.plan()
	bad := progressMessage(assigned, true, false, true)
	l.run("submit", bad, true)
	p := bad.Result.Completion.Steps[0].Progress
	delete(p, "started")
	p["extra"] = true
	l.run("submit", bad, true)
	if len(l.events("Completion")) != 0 || len(l.events("Evidence")) != 0 || len(l.events("Test")) != 1 {
		t.Fatal("partial progress accepted")
	}
}

func TestReviewStoppingDecisions(t *testing.T) {
	for _, tc := range []struct {
		outcome string
		rounds  int
		refine  bool
	}{
		{"approved", 5, true},
		{"needs-validation", 10, true},
		{"blocked", 1, false},
		{"issue", 1, true},
	} {
		t.Run(tc.outcome, func(t *testing.T) {
			l := fresh(t)
			l.run("init", config(), false)
			l.run("submit", progressMessage(l.plan(), true, true, false), false)
			for i := 1; i <= tc.rounds; i++ {
				task := l.plan()
				msg := reply(task)
				msg.Result.Outcome = tc.outcome
				if tc.outcome == "issue" {
					msg = issueReply(task, "Premature success", "MEDIUM")
				}
				if tc.outcome == "blocked" {
					msg.Result.Evidence = nil
				}
				l.run("submit", msg, false)
				if i < tc.rounds && len(l.events("ReviewEnd")) != 0 {
					t.Fatal("review stopped early")
				}
			}
			events := l.events("ReviewEnd")
			if len(events) != 1 || events[0].Data["rounds"] != float64(tc.rounds) || events[0].Data["refinement"] != tc.refine {
				t.Fatal(events)
			}
			rows := l.run("checklist", nil, false).(object)["tests"].([]*test)
			n := 1 + tc.rounds
			if tc.refine {
				n++
				if len(rows) != n || rows[n-1].Review.Phase != "refinement" || rows[n-1].Title != rules.Topics["go"]["go.transaction"].Refine {
					t.Fatal("wrong follow-up")
				}
				l.run("submit", reply(l.plan()), false)
			}
			if len(rows) != n || len(l.events("Test")) != n {
				t.Fatal("unexpected additional checks")
			}
			if (len(l.findings()) == 1) != (tc.outcome == "issue") {
				t.Fatal("incorrect diagnosis")
			}
		})
	}
}

func TestSharedReviewDoesNotDuplicateRefinement(t *testing.T) {
	l := fresh(t)
	s := config()
	s.Assets[0].Checks = []string{"code.validation", "code.process"}
	l.run("init", s, false)
	for range 2 {
		l.run("submit", progressMessage(l.plan(), true, true, false), false)
	}
	// Both controls observed the same partial step. Stopping the two reviews on
	// the same verified condition must not create two refinements or findings.
	for range 2 {
		l.run("submit", issueReply(l.plan(), "Commit outcome", "HIGH"), false)
	}
	rows := l.run("checklist", nil, false).(object)["tests"].([]*test)
	if len(rows) != 5 || rows[4].Review.Phase != "refinement" || len(l.findings()) != 1 {
		t.Fatal("repeated finding or extra checklist item")
	}
	l.run("submit", reply(l.plan()), false)
	if p := l.run("plan", nil, false).(object)["phase"]; p != "FINDING_REMEDIATION" {
		t.Fatal(p)
	}
}
