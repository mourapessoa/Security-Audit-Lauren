// Command lauren runs the offline supervisor for authorized local reviews.
package main

import (
	"os"

	lauren "github.com/mourapessoa/Security-Audit-Lauren"
)

var exitProcess = os.Exit

func main() { exitProcess(lauren.Run(os.Args[1:], os.Stdin, os.Stdout, os.Stderr)) }
