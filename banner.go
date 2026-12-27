package lauren

import (
	"fmt"
	"io"
	"os"
)

// Keep the shield in the executable. Only the interactive dashboard may draw it.
func (o options) banner(w io.Writer, interactive bool) {
	if !interactive || o.Format != "text" || o.NoBanner {
		return
	}
	mode := "nova auditoria"
	if o.Resume {
		mode = "retomada"
	}
	green, cyan, reset := "", "", ""
	if os.Getenv("NO_COLOR") == "" {
		green, cyan, reset = "\x1b[92m", "\x1b[96m", "\x1b[0m"
	}
	rows := [][2]string{
		{"       ▄█▄", "LAUREN  //  SECURITY AUDIT"},
		{"   ▄▄██▀ ▀██▄▄", "───────────────────────────"},
		{" ██▀         ▀██", "versão   v" + version},
		{" ██   ██      ██", "motor    Go"},
		{" ██   ██      ██", "modo     " + mode},
		{" ▀█▄  ██████ ▄█▀", ""},
		{"   ▀█▄     ▄█▀", "escopo   projeto local"},
		{"     ▀█▄ ▄█▀", "acesso   somente leitura"},
		{"       ▀█▀", ""},
	}
	for _, row := range rows {
		if row[1] == "" {
			fmt.Fprintln(w, green+row[0]+reset)
			continue
		}
		fmt.Fprintf(w, "%s%-19s%s%s%s\n", green, row[0], cyan, row[1], reset)
	}
	fmt.Fprintln(w)
}
