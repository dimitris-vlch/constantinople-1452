package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
	"time"
	"unsafe"
)

var user32 = syscall.NewLazyDLL("user32.dll")

func say(t string) {
	a, _ := syscall.UTF16PtrFromString(t)
	b, _ := syscall.UTF16PtrFromString("Κωνσταντινούπολη 1452")
	user32.NewProc("MessageBoxW").Call(0, uintptr(unsafe.Pointer(a)), uintptr(unsafe.Pointer(b)), 0x40)
}

func browser() string {
	for _, tail := range []string{`Microsoft\Edge\Application\msedge.exe`, `Google\Chrome\Application\chrome.exe`} {
		for _, root := range []string{"ProgramFiles(x86)", "ProgramFiles", "LocalAppData"} {
			if d := os.Getenv(root); d != "" {
				if p := filepath.Join(d, tail); exists(p) {
					return p
				}
			}
		}
	}
	return ""
}

func exists(p string) bool { _, err := os.Stat(p); return err == nil }

func play(url string) {
	if b := browser(); b != "" {
		dir, err := os.UserCacheDir()
		if err != nil {
			dir = os.TempDir()
		}
		// δικό του προφίλ: δεν αγγίζει τις καρτέλες και τους λογαριασμούς του χρήστη, και το παράθυρο κλείνει μαζί με το παιχνίδι
		c := exec.Command(b, "--app="+url, "--user-data-dir="+filepath.Join(dir, "Constantinople1452"), "--no-first-run", "--no-default-browser-check", "--disable-sync", "--disable-background-mode", "--disable-features=msEdgeSidebarV2,Translate", "--autoplay-policy=no-user-gesture-required", "--force_high_performance_gpu", "--window-size=1440,860")
		t := time.Now()
		if c.Start() == nil {
			c.Wait()
			if time.Since(t) > 8*time.Second {
				return
			}
		}
	} else {
		exec.Command("rundll32", "url.dll,FileProtocolHandler", url).Start()
	}
	say("Το παιχνίδι άνοιξε στον browser.\n\nΌταν τελειώσεις, πάτα ΟΚ για να κλείσει.")
}
