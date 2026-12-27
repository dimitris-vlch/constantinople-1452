// Κωνσταντινούπολη 1452 για Windows: ένα .exe με όλο το παιχνίδι μέσα.
// Σερβίρει τα αρχεία μόνο σε αυτόν τον υπολογιστή και ανοίγει παράθυρο του Edge (υπάρχει σε κάθε Windows 10/11) ή του Chrome.
package main

import (
	"embed"
	"fmt"
	"io/fs"
	"mime"
	"net"
	"net/http"
	"os"
	"strings"
	"time"
)

//go:embed all:web
var files embed.FS

func handler(port int) http.Handler {
	for k, v := range map[string]string{".js": "text/javascript; charset=utf-8", ".html": "text/html; charset=utf-8", ".json": "application/json", ".webp": "image/webp", ".m4a": "audio/mp4", ".mp3": "audio/mpeg", ".gz": "application/gzip", ".bin": "application/octet-stream", ".glb": "model/gltf-binary", ".gltf": "model/gltf+json"} {
		mime.AddExtensionType(k, v) // όχι από το μητρώο των Windows, που συχνά δίνει λάθος τύπο στα .js
	}
	web, err := fs.Sub(files, "web")
	if err != nil {
		panic(err)
	}
	f := http.FileServer(http.FS(web))
	host := fmt.Sprintf("127.0.0.1:%d", port)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Host != host { // καμία άλλη σελίδα ή όνομα δεν διαβάζει τα αρχεία
			http.Error(w, "403", http.StatusForbidden)
			return
		}
		w.Header().Set("Cache-Control", "no-cache")
		f.ServeHTTP(w, r)
	})
}

// σταθερή θύρα, ώστε να θυμάται τις ρυθμίσεις ήχου και γραφικών
func listen() (net.Listener, int) {
	for p := 14520; p < 14540; p++ {
		if l, err := net.Listen("tcp4", fmt.Sprintf("127.0.0.1:%d", p)); err == nil {
			return l, p
		}
	}
	return nil, 0
}

func main() {
	l, port := listen()
	if l == nil {
		say("Δεν βρέθηκε ελεύθερη θύρα για να ξεκινήσει το παιχνίδι.")
		os.Exit(1)
	}
	url := fmt.Sprintf("http://127.0.0.1:%d/", port)
	go http.Serve(l, handler(port))
	for _, a := range os.Args[1:] {
		if strings.HasPrefix(a, "--serve") { // για δοκιμές: μόνο ο διακομιστής
			fmt.Println(url)
			time.Sleep(10 * time.Minute)
			return
		}
	}
	play(url)
}
