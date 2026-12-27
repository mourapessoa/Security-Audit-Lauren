package lauren

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"go/parser"
	"go/token"
	"io"
	"io/fs"
	"os"
	"path"
	"slices"
	"strconv"
	"strings"
	"syscall"
)

// This summary is the only discovery material persisted. No source text,
// credentials, private dependency names, URLs or raw paths enter the journal.
type discovery struct {
	Files        int            `json:"files"`
	Excluded     int            `json:"excluded_entries"`
	Unreadable   int            `json:"unreadable"`
	Limited      bool           `json:"limited"`
	Languages    map[string]int `json:"languages"`
	Frameworks   []string       `json:"frameworks"`
	Signals      map[string]int `json:"signals"`
	Modules      int            `json:"modules"`
	Manifests    int            `json:"checked_manifests"`
	Invalid      int            `json:"invalid_manifests"`
	LockExpected int            `json:"expected_locks"`
	LockFound    int            `json:"locks_found"`
	GoFiles      int            `json:"go_files"`
	Parsed       int            `json:"parsed_headers"`
	Read         int            `json:"read_files"`
	Digest       string         `json:"snapshot"`
}

const maxEntries = 25000
const readBudget = 32 << 20

var lockNames = map[string][]string{
	"go.mod":         {"go.sum"},
	"package.json":   {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb", "npm-shrinkwrap.json"},
	"composer.json":  {"composer.lock"},
	"Cargo.toml":     {"Cargo.lock"},
	"pyproject.toml": {"poetry.lock", "uv.lock", "pdm.lock"},
}

var goFrameworks = map[string]string{
	"github.com/gin-gonic/gin": "Gin", "github.com/go-chi/chi": "Chi",
	"github.com/labstack/echo": "Echo", "github.com/gofiber/fiber": "Fiber",
	"gorm.io/gorm": "GORM",
}
var jsFrameworks = map[string]string{
	"next": "Next.js", "react": "React", "express": "Express", "fastify": "Fastify",
	"@supabase/supabase-js": "Supabase", "@nestjs/core": "NestJS", "openai": "OpenAI SDK",
}

// These hints are used for routing only. A mention in a build file is
// insufficient to establish a deployed framework or a working control.
var stackHints = map[string]map[string]string{
	"python": {"django": "Django", "fastapi": "FastAPI", "flask": "Flask", "sqlalchemy": "SQLAlchemy", "openai": "OpenAI SDK"},
	"jvm":    {"org.springframework": "Spring", "io.ktor": "Ktor", "io.quarkus": "Quarkus", "com.android.": "Android"},
	"php":    {"laravel/framework": "Laravel", "symfony/framework-bundle": "Symfony"},
	"rust":   {"actix-web": "Actix Web", "axum": "Axum", "rocket": "Rocket"},
}
var manifestFamily = map[string]string{
	"Cargo.toml": "rust", "requirements.txt": "python", "pyproject.toml": "python", "composer.json": "php",
	"pom.xml": "jvm", "build.gradle": "jvm", "build.gradle.kts": "jvm",
}

func (d *discovery) inspectHeader(b []byte) {
	header, err := parser.ParseFile(token.NewFileSet(), "", b, parser.ImportsOnly|parser.SkipObjectResolution)
	if err != nil {
		return
	}
	d.Parsed++
	for _, imp := range header.Imports {
		name, _ := strconv.Unquote(imp.Path.Value)
		switch name {
		case "net/http":
			d.Signals["api"]++
		case "database/sql":
			d.Signals["database"]++
		}
	}
}

func privateEntry(file string) bool {
	name := strings.ToLower(path.Base(file))
	return (strings.HasPrefix(name, ".") && file != ".github" && file != ".gitlab-ci.yml") ||
		among(name, "node_modules vendor target dist build out coverage venv __pycache__") ||
		among(path.Ext(name), ".pem .key .pfx .p12 .jks .crt .log .db .sqlite .sqlite3 .keystore") ||
		among(name, "credentials.json id_rsa id_ed25519 secrets.json")
}

func (d *discovery) framework(name string) {
	if !slices.Contains(d.Frameworks, name) {
		d.Frameworks = append(d.Frameworks, name)
	}
}

func (d *discovery) inspectManifest(name string, b []byte) bool {
	d.Manifests++
	if name == "go.mod" {
		valid := false
		for _, line := range strings.Split(string(b), "\n") {
			fields := strings.Fields(line)
			if len(fields) < 2 {
				continue
			}
			if fields[0] == "module" && fields[1] != "//" {
				valid = true
			}
			if fields[0] == "require" {
				fields = fields[1:]
			}
			for dep, title := range goFrameworks {
				if fields[0] == dep || strings.HasPrefix(fields[0], dep+"/") {
					d.framework(title)
				}
			}
		}
		if !valid {
			d.Invalid++
		}
		return countRequires(string(b)) > 0
	}
	var manifest map[string]json.RawMessage
	if json.Unmarshal(b, &manifest) != nil || manifest == nil {
		d.Invalid++
		return false
	}
	if name == "package.json" {
		for _, key := range []string{"dependencies", "devDependencies"} {
			var deps map[string]json.RawMessage
			if raw, ok := manifest[key]; ok && json.Unmarshal(raw, &deps) != nil {
				d.Invalid++
				return false
			}
			for dep, label := range jsFrameworks {
				if _, ok := deps[dep]; ok {
					d.framework(label)
				}
			}
		}
	}
	return true
}

// Only these explicitly bounded formats need file bodies. Everything else
// contributes names and metadata to routing, never executable instructions.
func readLocal(root *os.Root, name string, info fs.FileInfo, remaining int64) ([]byte, bool) {
	if info.Size() > min(remaining, 2<<20) {
		return nil, false
	}
	f, err := root.OpenFile(name, os.O_RDONLY|syscall.O_NONBLOCK|syscall.O_NOFOLLOW, 0)
	if err != nil {
		return nil, false
	}
	defer f.Close()
	st, err := f.Stat()
	if err != nil || !os.SameFile(st, info) || !st.Mode().IsRegular() || st.Sys().(*syscall.Stat_t).Nlink != 1 {
		return nil, false
	}
	b, err := io.ReadAll(io.LimitReader(f, info.Size()+1))
	return b, err == nil && int64(len(b)) == info.Size()
}

func (d *discovery) signalsFor(file string, nonempty bool) {
	name := path.Base(file)
	lower := strings.ToLower(file)
	ext := path.Ext(lower)
	if lang := language(file); lang != "" {
		d.Languages[lang]++
	}
	if nonempty {
		if file == "CODEOWNERS" || file == "docs/CODEOWNERS" || file == ".github/CODEOWNERS" {
			d.Signals["owners"]++
		}
		if file == "SECURITY.md" || file == "docs/SECURITY.md" || file == ".github/SECURITY.md" {
			d.Signals["policy"]++
		}
		if file == ".gitlab-ci.yml" || file == "Jenkinsfile" || (path.Dir(file) == ".github/workflows" && among(ext, ".yaml .yml")) {
			d.Signals["ci"]++
		}
		stem := strings.TrimSuffix(name, path.Ext(name))
		if language(file) != "" && (strings.HasSuffix(stem, "_test") || strings.HasPrefix(stem, "test_") || strings.HasSuffix(stem, ".test") || strings.HasSuffix(stem, ".spec") || strings.HasSuffix(stem, "Test") || strings.Contains("/"+lower, "/tests/")) {
			d.Signals["tests"]++
		}
	}
	if name == "Dockerfile" || strings.HasPrefix(name, "Dockerfile.") || name == "Containerfile" {
		d.Signals["container"]++
	}
	if ext == ".tf" || strings.Contains(lower, "k8s/") || strings.Contains(lower, "kubernetes/") {
		d.Signals["cloud"]++
	}
	if ext == ".sql" || strings.Contains(lower, "migration") {
		d.Signals["database"]++
	}
	if among(ext, ".graphql .gql") {
		d.Signals["graphql"]++
	}
	if among(name, "pom.xml build.gradle build.gradle.kts requirements.txt") || lockNames[name] != nil {
		d.Modules++
	}
	for _, word := range strings.FieldsFunc(lower, func(r rune) bool { return r < 'a' || r > 'z' }) {
		switch word {
		case "auth", "login", "session", "oauth", "jwt":
			d.Signals["auth"]++
		case "api", "http", "routes", "handlers", "router", "openapi", "controllers":
			d.Signals["api"]++
		case "pay", "payment", "payments", "checkout", "billing", "refund":
			d.Signals["payments"]++
		case "agent", "agents", "llm", "rag", "ai", "chatbot":
			d.Signals["ai"]++
		case "webhook", "webhooks":
			d.Signals["webhooks"]++
		case "worker", "workers", "queue", "consumer", "events":
			d.Signals["events"]++
		case "android", "mobile":
			d.Signals["mobile"]++
		}
	}
}

func discover(dir string, limit int) discovery {
	root, err := os.OpenRoot(dir)
	check(err)
	defer root.Close()
	return survey(root, limit, fs.WalkDir)
}

func survey(root *os.Root, limit int, walk func(fs.FS, string, fs.WalkDirFunc) error) discovery {
	d := discovery{Languages: map[string]int{}, Signals: map[string]int{}, Frameworks: []string{}}
	expected := map[string][]string{}
	nonempty := map[string]bool{}
	digest := sha256.New()
	remaining := int64(readBudget)
	entries := 0
	err := walk(root.FS(), ".", func(file string, ent fs.DirEntry, err error) error {
		entries++
		if entries > limit {
			d.Limited = true
			return fs.SkipAll
		}
		if err != nil {
			d.Unreadable++
			return nil
		}
		if file == "." {
			return nil
		}
		if privateEntry(file) || ent.Type()&os.ModeSymlink != 0 {
			d.Excluded++
			if ent.IsDir() {
				return fs.SkipDir
			}
			return nil
		}
		if ent.IsDir() {
			return nil
		}
		info, err := ent.Info()
		if err != nil {
			d.Unreadable++
			return nil
		}
		if !info.Mode().IsRegular() || info.Sys().(*syscall.Stat_t).Nlink != 1 {
			d.Excluded++
			return nil
		}
		d.Files++
		fmt.Fprintf(digest, "%q %d %d\n", file, info.Size(), info.ModTime().UnixNano())
		name := path.Base(file)
		nonempty[file] = info.Size() > 0
		d.signalsFor(file, nonempty[file])
		needsLock := lockNames[name] != nil
		goFile := path.Ext(file) == ".go"
		if goFile {
			d.GoFiles++
		}
		family := manifestFamily[name]
		if goFile || family != "" || among(name, "package.json go.mod") {
			b, ok := readLocal(root, file, info, remaining)
			if !ok {
				d.Unreadable++
				return nil
			}
			d.Read++
			remaining -= int64(len(b))
			digest.Write([]byte(hash(b)))
			if goFile {
				d.inspectHeader(b)
			} else {
				if family != "" {
					lower := strings.ToLower(string(b))
					for token, title := range stackHints[family] {
						if strings.Contains(lower, token) {
							d.framework(title)
						}
					}
				}
				if among(name, "go.mod package.json composer.json") {
					needsLock = d.inspectManifest(name, b)
				}
			}
		}
		if needsLock {
			expected[file] = lockNames[name]
		}
		return nil
	})
	check(err)
	d.LockExpected = len(expected)
	for file, candidates := range expected {
		if slices.ContainsFunc(candidates, func(name string) bool { return nonempty[path.Join(path.Dir(file), name)] }) {
			d.LockFound++
		}
	}
	slices.Sort(d.Frameworks)
	d.Digest = fmt.Sprintf("%x", digest.Sum(nil))
	return d
}
