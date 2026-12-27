//go:build !windows

package lauren

import (
	"io"
	"os"
	"path/filepath"
	"strings"
	"syscall"
)

const readFlags = os.O_RDONLY | syscall.O_NONBLOCK | syscall.O_NOFOLLOW

func unlinked(info os.FileInfo) bool {
	return info.Mode()&os.ModeSymlink == 0
}

func singleFile(_ *os.File, info os.FileInfo) bool {
	return info.Mode().IsRegular() && info.Sys().(*syscall.Stat_t).Nlink == 1
}

func inventoryFile(_ *os.Root, _ string, info os.FileInfo) bool {
	return singleFile(nil, info)
}

func canonical(dir string) string {
	p, e := filepath.Abs(dir)
	check(e)
	real, e := filepath.EvalSymlinks(p)
	check(e)
	require(p == real, "Caminho com link simbólico.")
	info, e := os.Stat(p)
	check(e)
	require(info.IsDir(), "Diretório inválido.")
	return p
}

func own(info os.FileInfo, mode os.FileMode) {
	stat, ok := info.Sys().(*syscall.Stat_t)
	require(ok && int(stat.Uid) == os.Geteuid() && info.Mode().Perm() == mode &&
		((mode == 0700 && info.IsDir()) || (mode == 0600 && info.Mode().IsRegular() && stat.Nlink == 1)),
		"Use um diretório privado 0700 e arquivos regulares 0600.")
}

func statePath(project, state string) string {
	state, e := filepath.Abs(state)
	check(e)
	require(state != project && !strings.HasPrefix(state, project+string(filepath.Separator)) && project != "/", "Guarde o estado fora do projeto.")
	canonical(filepath.Dir(state))
	return state
}

func makeState(state string) error { return os.Mkdir(state, 0700) }

func lockState(dir *os.File) func() {
	st, e := dir.Stat()
	check(e)
	own(st, 0700)
	// Serialize on the directory inode. Closing dir releases the lock.
	require(syscall.Flock(int(dir.Fd()), syscall.LOCK_EX|syscall.LOCK_NB) == nil, "Estado ocupado. Retome após o outro supervisor.")
	return func() {}
}

func readState(file string, info os.FileInfo) []byte {
	own(info, 0600)
	body, err := os.ReadFile(file)
	check(err)
	return body
}

func pendingFile(state string) (*os.File, error) {
	return os.CreateTemp(state, ".pending-")
}

func publishState(dir *os.File, tmp, file string) {
	check(os.Rename(tmp, file))
	check(dir.Sync())
}

func prepareConsole(_ io.Writer, interactive bool) (bool, func()) {
	return interactive, func() {}
}
