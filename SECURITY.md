# Security

No network calls, telemetry, macros, scripts, rendering, model downloads or remote
resource fetching occur during processing. Source text is data. Unknown formats,
invalid encoding, unsafe YAML and unsupported configuration fail explicitly.

Phase 1 is an in-process local SDK. Input/output limits are not an OS sandbox or a
hard time/memory deadline. Public service isolation/auth/rate limits are pending;
do not expose this SDK as an unrestricted upload service. Applications must treat
returned Markdown/HTML as untrusted data before rendering. Metadata can contain
source text; the SDK does not log it automatically.

Do not commit secrets or private documents. Report security issues privately to the
repository owner through the repository host's private vulnerability reporting
feature when configured. Until a public repository/contact exists, no public
security reporting address is claimed. Do not post sensitive exploit material in
public issues. Rotate any exposed credentials outside this SDK.
