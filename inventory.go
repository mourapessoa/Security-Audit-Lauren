package lauren

import (
	"go/parser"
	"go/token"
	"io"
	"io/fs"
	"os"
	"os/exec"
	"path"
	"regexp"
	"slices"
	"strings"
	"syscall"
)

type authorization struct {
	Authorized bool   `json:"authorized"`
	Ref        string `json:"authorization_ref"`
}

func (p authorization) authorize() {
	require(p.Authorized, "Falta autorização explícita.")
	text(p.Ref)
}

type asset struct {
	Key        string   `json:"key"`
	Kind       string   `json:"kind"`
	Identity   string   `json:"identity,omitempty"`
	Source     string   `json:"source"`
	Confidence string   `json:"confidence"`
	Tenant     string   `json:"tenant,omitempty"`
	Priority   int      `json:"priority,omitempty"`
	Depends    []string `json:"depends_on,omitempty"`
	Checks     []string `json:"checks"`
	Files      []string `json:"files"`
	Depth      string   `json:"depth,omitempty"`
	Approval   bool     `json:"approval_required,omitempty"`
}
type limits struct {
	Cycles    int `json:"cycles"`
	Tokens    int `json:"token_budget"`
	PerWorker int `json:"per_worker"`
	Parallel  int `json:"parallel"`
}
type setup struct {
	authorization
	Goal         string  `json:"goal"`
	Architecture string  `json:"architecture"`
	Assets       []asset `json:"assets"`
	Policy       string  `json:"policy,omitempty"`
	Inspect      bool    `json:"read_metadata,omitempty"`
	Limits       limits  `json:"limits"`
}

func (b *limits) normalize() {
	if b.Cycles == 0 {
		b.Cycles = 120
	}
	if b.Tokens == 0 {
		b.Tokens = 144000
	}
	if b.PerWorker == 0 {
		b.PerWorker = 60
	}
	if b.Parallel == 0 {
		b.Parallel = 1
	}
	require(b.Cycles > 0 && b.Cycles <= 50000 && b.Tokens >= rules.Cost && b.Tokens <= 60000000 && b.PerWorker > 0 && b.PerWorker <= 50000 && b.Parallel == 1, "Limites inválidos. O modo Go é sequencial.")
}

func validFile(file string, goOnly bool) {
	require(fs.ValidPath(file) && file != "." && !strings.ContainsAny(file, `\:?*[]`), "Use caminho relativo explícito.")
	for _, p := range strings.Split(file, "/") {
		require(!strings.HasPrefix(p, "-") && !strings.HasPrefix(p, "."), "Arquivo fora do escopo.")
	}
	require(!goOnly || language(file) == "go", "A política go-only aceita apenas fontes e manifestos Go.")
}

func (s *setup) validate() {
	s.authorize()
	fields(s.Goal, s.Architecture)
	require(s.Policy == "" || s.Policy == "auto" || s.Policy == "go-only", "Política desconhecida.")
	if s.Policy == "" {
		s.Policy = "auto"
	}
	s.Limits.normalize()
	require(len(s.Assets) > 0 && len(s.Assets) <= 128, "Informe de 1 a 128 ativos.")
	seen := map[string]bool{}
	identities := map[string]bool{}
	edges := map[string][]string{}
	total := 0
	for i := range s.Assets {
		a := &s.Assets[i]
		short(a.Key)
		text(a.Source)
		require(!a.Approval || !s.Inspect, "Desative read_metadata se o ativo requer aprovação individual.")
		if a.Identity == "" {
			a.Identity = a.Key
		}
		if a.Tenant == "" {
			a.Tenant = "default"
		}
		short(a.Tenant)
		if a.Priority == 0 {
			a.Priority = 3
		}
		if a.Depth == "" {
			a.Depth = "DEEP"
		}
		identity := a.Kind + "\x00" + a.Identity
		require(!seen[a.Key] && !identities[identity] && len(a.Files) <= 64, "Ativo repetido ou muitos arquivos.")
		seen[a.Key] = true
		identities[identity] = true
		require(a.Priority >= 1 && a.Priority <= 5 && len(rules.Facets[a.Depth]) != 0 &&
			(a.Confidence == "observed" || a.Confidence == "hypothesis"), "Confira prioridade, profundidade e confiança.")
		edges[a.Key] = a.Depends
		slices.Sort(a.Files)
		a.Files = slices.Compact(a.Files)
		for _, f := range a.Files {
			validFile(f, s.Policy == "go-only")
		}
		a.Checks = expand(a.Kind, a.Checks)
		total += len(a.Checks)
		require(total <= 2000, "Divida o escopo em até 2000 itens por auditoria.")
	}
	// Only operator-declared ordering dependencies, never inferred service connections.
	todo := map[string]bool{}
	done := map[string]bool{}
	var visit func(string)
	visit = func(k string) {
		require(seen[k] && !todo[k], "Dependência cíclica ou fora do escopo.")
		if done[k] {
			return
		}
		todo[k] = true
		for _, dep := range edges[k] {
			visit(dep)
		}
		todo[k] = false
		done[k] = true
	}
	for k := range edges {
		visit(k)
	}
}

type metadata struct {
	File      string `json:"file"`
	Language  string `json:"language"`
	SHA256    string `json:"sha256"`
	GoVersion string `json:"go_version,omitempty"`
	Imports   int    `json:"imports,omitempty"`
	Requires  int    `json:"requires,omitempty"`
}

var goLine = regexp.MustCompile(`(?m)^[ \t]*go[ \t]+([0-9]+\.[0-9]+(?:\.[0-9]+)?)\b`)

// Metadata is opt-in, bounded and separate from control conclusions. No walking,
// module resolution, execution of project code, uploads or persistence of source.
func inspect(dir string, s setup) []metadata {
	if !s.Inspect {
		return nil
	}
	root, e := os.OpenRoot(dir)
	check(e)
	defer root.Close()
	var results []metadata
	seen := map[string]bool{}
	budget := int64(16 << 20)
	for _, asset := range s.Assets {
		for _, name := range asset.Files {
			if seen[name] {
				continue
			}
			seen[name] = true
			lang := language(name)
			require(lang != "", "Tipo sem adaptador de metadados.")
			part := ""
			for _, seg := range strings.Split(name, "/") {
				part = path.Join(part, seg)
				st, err := root.Lstat(part)
				check(err)
				require(st.Mode()&os.ModeSymlink == 0, "Link simbólico recusado.")
			}
			f, e := root.OpenFile(name, os.O_RDONLY|syscall.O_NONBLOCK|syscall.O_NOFOLLOW, 0)
			check(e)
			b := readFile(f, budget)
			budget -= int64(len(b))
			m := metadata{File: name, Language: lang, SHA256: hash(b)}
			if strings.HasSuffix(name, ".go") {
				parsed, err := parser.ParseFile(token.NewFileSet(), "", b, parser.ImportsOnly|parser.SkipObjectResolution)
				require(err == nil, "Cabeçalho Go inválido. Não foi possível caracterizar as importações.")
				m.Imports = len(parsed.Imports)
			}
			if path.Base(name) == "go.mod" || path.Base(name) == "go.work" {
				if match := goLine.FindSubmatch(b); len(match) > 0 {
					m.GoVersion = string(match[1])
				}
				if path.Base(name) == "go.mod" {
					m.Requires = countRequires(string(b))
				}
			}
			results = append(results, m)
		}
	}
	return results
}

func countRequires(body string) int {
	block := false
	count := 0
	for _, line := range strings.Split(body, "\n") {
		line, _, _ = strings.Cut(line, "//")
		words := strings.Fields(line)
		if len(words) == 0 {
			continue
		}
		if words[0] == ")" {
			block = false
			continue
		}
		if !block {
			if words[0] != "require" {
				continue
			}
			words = words[1:]
			if len(words) == 1 && words[0] == "(" {
				block = true
				continue
			}
		}
		if len(words) == 2 && strings.HasPrefix(words[1], "v") {
			count++
		}
	}
	return count
}
func readFile(f *os.File, budget int64) []byte {
	defer f.Close()
	st, e := f.Stat()
	check(e)
	limit := min(budget, int64(2<<20))
	require(st.Mode().IsRegular() && st.Sys().(*syscall.Stat_t).Nlink == 1 && st.Size() <= limit, "Arquivo irregular ou fora do limite.")
	b, e := io.ReadAll(io.LimitReader(f, limit+1))
	check(e)
	require(int64(len(b)) == st.Size(), "O arquivo mudou durante a leitura.")
	return b
}

// Locate installed tools without executing them or reporting private PATH entries.
func runtimeInfo(files []string) object {
	langs := profiles(files)
	unknown := []string{}
	for _, file := range files {
		if language(file) == "" {
			unknown = append(unknown, file)
		}
	}
	for name, entry := range langs {
		a := rules.Languages[name]
		_, err := exec.LookPath(a.Tool)
		entry["tool"] = a.Tool
		entry["on_path"] = err == nil
	}
	return object{"runtime": "go", "languages": langs, "unclassified": unknown, "external_execution": false}
}
