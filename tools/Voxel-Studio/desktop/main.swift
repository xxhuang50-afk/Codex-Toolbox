import AppKit
import Foundation

let bundle = Bundle.main
guard let resources = bundle.resourceURL, let bin = bundle.executableURL?.deletingLastPathComponent() else { exit(2) }
let node = Process(), input = Pipe(), output = Pipe()
let testing = CommandLine.arguments.contains("--self-test")
let probe = CommandLine.arguments.contains("--check-session")
node.executableURL = bin.appendingPathComponent("node")
node.arguments = [resources.appendingPathComponent("app/desktop/session.mjs").path] + (testing ? ["--self-test"] : [])
node.currentDirectoryURL = resources
node.standardInput = input
if !testing { node.standardOutput = output }
var env = ProcessInfo.processInfo.environment
env.removeValue(forKey: "NODE_OPTIONS")
env.removeValue(forKey: "NODE_PATH")
node.environment = env

func stop() {
    input.fileHandleForWriting.closeFile()
    if node.isRunning { node.terminate() }
    node.waitUntilExit()
}
func failure(_ detail: String) -> Never {
    if !testing && !probe {
        let panel = NSAlert()
        panel.messageText = "无法打开 3D 打印工作站"
        panel.informativeText = detail
        panel.runModal()
    }
    FileHandle.standardError.write(Data((detail + "\n").utf8))
    exit(1)
}
do { try node.run() } catch { failure(error.localizedDescription) }
if testing {
    node.waitUntilExit()
    exit(node.terminationStatus)
}
let first = output.fileHandleForReading.availableData
let address = String(decoding:first, as: UTF8.self).trimmingCharacters(in:.whitespacesAndNewlines)
guard let page = URL(string: address), page.scheme == "http", page.host == "127.0.0.1",
      page.port != nil, page.fragment == "local" else {
    stop()
    failure("本机服务启动失败。请检查应用包是否完整。")
}
if probe {
    guard let health = URL(string:"/api/health", relativeTo: page)?.absoluteURL,
          let response = try? Data(contentsOf:health),
          String(decoding:response,as:UTF8.self).contains("\"ready\":true") else {
        stop()
        failure("Loopback preflight failed")
    }
    stop()
    print("Voxel Studio controller and private session OK")
    exit(0)
}

final class Controller: NSObject, NSApplicationDelegate, NSWindowDelegate {
    private let page: URL
    init(page: URL) { self.page = page; super.init() }
    let window = NSWindow(contentRect:NSRect(x:0,y:0,width:454,height:218),
                          styleMask:[.titled,.closable,.miniaturizable], backing:.buffered, defer:false)
    func applicationDidFinishLaunching(_ note: Notification) {
        window.title = "Voxel Studio"
        window.isReleasedWhenClosed = false
        window.delegate = self
        let title = NSTextField(labelWithString:"3D 打印工作站")
        title.font = .systemFont(ofSize:24,weight:.semibold)
        let hint = NSTextField(wrappingLabelWithString:"在浏览器导入模型或从模板开始。建模和文件保存在本机。关闭此窗口将停止服务，请先保存模型。")
        hint.font = .systemFont(ofSize:14)
        hint.textColor = .secondaryLabelColor
        let open = NSButton(title:"打开工作站",target:self,action:#selector(show))
        open.keyEquivalent = "\r"
        let end = NSButton(title:"退出",target:self,action:#selector(quit))
        let row = NSStackView(views:[open,end])
        row.orientation = .horizontal
        row.spacing = 12
        let stack = NSStackView(views:[title,hint,row])
        stack.alignment = .leading
        stack.orientation = .vertical
        stack.spacing = 16
        stack.translatesAutoresizingMaskIntoConstraints = false
        let content = window.contentView!
        content.addSubview(stack)
        NSLayoutConstraint.activate([stack.leadingAnchor.constraint(equalTo:content.leadingAnchor,constant:26),
          stack.trailingAnchor.constraint(equalTo:content.trailingAnchor,constant:-26),
          stack.centerYAnchor.constraint(equalTo:content.centerYAnchor),hint.widthAnchor.constraint(equalTo:stack.widthAnchor)])
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps:true)
        if CommandLine.arguments.contains("--check-window") {
            print("Voxel Studio window ready")
            DispatchQueue.main.asyncAfter(deadline: .now()+0.3) { NSApp.terminate(nil) }
        } else { show() }
    }
    @objc func show(){ NSWorkspace.shared.open(page) }
    @objc func quit(){ NSApp.terminate(nil) }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication) -> Bool { true }
    func applicationWillTerminate(_ note: Notification){ stop() }
    func applicationShouldHandleReopen(_ sender:NSApplication, hasVisibleWindows:Bool) -> Bool {
        window.makeKeyAndOrderFront(nil)
        show()
        return true
    }
}
let app = NSApplication.shared
let controller = Controller(page: page)
app.delegate = controller
app.setActivationPolicy(.regular)
let menu = NSMenu(), item = NSMenuItem(), actions = NSMenu()
actions.addItem(withTitle:"退出 Voxel Studio",action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q")
item.submenu = actions
menu.addItem(item)
app.mainMenu = menu
app.run()
