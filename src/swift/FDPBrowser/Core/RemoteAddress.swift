//
//  RemoteAddress.swift
//  FDP Browser
//
//  A place on an FDP or other storage server: a bare path ("/amsc/dune", on
//  the configured endpoint) or a path with an explicit server
//  ("https://host:2880/amsc/dune").  libfdp accepts the text of both wherever
//  it takes a remote path, so a view that shows another server only has to
//  keep and pass on addresses instead of paths.
//

import Foundation

struct RemoteAddress: Hashable {
    /// "https://host:port" without a trailing slash; "" = configured endpoint.
    var server: String
    /// Decoded path.
    var path: String

    init(server: String = "", path: String) {
        self.server = server
        self.path = path
    }

    /// Parse what libfdp accepts: URL or path.  A query or fragment is dropped,
    /// as in libfdp's Location::parse.
    init(_ text: String) {
        let schemes = ["https://", "http://", "davs://", "dav://", "root://", "roots://"]
        guard let scheme = schemes.first(where: { text.hasPrefix($0) }) else {
            self.init(path: text)
            return
        }
        let rest = text.dropFirst(scheme.count)
        let host = rest.prefix { $0 != "/" }
        let path = rest.dropFirst(host.count).prefix { $0 != "?" && $0 != "#" }
        let webdav = ["davs://": "https://", "dav://": "http://"][scheme] ?? scheme
        self.init(server: webdav + host, path: path.isEmpty ? "/" : String(path).removingPercentEncoding ?? String(path))
    }

    /// With an explicit server: the percent-encoded URL; else the path as is.
    var text: String { server.isEmpty ? path : server + RemoteAddress.encode(path) }

    var name: String { (path as NSString).lastPathComponent }

    var parent: RemoteAddress {
        let p = (path as NSString).deletingLastPathComponent
        return RemoteAddress(server: server, path: p.isEmpty ? "/" : p)
    }

    func child(_ name: String) -> RemoteAddress {
        RemoteAddress(server: server, path: path.hasSuffix("/") ? path + name : path + "/" + name)
    }

    /// The same place as a bare path if its server is the configured one.
    func relative(to configured: String) -> RemoteAddress {
        server.caseInsensitiveCompare(RemoteAddress(configured).server) == .orderedSame ? RemoteAddress(path: path) : self
    }

    static func encode(_ path: String) -> String {
        var allowed = CharacterSet(charactersIn: "/-_.~")
        allowed.formUnion(CharacterSet(charactersIn: "a"..."z"))
        allowed.formUnion(CharacterSet(charactersIn: "A"..."Z"))
        allowed.formUnion(CharacterSet(charactersIn: "0"..."9"))
        return path.addingPercentEncoding(withAllowedCharacters: allowed) ?? path
    }
}
