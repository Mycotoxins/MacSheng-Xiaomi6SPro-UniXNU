// SPDX-License-Identifier: MIT
import Darwin
import Foundation

let domain = "com.apple.inputsources" as CFString
let key = "AppleEnabledThirdPartyInputSources" as CFString
let id = "com.tencent.inputmethod.wetype"
let mode = id + ".pinyin"
let wanted: [[String: String]] = [
    ["Bundle ID": id, "Input Mode": mode, "InputSourceKind": "Input Mode"],
    ["Bundle ID": id, "InputSourceKind": "Keyboard Input Method"]
]
typealias Entries = [[String: Any]]
func equal(_ lhs: [String: Any], _ rhs: [String: Any]) -> Bool {
    NSDictionary(dictionary: lhs).isEqual(to: rhs)
}
func missing(_ entries: Entries) -> [[String: String]]? {
    let known = entries.filter { ($0["Bundle ID"] as? String) == id || ($0["Input Mode"] as? String) == mode }
    guard known.allSatisfy({ row in wanted.contains(where: { equal($0, row) }) }) else { return nil }
    return wanted.filter { row in !known.contains(where: { equal(row, $0) }) }
}
func stop(_ message: String) -> Never {
    fputs(message + "\n", stderr)
    exit(1)
}
let args = Array(CommandLine.arguments.dropFirst())
if args == ["--self-test"] {
    let other = ["Bundle ID": "example.ime", "InputSourceKind": "Keyboard Input Method"]
    precondition(missing([other])?.count == 2)
    precondition(missing([other, wanted[0]])?.count == 1)
    precondition(missing([other, wanted[0], wanted[1]])?.isEmpty == true)
    precondition(missing([["Bundle ID": id, "InputSourceKind": "Unexpected"]]) == nil)
    print("WeType registration checks passed")
    exit(0)
}
guard args == ["--check"] || (args.count == 2 && ["--apply", "--rollback"].contains(args[0]))
else { stop("Usage: register-wetype --check | --apply BACKUP.plist | --rollback BACKUP.plist") }
let attrs = try FileManager.default.attributesOfItem(atPath: "/dev/console")
guard geteuid() != 0, (attrs[.ownerAccountID] as? NSNumber)?.uint32Value == geteuid()
else { stop("Run this as the active desktop user, not with sudo.") }
if args[0] != "--rollback" {
    let url = URL(fileURLWithPath: "/Library/Input Methods/WeType.app", isDirectory: true)
    guard Bundle(url: url)?.bundleIdentifier == id else { stop("Install the official WeType application first.") }
}
guard CFPreferencesSynchronize(domain, kCFPreferencesCurrentUser, kCFPreferencesAnyHost)
else { stop("Could not read current preferences.") }
func current() -> (Bool, Entries) {
    guard let raw = CFPreferencesCopyValue(key, domain, kCFPreferencesCurrentUser, kCFPreferencesAnyHost)
    else { return (false, []) }
    guard let rows = raw as? Entries else { stop("Unexpected preference type; no changes made.") }
    return (true, rows)
}
func write(_ entries: Entries?) {
    CFPreferencesSetValue(key, entries.map { $0 as CFArray }, domain, kCFPreferencesCurrentUser, kCFPreferencesAnyHost)
    guard CFPreferencesSynchronize(domain, kCFPreferencesCurrentUser, kCFPreferencesAnyHost)
    else { stop("Preference synchronization failed.") }
    let (present, found) = current()
    guard present == (entries != nil), NSArray(array: found).isEqual(to: entries ?? [])
    else { stop("Preference readback did not match; inspect the saved backup.") }
}
let (present, old) = current()
if let effective = CFPreferencesCopyAppValue(key, domain) {
    guard let rows = effective as? Entries, NSArray(array: rows).isEqual(to: old)
    else { stop("Different effective preference; no changes made.") }
}
if args[0] == "--rollback" {
    let data = try Data(contentsOf: URL(fileURLWithPath: args[1]))
    let input = try PropertyListSerialization.propertyList(from: data, options: [], format: nil)
    guard let backup = input as? [String: Any], let wasPresent = backup["present"] as? Bool,
          let prior = backup["previous"] as? Entries, let added = backup["added"] as? Entries,
          let expected = missing(prior), !expected.isEmpty,
          NSArray(array: expected).isEqual(to: added), NSArray(array: old).isEqual(to: prior + added)
    else { stop("Registration no longer matches this backup; no rollback performed.") }
    write(wasPresent ? prior : nil)
    print("Restored the previous registration.")
    exit(0)
}
guard let add = missing(old) else { stop("Existing WeType entries conflict; no changes made.") }
print("WeType entries missing: \(add.count)")
guard args[0] == "--apply", !add.isEmpty else { exit(0) }
let data = try PropertyListSerialization.data(
    fromPropertyList: ["present": present, "previous": old, "added": add],
    format: .binary, options: 0)
let fd = open(args[1], O_WRONLY | O_CREAT | O_EXCL, 0o600)
guard fd >= 0 else { stop("Could not create a new private backup; no changes made.") }
let file = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
try file.write(contentsOf: data)
try file.synchronize()
try file.close()
let (stillPresent, stillOld) = current()
guard stillPresent == present, NSArray(array: stillOld).isEqual(to: old)
else { stop("Preferences changed during backup; no changes made.") }
write(old + add)
print("WeType registration added. Select it from the input menu.")
