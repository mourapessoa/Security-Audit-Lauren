package lauren

import (
	"fmt"
	"slices"
	"strings"
)

// Planner inputs are fixed control IDs. Repository text cannot introduce tasks.
type selection struct {
	Checks  []string          `json:"checks"`
	Reasons map[string]string `json:"reasons"`
}

func (d discovery) selectChecks(depth string) selection {
	s := selection{Reasons: map[string]string{}}
	include := func(why, checks string) {
		for _, id := range strings.Fields(checks) {
			if s.Reasons[id] == "" {
				s.Checks = append(s.Checks, id)
				s.Reasons[id] = why
			}
		}
	}
	include("Escopo local autorizado", "code.snapshot code.disclosure")
	if d.Modules > 0 {
		include("Manifestos de projeto", "dependencies.integrity dependencies.versions")
	}
	if d.Manifests > 0 {
		include("Manifesto Go ou JSON", "dependencies.manifests")
	}
	if d.LockExpected > 0 {
		include("Manifesto com regra de resolução", "dependencies.locks")
	}
	if d.GoFiles > 0 {
		include("Fontes Go", "code.goheaders")
	}
	if len(d.Languages) > 0 {
		include("Arquivos de desenvolvimento", "code.tests code.validation")
	}
	has := func(names ...string) bool {
		return slices.ContainsFunc(names, func(n string) bool { return d.Signals[n] > 0 || slices.Contains(d.Frameworks, n) })
	}
	if has("api", "Gin", "Express", "NestJS", "Fastify", "Next.js", "Chi", "Echo", "Fiber", "graphql",
		"Spring", "Ktor", "Quarkus", "Django", "FastAPI", "Flask", "Laravel", "Symfony", "Actix Web", "Axum", "Rocket") {
		include("Indício de interface HTTP ou GraphQL", "api.auth api.object api.payload")
	}
	if has("auth") {
		include("Identidade ou sessão", "auth.access auth.session")
	}
	if has("payments") {
		include("Fluxo de pagamentos", "business.payment business.price transaction.idempotency")
	}
	if has("database", "GORM", "Supabase", "SQLAlchemy") {
		include("Persistência", "data.access data.tenant")
	}
	if has("ai", "OpenAI SDK") {
		include("Aplicação com IA", "ai.agency ai.context")
	}
	if has("container") {
		include("Definição de contêiner", "infra.container")
	}
	if has("cloud") {
		include("Infraestrutura declarativa", "cloud.orchestration")
	}
	if has("graphql") {
		include("Schema GraphQL", "api.graphql")
	}
	if has("webhooks") {
		include("Integração por evento", "api.webhook")
	}
	if has("events") {
		include("Processamento assíncrono", "events.duplicate concurrency.race")
	}
	if has("mobile", "Android") {
		include("Projeto móvel", "mobile.storage mobile.permissions")
	}
	if has("React", "Next.js") {
		include("Frontend", "frontend.trust frontend.storage")
	}
	if depth != "STANDARD" {
		include("Revisão de entrega", "code.owners code.ci")
		if s.Reasons["api.auth"] != "" {
			include("Interface de aplicação", "api.tenant api.function api.rate")
		}
		if has("auth") {
			include("Gestão de acesso", "auth.mfa auth.recovery")
		}
		if has("ai", "OpenAI SDK") {
			include("Integrações de IA", "ai.output ai.rag")
		}
		if has("payments", "events") {
			include("Operações com estado compartilhado", "concurrency.race transaction.saga")
		}
	}
	if depth == "EXPERT" {
		if s.Reasons["api.auth"] != "" {
			include("Propagação entre camadas", "api.context api.integration privacy.exposure")
		}
		if has("events") {
			include("Dependências entre serviços", "microservices.identity events.policy resilience.retry")
		}
		if d.Modules > 0 {
			include("Ciclo de vida da entrega", "dependencies.usage secrets.production")
		}
	}
	return s
}

type observation struct {
	Summary   string
	Confirmed bool
	Next      string
}

func (d discovery) observations() map[string]observation {
	s := d.Signals
	inspected := map[string]observation{
		"code.snapshot": {fmt.Sprintf("%d arquivos, %d leituras de conteúdo, %d erros, %d exclusões, limite atingido=%t.", d.Files, d.Read, d.Unreadable, d.Excluded, d.Limited),
			d.Files > 0 && (len(d.Languages) > 0 || d.Modules > 0 || len(s) > 0) && d.Unreadable == 0 && !d.Limited, "Revisar os limites e as exclusões antes de ampliar a conclusão."},
		"code.tests":             {fmt.Sprintf("%d arquivos de teste não vazios reconhecidos.", s["tests"]), s["tests"] > 0, "Conferir os resultados dos testes do projeto em ambiente aprovado."},
		"code.owners":            {fmt.Sprintf("%d arquivos CODEOWNERS não vazios em locais previstos.", s["owners"]), s["owners"] > 0, "Confirmar responsáveis e regras de aprovação."},
		"code.ci":                {fmt.Sprintf("%d definições locais de CI não vazias.", s["ci"]), s["ci"] > 0, "Solicitar histórico do pipeline e revisão de permissões."},
		"code.disclosure":        {fmt.Sprintf("%d documentos SECURITY.md não vazios em locais previstos.", s["policy"]), s["policy"] > 0, "Confirmar canal de contato e processo de resposta."},
		"code.goheaders":         {fmt.Sprintf("%d de %d cabeçalhos Go processados.", d.Parsed, d.GoFiles), d.Parsed == d.GoFiles, "Verificar a compilação e os testes no ambiente de desenvolvimento."},
		"dependencies.manifests": {fmt.Sprintf("%d de %d manifestos lidos com estrutura mínima.", d.Manifests-d.Invalid, d.Manifests), d.Invalid == 0 && d.Unreadable == 0, "Revisar o formato e as versões declaradas."},
		"dependencies.locks":     {fmt.Sprintf("%d de %d manifestos com arquivo de resolução não vazio na mesma pasta.", d.LockFound, d.LockExpected), d.LockFound == d.LockExpected && d.Unreadable == 0, "Confirmar a política de workspace, origem e integridade das dependências."},
	}
	if d.Limited || d.Unreadable > 0 {
		for id, obs := range inspected {
			obs.Confirmed = false
			obs.Next = "Amostra incompleta. " + obs.Next
			inspected[id] = obs
		}
	}
	return inspected
}

// Each local Worker returns a bounded observation. A routing signal cannot
// establish a vulnerability, a working control or an operational assurance.
func localResponse(t *task, reason string, observations map[string]observation, fingerprint string) response {
	c := rules.Controls[t.Check]
	observation, automatic := observations[t.Check]
	r := result{Outcome: "needs-validation", Confidence: "medium", Limitation: "Somente evidência estática local. Sem execução ou validação de produção."}
	if automatic {
		r.Summary = observation.Summary
		r.Recommendation = observation.Next
		if observation.Confirmed {
			r.Outcome = "approved"
			r.Confidence = "high"
			r.Review = map[string]string{}
			facets := map[string]string{
				"condition": c.Expected, "variations": c.Description, "boundaries": r.Limitation,
				"dependencies": "Apenas o recorte do inventário local.", "combined_impact": "Sem inferência de impacto combinado."}
			for _, name := range t.Review {
				r.Review[name] = facets[name]
			}
		}
		r.Evidence = []proof{{Kind: "metadata", Artifact: "snapshot:" + fingerprint, Description: c.Title, Result: r.Summary, Tool: "local-project", Confidence: r.Confidence, Validation: "verified"}}
	} else {
		r.Summary = reason + ". Requer revisão de evidência específica."
		r.Recommendation = c.Description
		r.Limitation = "A seleção indica aplicabilidade provável. O material agregado não permite atestar este controle."
	}
	return response{Contract: rules.Contract, Task: t.ID, Worker: t.Worker, Result: r}
}
