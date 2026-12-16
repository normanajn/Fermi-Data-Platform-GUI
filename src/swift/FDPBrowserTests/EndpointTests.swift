//
//  EndpointTests.swift
//  FDP Browser tests - issue #2: after navigating to a URL on another server
//  every operation must go to that server.  Two mock dCache servers (from
//  fdp-tools): A is the configured endpoint, B the displayed one.
//

import XCTest
@testable import FDP_Browser

/// Two mock servers in one Python process; "log" returns the requests seen.
private final class TwoServers {
    let root: URL
    let a: String, b: String
    private let process = Process()
    private let toPython = Pipe(), fromPython = Pipe()

    private static let script = """
    import json, sys
    sys.path.insert(0, sys.argv[1])
    import mock_dcache as m
    def allow(self, path, write):     # the displayed server gets no FDP token: let it in
        with self.state.lock:
            self.state.requests.append((self.command, path, self.headers.get("Authorization") is not None))
        return True
    m.Handler._authorized = allow
    with m.MockDCache(sys.argv[2] + "/a") as a, m.MockDCache(sys.argv[2] + "/b") as b:
        print(json.dumps([a.url, b.url]), flush=True)
        for line in sys.stdin:
            print(json.dumps({"a": a.state.requests, "b": b.state.requests}), flush=True)
    """

    init() throws {
        var repo = URL(fileURLWithPath: #filePath)
        for _ in 0..<4 { repo.deleteLastPathComponent() }
        root = FileManager.default.temporaryDirectory.appendingPathComponent("fdp-endpoint-\(UUID().uuidString)")
        for s in ["a", "b"] {
            let d = root.appendingPathComponent("\(s)/amsc/public/dir/sub dir")
            try FileManager.default.createDirectory(at: d, withIntermediateDirectories: true)
            try "server \(s)".write(to: d.deletingLastPathComponent().appendingPathComponent("victim #1%.txt"), atomically: true, encoding: .utf8)
            try "server \(s)".write(to: d.appendingPathComponent("inner.txt"), atomically: true, encoding: .utf8)
        }
        process.executableURL = URL(fileURLWithPath: "/usr/bin/python3")
        process.arguments = ["-c", TwoServers.script, repo.appendingPathComponent("extern/fdp-tools/tests/python").path, root.path]
        process.standardInput = toPython
        process.standardOutput = fromPython
        try process.run()
        let line = TwoServers.readLine(fromPython)
        guard let urls = try JSONSerialization.jsonObject(with: line) as? [String], urls.count == 2 else {
            throw XCTSkip("the mock servers did not start")
        }
        (a, b) = (urls[0], urls[1])
    }

    private static func readLine(_ p: Pipe) -> Data {
        var d = Data()
        while let c = try? p.fileHandleForReading.read(upToCount: 1), !c.isEmpty, c != Data("\n".utf8) { d += c }
        return d
    }

    /// "METHOD path" of every request server s received.
    func requests(_ s: String) -> [String] {
        toPython.fileHandleForWriting.write(Data("log\n".utf8))
        let obj = (try? JSONSerialization.jsonObject(with: TwoServers.readLine(fromPython))) as? [String: [[Any]]]
        return (obj?[s] ?? []).map { "\($0[0]) \($0[1])" }
    }

    func text(_ s: String, _ path: String) -> String? {
        try? String(contentsOf: root.appendingPathComponent(s + path), encoding: .utf8)
    }

    func stop() {
        try? toPython.fileHandleForWriting.close()
        process.waitUntilExit()
        try? FileManager.default.removeItem(at: root)
    }
}

@MainActor
final class EndpointTests: XCTestCase {
    private var servers: TwoServers!
    private var m: BrowserState!
    private let dir = "/amsc/public/dir", victim = "/amsc/public/dir/victim #1%.txt"

    override func setUp() async throws {
        servers = try TwoServers()
        let app = AppModel()
        let c = try XCTUnwrap(app.client)
        try c.setConfig("endpoints.webdav", servers.a)
        try c.setConfig("token.htgettoken", "/nonexistent/htgettoken")
        try c.setConfig("token.dir", servers.root.path)
        try c.setConfig("transfer.retries", "0")
        m = BrowserState(app: app)
        m.navigate(servers.b + dir)
        try await settle()
    }

    override func tearDown() async throws { servers.stop() }

    private func settle(_ what: String = "listing", until done: (() -> Bool)? = nil) async throws {
        for _ in 0..<200 {
            if done?() ?? !m.listing { return }
            try await Task.sleep(for: .milliseconds(50))
        }
        XCTFail("timeout: \(what)")
    }

    private func id(_ name: String) throws -> String {
        try XCTUnwrap(m.entries.first { $0.name == name }, "\(name) not listed: \(m.listError ?? "")").id
    }

    /// The configured server must not have seen anything.
    private func assertOnlyB(_ expected: String, line: UInt = #line) {
        XCTAssertEqual(servers.requests("a"), [], line: line)
        XCTAssertTrue(servers.requests("b").contains(expected), "\(servers.requests("b"))", line: line)
    }

    func testDelete() async throws {
        m.requestDelete([try id("victim #1%.txt"), try id("sub dir")])
        m.deletePending()
        try await settle("delete") { self.m.app.log.filter { $0.contains("delete") }.count >= 2 }
        XCTAssertEqual(servers.text("a", victim), "server a")
        XCTAssertNil(servers.text("b", victim))
        XCTAssertNil(servers.text("b", dir + "/sub dir/inner.txt"))
        assertOnlyB("DELETE \(victim)")
    }

    func testDownload() async throws {
        let out = servers.root.appendingPathComponent("out")
        try FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)
        m.download([try id("victim #1%.txt"), try id("sub dir")], to: out)
        try await settle("download") { self.m.app.transfers.allSatisfy { $0.state != .running } }
        XCTAssertEqual(try String(contentsOf: out.appendingPathComponent("victim #1%.txt"), encoding: .utf8), "server b")
        XCTAssertEqual(try String(contentsOf: out.appendingPathComponent("sub dir/inner.txt"), encoding: .utf8), "server b")
        assertOnlyB("GET \(victim)")
    }

    func testUploadAndNewFolder() async throws {
        let f = servers.root.appendingPathComponent("up load.txt")
        try "new".write(to: f, atomically: true, encoding: .utf8)
        m.upload([f], to: m.currentPath, replace: false)
        try await settle("upload") { self.m.app.transfers.allSatisfy { $0.state != .running } }
        XCTAssertEqual(servers.text("b", dir + "/up load.txt"), "new")
        m.makeFolder(named: "new #folder")
        try await settle("mkdir") { self.m.app.log.contains { $0.contains("created") || $0.contains("mkdir") } }
        assertOnlyB("MKCOL \(dir)/new #folder")
    }

    func testNavigation() async throws {
        m.navigate(try id("sub dir"))                 // Open, double-click
        try await settle()
        XCTAssertEqual(m.entries.map(\.name), ["inner.txt"])
        m.refresh()
        try await settle()
        m.goUp()
        try await settle()
        XCTAssertEqual(Set(m.entries.map(\.name)), ["sub dir", "victim #1%.txt"])
        m.goBack()
        try await settle()
        XCTAssertEqual(m.entries.map(\.name), ["inner.txt"])
        assertOnlyB("PROPFIND \(dir)/sub dir")
    }

    func testCopyURL() throws {
        let url = try XCTUnwrap(m.app.client).url(for: try id("victim #1%.txt"))
        XCTAssertEqual(url, servers.b + "/amsc/public/dir/victim%20%231%25.txt")
    }

    func testDeclareAndConfirmationNameTheServer() throws {
        let e = try XCTUnwrap(m.entries.first { $0.name == "victim #1%.txt" })
        XCTAssertEqual(e.path, victim)                 // MetaCat looks up the namespace path
        m.requestDelete([e.location])
        XCTAssertEqual(m.pendingDeleteSummary, "on \(servers.b):\nvictim #1%.txt")
        let gen = try XCTUnwrap(m.app.client).metacat("generate", ["namespace": "ns", "dataset": "ds", "paths": [try id("sub dir")],
                                                                   "sha256": false, "remote": true])
        XCTAssertTrue(String(decoding: gen, as: UTF8.self).contains("inner.txt"))
        assertOnlyB("PROPFIND \(dir)/sub dir")
    }

    /// The configured server written as a URL is the configured server, and a
    /// bare path typed later leaves the other one.
    func testBackToTheConfiguredServer() async throws {
        m.navigate(servers.a + "/amsc/public/dir/")
        try await settle()
        XCTAssertEqual(m.entries.first { $0.name == "sub dir" }?.location, dir + "/sub dir")
        m.navigate(servers.b + dir)
        m.navigate(dir)
        try await settle()
        XCTAssertEqual(m.currentPath, dir)
        XCTAssertNil(m.entries.first?.address)
    }

    /// Settings changed while a listing is shown: old rows disappear at once.
    func testReloadDropsRows() {
        m.requestDelete(m.entries.map(\.location))
        m.reload()
        XCTAssertTrue(m.entries.isEmpty && m.pendingDelete.isEmpty)
    }
}

final class RemoteAddressTests: XCTestCase {
    func testParseAndText() {
        let a = RemoteAddress("davs://h:2880/amsc/a%20b%23?x=1")
        XCTAssertEqual(a, RemoteAddress(server: "https://h:2880", path: "/amsc/a b#"))
        XCTAssertEqual(a.text, "https://h:2880/amsc/a%20b%23")
        XCTAssertEqual(RemoteAddress(a.text), a)
        XCTAssertEqual(RemoteAddress("/amsc/50%25 #1").text, "/amsc/50%25 #1")     // a path is taken literally
        XCTAssertEqual(RemoteAddress("http://h:1").path, "/")
        XCTAssertEqual(RemoteAddress("http://h:1/amsc/\u{fc}").text, "http://h:1/amsc/%C3%BC")
    }

    func testParentChildRelative() {
        let a = RemoteAddress("http://h:1/amsc")
        XCTAssertEqual(a.parent.text, "http://h:1/")
        XCTAssertEqual(a.parent.parent.text, "http://h:1/")
        XCTAssertEqual(a.parent.child("x y").text, "http://h:1/x%20y")
        XCTAssertEqual(a.relative(to: "http://H:1/").text, "/amsc")
        XCTAssertEqual(a.relative(to: "https://h:1").text, "http://h:1/amsc")
        XCTAssertEqual(RemoteAddress("/amsc/x").relative(to: "http://h:1").text, "/amsc/x")
    }
}
