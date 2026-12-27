// Command lauren runs the offline supervisor for authorized local reviews.
package main

import (
	lauren "github.com/mourapessoa/Security-Audit-Lauren"
	"os"
)

func main() { os.Exit(lauren.Run(os.Args[1:], os.Stdin, os.Stdout, os.Stderr)) }
