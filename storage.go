package lauren

import (
	"bytes"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"time"
	"unicode"
)

// A rejected command discards the entire private working copy. Only a complete,
// validated revision is published, including the evidence and its finding links.
type refusal string

func require(ok bool, msg string) {
	if !ok {
		panic(refusal(msg))
	}
}
func check(err error)      { require(err == nil, "Verifique arquivos, permissões e espaço livre.") }
func encode(v any) []byte  { b, err := json.Marshal(v); check(err); return b }
func hash(b []byte) string { return fmt.Sprintf("%x", sha256.Sum256(b)) }
func uid() string {
	var b [16]byte
	_, err := rand.Read(b[:])
	check(err)
	return hex.EncodeToString(b[:])
}
func now() string { return time.Now().UTC().Format(time.RFC3339Nano) }

var idPattern = regexp.MustCompile("^[a-z0-9][a-z0-9._-]{0,79}$")
var sensitive = regexp.MustCompile(`(?i)-----BEGIN|://\S+@|[\w.+-]+@[\w.-]+\.\w+|\bbearer\s+\S+|(?:cookie|authorization|password|token|senha|secret|passwd|api[ _-]?key|private[ _-]?key)\s*[:=]\s*\S+|\b(gh[pousr]_|github_pat_|AKIA|sk[_-]live[_-])\S+|\beyJ[\w-]+\.[\w-]+\.[\w-]+|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b`)

func text(s string) {
	require(len(s) <= 1200 && strings.TrimSpace(s) != "" && !sensitive.MatchString(s), "Use apenas resumos minimizados, sem segredos nem dados pessoais.")
	for _, r := range s {
		require(unicode.IsPrint(r), "Caractere de controle recusado.")
	}
}
func short(s string) { text(s); require(idPattern.MatchString(s), "Identificador inválido.") }
func fields(values ...string) {
	for _, s := range values {
		text(s)
	}
}

// Reject duplicate keys, null containers and ambiguous JSON field aliases before
// accepting a message. Only the typed result is persisted, never the raw input.
func decode[T any](b []byte) T {
	var out T
	d := json.NewDecoder(bytes.NewReader(b))
	d.DisallowUnknownFields()
	require(d.Decode(&out) == nil && d.Decode(new(any)) == io.EOF, "Campos inválidos ou recurso indisponível no modo Go.")
	return out
}
func validateJSON(b []byte) {
	d := json.NewDecoder(bytes.NewReader(b))
	const invalid = "Mensagem JSON inválida."
	var walk func(int)
	walk = func(depth int) {
		require(depth <= 24, invalid)
		t, err := d.Token()
		require(err == nil, invalid)
		if depth == 0 {
			require(t == json.Delim('{'), invalid)
		}
		switch t {
		case json.Delim('{'), json.Delim('['):
			seen := map[string]bool{}
			for d.More() {
				if t == json.Delim('{') {
					key, err := d.Token()
					k, ok := key.(string)
					require(err == nil && ok && !seen[k] && strings.ToLower(k) == k, invalid)
					seen[k] = true
				}
				walk(depth + 1)
			}
			_, err = d.Token()
			require(err == nil, invalid)
		case nil:
			require(false, invalid)
		default:
			if s, ok := t.(string); ok {
				text(s)
			}
		}
	}
	walk(0)
	_, err := d.Token()
	require(err == io.EOF, invalid)
}

type envelope struct {
	Digest string          `json:"sha256"`
	Data   json.RawMessage `json:"data"`
}

// The on-disk version changes only when the checkpoint format changes.
const stateVersion = "1.1.0"
const maxStore = 64 << 20

// Only explicit validation failures are safe to report to the operator.
func recoverRefusal(result *any, err *error) {
	if v := recover(); v != nil {
		r, ok := v.(refusal)
		if !ok {
			panic(v)
		}
		*result = nil
		*err = fmt.Errorf("%s", r)
	}
}

func transact(op, project, state, id string, raw []byte) (any, error) {
	return withState(op, project, state, id, raw, func(a *audit, dir string) any {
		return a.execute(dir, op, raw)
	})
}

// A supervised command and a local automatic step share the same lock, transaction and checkpoint.
func withState(op, project, state, id string, raw []byte, execute func(*audit, string) any) (result any, err error) {
	defer recoverRefusal(&result, &err)
	require(project != "" && state != "", "Informe --project, --state e --audit.")
	short(id)
	validateJSON(raw)
	if op == "init" {
		decode[setup](raw).authorize()
	}
	project = canonical(project)
	state = statePath(project, state)
	if op == "init" {
		if e := makeState(state); e != nil && !os.IsExist(e) {
			check(e)
		}
	}
	state = canonical(state)
	dir, e := os.Open(state)
	check(e)
	defer dir.Close()
	unlock := lockState(dir)
	defer unlock()
	entries, e := dir.ReadDir(-1)
	check(e)
	for _, entry := range entries {
		require(!strings.HasSuffix(strings.ToLower(entry.Name()), ".sqlite3"), "Use um diretório separado do estado SQLite.")
	}
	key := hash([]byte(project + "\x00" + id))
	file := filepath.Join(state, key+".lauren.json")
	a := &audit{ID: id, Key: key, State: "open", Phase: "ASSESSMENT", Version: stateVersion}
	info, e := os.Lstat(file)
	if op == "init" {
		require(os.IsNotExist(e), "Auditoria já existe ou está indisponível.")
	} else {
		check(e)
		require(info.Size() <= maxStore, "Estado fora do limite.")
		body := readState(file, info)
		env := decode[envelope](body)
		require(hash(env.Data) == env.Digest, "Integridade do estado inválida.")
		a = decode[*audit](env.Data)
		require(a != nil && a.Key == key && a.ID == id && a.Version == stateVersion, "Projeto, auditoria ou versão incompatível.")
	}
	before := len(a.History)
	result = execute(a, project)
	if len(a.History) == before {
		return result, nil
	}
	body := encode(a)
	b := encode(envelope{hash(body), body})
	require(len(b) <= maxStore, "Limite de armazenamento atingido.")
	tmp, e := pendingFile(state)
	check(e)
	defer os.Remove(tmp.Name())
	defer tmp.Close()
	_, e = tmp.Write(b)
	check(e)
	check(tmp.Sync())
	check(tmp.Close())
	publishState(dir, tmp.Name(), file)
	return result, nil
}
