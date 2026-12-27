//go:build !windows

package main

import "fmt"

func say(t string)    { fmt.Println(t) }
func play(url string) { fmt.Println(url); select {} }
