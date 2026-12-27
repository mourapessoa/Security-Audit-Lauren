package lauren

import (
	"io"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"unsafe"
)

var kernel32 = syscall.NewLazyDLL("kernel32.dll")

func wide(s string) *uint16 {
	p, err := syscall.UTF16PtrFromString(s)
	check(err)
	return p
}

// Root confines each open. Inspect the final handle as well: directory entries
// on Windows do not expose the hard link count and may be reparse points.
const readFlags = os.O_RDONLY | syscall.FILE_FLAG_OPEN_REPARSE_POINT

func unlinked(info os.FileInfo) bool {
	attr, ok := info.Sys().(*syscall.Win32FileAttributeData)
	return ok && attr.FileAttributes&syscall.FILE_ATTRIBUTE_REPARSE_POINT == 0
}

func singleFile(f *os.File, info os.FileInfo) bool {
	var data syscall.ByHandleFileInformation
	return info.Mode().IsRegular() && unlinked(info) &&
		syscall.GetFileInformationByHandle(syscall.Handle(f.Fd()), &data) == nil &&
		data.NumberOfLinks == 1 && data.FileAttributes&syscall.FILE_ATTRIBUTE_REPARSE_POINT == 0
}

func inventoryFile(root *os.Root, name string, info os.FileInfo) bool {
	if !info.Mode().IsRegular() || !unlinked(info) {
		return false
	}
	f, err := root.OpenFile(name, readFlags, 0)
	if err != nil {
		return false
	}
	defer f.Close()
	return singleFile(f, info)
}

func localPath(name string) string {
	p, err := filepath.Abs(name)
	check(err)
	vol := filepath.VolumeName(p)
	const msg = "Use uma pasta local em uma unidade fixa, sem caminhos de rede ou de dispositivo."
	require(len(vol) == 2 && vol[1] == ':' && !strings.Contains(p[2:], ":"), msg)
	const driveFixed = 3
	drive, _, _ := kernel32.NewProc("GetDriveTypeW").Call(uintptr(unsafe.Pointer(wide(vol + `\`))))
	require(drive == driveFixed, msg)
	return p
}

func canonical(dir string) string {
	p := localPath(dir)
	// Reject junctions and symbolic links before resolving short names or case.
	current := filepath.VolumeName(p) + `\`
	for _, part := range strings.Split(p[len(current):], `\`) {
		current = filepath.Join(current, part)
		info, err := os.Lstat(current)
		check(err)
		require(info.IsDir() && unlinked(info), "Use diretórios locais sem links ou junções.")
	}
	real, err := filepath.EvalSymlinks(p)
	check(err)
	return real
}

func statePath(project, state string) string {
	p := localPath(state)
	base := filepath.Base(p)
	require(filepath.IsLocal(base) && strings.TrimRight(base, " .") == base, "Diretório de estado inválido.")
	p = filepath.Join(canonical(filepath.Dir(p)), base)
	// Resolve existing 8.3 aliases before comparing with the project.
	if _, err := os.Lstat(p); err == nil {
		p = canonical(p)
	}
	rel, err := filepath.Rel(project, p)
	require(filepath.Dir(project) != project && (!strings.EqualFold(filepath.VolumeName(project), filepath.VolumeName(p)) ||
		(err == nil && !filepath.IsLocal(rel))), "Guarde o estado fora do projeto.")
	return p
}

// The lock handle denies sharing even to another process of the same user.
// Closing it (including process exit) releases the lock without stale PID files.
func lockState(dir *os.File) func() {
	verifyPrivate(dir, true)
	name := filepath.Join(dir.Name(), "supervisor.lock")
	h, err := syscall.CreateFile(wide(name), syscall.GENERIC_READ|syscall.GENERIC_WRITE, 0, nil, syscall.OPEN_ALWAYS, syscall.FILE_FLAG_OPEN_REPARSE_POINT, 0)
	require(err == nil, "Estado ocupado. Retome após o outro supervisor.")
	return func() { syscall.CloseHandle(h) }
}

func readState(file string, info os.FileInfo) []byte {
	require(unlinked(info) && info.Mode().IsRegular(), "Arquivo de estado irregular.")
	f, err := os.OpenFile(file, readFlags, 0)
	check(err)
	defer f.Close()
	verifyPrivate(f, false)
	body, err := io.ReadAll(io.LimitReader(f, maxStore+1))
	check(err)
	require(int64(len(body)) == info.Size(), "Estado alterado durante a leitura.")
	return body
}

func publishState(_ *os.File, tmp, file string) {
	// The temporary file was synced and closed. Flush the replacement too.
	const replaceExisting, writeThrough = 1, 8
	ok, _, err := kernel32.NewProc("MoveFileExW").Call(uintptr(unsafe.Pointer(wide(tmp))), uintptr(unsafe.Pointer(wide(file))), replaceExisting|writeThrough)
	if ok == 0 {
		check(err)
	}
}

func prepareConsole(w io.Writer, interactive bool) (bool, func()) {
	noop := func() {}
	if !interactive {
		return false, noop
	}
	h := syscall.Handle(w.(*os.File).Fd())
	var old uint32
	if syscall.GetConsoleMode(h, &old) != nil {
		return false, noop
	}
	const virtualTerminal = 0x4
	if old&virtualTerminal != 0 {
		return true, noop
	}
	set := kernel32.NewProc("SetConsoleMode")
	ok, _, _ := set.Call(uintptr(h), uintptr(old|virtualTerminal))
	return ok != 0, func() { set.Call(uintptr(h), uintptr(old)) }
}
