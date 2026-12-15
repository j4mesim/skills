# Flutter

Flutter is my trial default for new UIs (since 2026-11; see `software-craft`). Cross-language rules: `software-craft`.

## Platforms

- Support and test **Android, Linux desktop and web**. iOS: don't rule it out (no device to test on yet).
- Web renders on a canvas: fine for app-like tools, weaker for text-heavy or SEO pages; say so if a project is the latter.

## Layout

- `lib/main.dart` wires the app: builds the real clients and passes them in. Nothing else constructs transports.
- `lib/features/<feature>/` per feature: `<feature>_client.dart` (the API), `<thing>_screen.dart` (screens), `widgets/` (small widgets, one per file), `rpc/` (generated protobuf code, never edited).
- Shared transport in `lib/rpc/` (e.g. `ProtobufRpcClient`).
- Small, focused widgets; extract a widget rather than growing a `build` method.

## API clients

- **Connect-RPC with binary protobuf** (`application/proto`, `connect-protocol-version: 1`), per my protobuf-by-default rule. Generated code from `protoc_plugin`; pin `protobuf` and `protoc_plugin` exact versions together.
- A feature client wraps the generated service API and returns **domain classes, not protos**: `TrackedRoot.fromProto(...)` parses at the edge and throws on missing required fields (parse, don't validate).
- The service path is a `static const` on the client, defined once.
- A `factory X.connect()` builds the client on the default transport; the constructor takes the generated API so tests can pass a fake.
- Config via `--dart-define` (`String.fromEnvironment`), failing loudly when missing (`RPC_BASE_PATH must be set`); no silent defaults.

## Widgets and state

- **Dependency injection:** screens take their clients through the constructor (`required this.trackedRootsClient`); they never build one.
- **Four distinct async states**, never collapsed: loading (neutral spinner), load error (error styling, icon, message, **Retry**), empty (calm empty state), loaded. A slow, down and empty server must not look alike.
- After every `await` in a `State`, check `if (!mounted) return;` before `setState`.
- Dispose every controller you create (`TextEditingController`, ...) in `dispose()`.
- Guard re-entrant actions with a flag (`if (_picking) return;`) and reset it in `finally`.
- Theme: Material 3, `ColorScheme.fromSeed`.

## Tooling

- Lints: `flutter_lints` via `analysis_options.yaml`; keep the analyzer clean.

## Open (decide when a project needs it)

- State management beyond `setState` (Riverpod, Bloc, signals...): none chosen yet.
- Modeling the four states as one sealed type instead of separate `_loading`/`_error` fields.
- Routing, testing conventions (widget vs golden tests), offline/sync patterns.
