// Κωνσταντινούπολη 1452: εφαρμογή Mac που ανοίγει το παιχνίδι από τον φάκελο drive/web σε δικό της παράθυρο.
import Cocoa
import WebKit
import UniformTypeIdentifiers

let bundled = Bundle.main.object(forInfoDictionaryKey: "GameFolder") as? String ?? ""
func webFolder() -> URL? {
  let near = Bundle.main.bundleURL.deletingLastPathComponent().appendingPathComponent("drive/web")
  let inside = Bundle.main.resourceURL?.appendingPathComponent("web") // αυτόνομη έκδοση: όλο το παιχνίδι μέσα στην εφαρμογή
  return [inside, near, bundled.isEmpty ? nil : URL(fileURLWithPath: bundled)].compactMap { $0 }.first { FileManager.default.fileExists(atPath: $0.appendingPathComponent("index.html").path) }
}
// Σερβίρει τα αρχεία του παιχνιδιού απευθείας από τον δίσκο, χωρίς διακομιστή
final class Files: NSObject, WKURLSchemeHandler {
  let root: URL; let q = DispatchQueue(label: "files", attributes: .concurrent); var live = Set<ObjectIdentifier>()
  init(_ r: URL) { root = r.standardizedFileURL.resolvingSymlinksInPath() }
  let types = ["html": "text/html; charset=utf-8", "js": "text/javascript; charset=utf-8", "json": "application/json", "jpg": "image/jpeg", "png": "image/png", "glb": "model/gltf-binary", "gltf": "model/gltf+json", "mp3": "audio/mpeg", "m4a": "audio/mp4", "webp": "image/webp", "gz": "application/gzip", "css": "text/css"]
  func webView(_ w: WKWebView, start t: WKURLSchemeTask) {
    let id = ObjectIdentifier(t); live.insert(id); let u = t.request.url!
    let f = root.appendingPathComponent(u.path == "/" || u.path.isEmpty ? "index.html" : u.path).standardizedFileURL.resolvingSymlinksInPath()
    q.async { [self] in
      let d = f.path.hasPrefix(root.path + "/") ? try? Data(contentsOf: f, options: .mappedIfSafe) : nil
      DispatchQueue.main.async { [self] in
        guard live.remove(id) != nil else { return }
        let h = ["Content-Type": types[f.pathExtension.lowercased()] ?? "application/octet-stream", "Content-Length": "\(d?.count ?? 0)", "Cache-Control": "no-store", "Access-Control-Allow-Origin": "*"]
        t.didReceive(HTTPURLResponse(url: u, statusCode: d == nil ? 404 : 200, httpVersion: "HTTP/1.1", headerFields: h)!); if let d { t.didReceive(d) }; t.didFinish()
      }
    }
  }
  func webView(_ w: WKWebView, stop t: WKURLSchemeTask) { live.remove(ObjectIdentifier(t)) }
}
final class Window: NSWindow { override func noResponder(for s: Selector) {} } // χωρίς ήχο «μπιπ» στα πλήκτρα
final class App: NSObject, NSApplicationDelegate, WKUIDelegate, WKNavigationDelegate, NSWindowDelegate {
  var win: Window!, web: WKWebView!, awake: NSObjectProtocol?
  func applicationDidFinishLaunching(_ n: Notification) {
    menu()
    guard let folder = webFolder() else {
      let a = NSAlert(); a.messageText = "Δεν βρέθηκε το παιχνίδι"; a.informativeText = "Ο φάκελος «drive» πρέπει να είναι δίπλα στην εφαρμογή, ή στη θέση:\n\(bundled)"; a.runModal(); NSApp.terminate(nil); return
    }
    let c = WKWebViewConfiguration(); c.setURLSchemeHandler(Files(folder), forURLScheme: "poli"); c.mediaTypesRequiringUserActionForPlayback = []
    #if TEST
    c.preferences.setValue(true, forKey: "developerExtrasEnabled")
    #endif
    web = WKWebView(frame: .zero, configuration: c); web.uiDelegate = self; web.navigationDelegate = self; web.underPageBackgroundColor = .black
    let s = NSScreen.main?.visibleFrame ?? NSRect(x: 0, y: 0, width: 1440, height: 860); let w = min(s.width * 0.92, 1680), h = min(s.height * 0.94, w * 9 / 16 + 28)
    win = Window(contentRect: NSRect(x: s.midX - w / 2, y: s.midY - h / 2, width: w, height: h - 28), styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
    win.title = "Κωνσταντινούπολη 1452"; win.backgroundColor = .black; win.collectionBehavior = .fullScreenPrimary; win.minSize = NSSize(width: 800, height: 480); win.contentView = web; win.delegate = self; win.isReleasedWhenClosed = false; win.appearance = NSAppearance(named: .darkAqua)
    win.setFrameAutosaveName("game"); win.makeKeyAndOrderFront(nil); win.makeFirstResponder(web); NSApp.activate(ignoringOtherApps: true)
    awake = ProcessInfo.processInfo.beginActivity(options: [.userInitiated, .idleDisplaySleepDisabled], reason: "Παιχνίδι")
    web.load(URLRequest(url: URL(string: "poli://game/")!))
    #if TEST
    runTest(self)
    #endif
  }
  func applicationShouldTerminateAfterLastWindowClosed(_ a: NSApplication) -> Bool { true }
  // Κλείδωμα του ποντικιού στη μάχη
  @objc(_webViewDidRequestPointerLock:completionHandler:) func lock(_ w: WKWebView, _ done: @escaping (Bool) -> Void) { done(win.isKeyWindow) }
  func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler d: @escaping (WKNavigationActionPolicy) -> Void) { d(a.request.url?.scheme == "poli" ? .allow : .cancel) }
  func webViewWebContentProcessDidTerminate(_ w: WKWebView) { w.reload() }
  @objc func again() { web.reload() }
  func menu() {
    let m = NSMenu(), name = "Κωνσταντινούπολη 1452"
    func sub(_ t: String, _ i: [(String, Selector, String, NSEvent.ModifierFlags)]) { let s = NSMenu(title: t); for (a, b, k, f) in i { let x = NSMenuItem(title: a, action: b, keyEquivalent: k); x.keyEquivalentModifierMask = f; s.addItem(x) }; let r = NSMenuItem(); r.submenu = s; m.addItem(r) }
    sub(name, [("Πληροφορίες", #selector(NSApplication.orderFrontStandardAboutPanel(_:)), "", .command), ("Απόκρυψη", #selector(NSApplication.hide(_:)), "h", .command), ("Τερματισμός", #selector(NSApplication.terminate(_:)), "q", .command)])
    sub("Παιχνίδι", [("Από την αρχή", #selector(again), "r", .command), ("Κλείσιμο", #selector(NSWindow.performClose(_:)), "w", .command)])
    sub("Παράθυρο", [("Πλήρης οθόνη", #selector(NSWindow.toggleFullScreen(_:)), "f", [.command, .control]), ("Ελαχιστοποίηση", #selector(NSWindow.performMiniaturize(_:)), "m", .command)])
    NSApp.mainMenu = m
  }
}
let app = NSApplication.shared, del = App(); app.delegate = del; app.setActivationPolicy(.regular); app.run()
