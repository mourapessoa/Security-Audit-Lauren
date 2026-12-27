package lauren

import (
	"os"
	"path/filepath"
	"syscall"
	"unsafe"
)

// NTFS ACLs are independent of the permission bits accepted by os.Mkdir.
// Both DLLs used by the Windows implementation are system DLLs in syscall.
var advapi32 = syscall.NewLazyDLL("advapi32.dll")

func currentSID() string {
	tok, err := syscall.OpenCurrentProcessToken()
	check(err)
	defer tok.Close()
	u, err := tok.GetTokenUser()
	check(err)
	sid, err := u.User.Sid.String()
	check(err)
	return sid
}

// Set owner and protected DACL at creation, before the first write. Only the
// current user has full access. Child objects inherit the directory rule.
func privateAttributes(directory bool) (syscall.SecurityAttributes, func()) {
	sid := currentSID()
	flags := ""
	if directory {
		flags = "OICI"
	}
	sddl := wide("O:" + sid + "D:P(A;" + flags + ";FA;;;" + sid + ")")
	var sa syscall.SecurityAttributes
	sa.Length = uint32(unsafe.Sizeof(sa))
	ok, _, _ := advapi32.NewProc("ConvertStringSecurityDescriptorToSecurityDescriptorW").Call(
		uintptr(unsafe.Pointer(sddl)), 1, uintptr(unsafe.Pointer(&sa.SecurityDescriptor)), 0)
	require(ok != 0, "Falha ao preparar permissões privadas.")
	return sa, func() { syscall.LocalFree(syscall.Handle(sa.SecurityDescriptor)) }
}

func makeState(state string) error {
	sa, free := privateAttributes(true)
	defer free()
	return syscall.CreateDirectory(wide(state), &sa)
}

func pendingFile(state string) (*os.File, error) {
	sa, free := privateAttributes(false)
	defer free()
	name := filepath.Join(state, ".pending-"+uid())
	h, err := syscall.CreateFile(wide(name), syscall.GENERIC_WRITE|syscall.GENERIC_READ, 0, &sa, syscall.CREATE_NEW, syscall.FILE_ATTRIBUTE_NORMAL, 0)
	if err != nil {
		return nil, err
	}
	return os.NewFile(uintptr(h), name), nil
}

// Win32 ACL and ACCESS_ALLOWED_ACE fixed headers, followed by the trustee SID.
type aclHeader struct {
	Revision, Reserved   byte
	Size, Count, Padding uint16
}

type accessACE struct {
	Kind, Flags byte
	Size        uint16
	Mask        uint32
	SIDStart    uint32
}

func verifyPrivate(f *os.File, directory bool) {
	const msg = "Use uma nova pasta de estado privada em NTFS, criada pela Lauren."
	st, err := f.Stat()
	check(err)
	require(unlinked(st) && ((directory && st.IsDir()) || (!directory && singleFile(f, st))), msg)

	const fileObject, ownerInfo, daclInfo = 1, 1, 4
	var owner *syscall.SID
	var acl *aclHeader
	var descriptor syscall.Handle
	code, _, _ := advapi32.NewProc("GetSecurityInfo").Call(
		f.Fd(), fileObject, ownerInfo|daclInfo, uintptr(unsafe.Pointer(&owner)), 0,
		uintptr(unsafe.Pointer(&acl)), 0, uintptr(unsafe.Pointer(&descriptor)))
	require(code == 0, msg)
	defer syscall.LocalFree(descriptor)
	require(owner != nil && acl != nil && acl.Count == 1, msg)
	sid := currentSID()
	ownerID, err := owner.String()
	require(err == nil && ownerID == sid, msg)

	var control uint16
	var revision uint32
	const daclProtected = 0x1000
	ok, _, _ := advapi32.NewProc("GetSecurityDescriptorControl").Call(
		uintptr(descriptor), uintptr(unsafe.Pointer(&control)), uintptr(unsafe.Pointer(&revision)))
	require(ok != 0 && control&daclProtected != 0, msg)
	var ace *accessACE
	ok, _, _ = advapi32.NewProc("GetAce").Call(uintptr(unsafe.Pointer(acl)), 0, uintptr(unsafe.Pointer(&ace)))
	const allow, fullAccess, inheritBoth = 0, 0x1f01ff, 3
	require(ok != 0 && ace != nil && ace.Size >= 16 && ace.Kind == allow && ace.Mask == fullAccess &&
		((!directory && ace.Flags == 0) || (directory && ace.Flags == inheritBoth)), msg)
	trustee, err := (*syscall.SID)(unsafe.Pointer(&ace.SIDStart)).String()
	require(err == nil && trustee == sid, msg)
}
