# Download prerequisite

The only executor request attempted to Hugging Face was:

```text
GET https://huggingface.co/api/models/HuggingFaceTB/SmolLM2-135M-Instruct
URLError: Tunnel connection failed: 403 Forbidden
```

The selected environment reported an enforced restricted network policy without
`huggingface.co`. No model weights were downloaded, no alternate route was used,
and no denied model request was retried. This was a destination-policy denial,
not an auto-review permission rejection. The research browser's ability to read
public documentation does not grant the executor download access.

The parent task identified the supported workflow: Settings > Codex Cloud >
Environments > edit FindingNemo > Additional allowed domains > Save/test/Republish.
Start a new task using the updated environment. Existing task policy should not
be assumed to change automatically.

Hugging Face's current [official download documentation](https://huggingface.co/docs/hub/models-downloading#downloading-behind-a-proxy-or-firewall)
lists these explicit HTTPS/443 hosts for restricted networks:

```text
huggingface.co
cas-server.xethub.hf.co
cas-server.xethub-eu.hf.co
transfer.xethub.hf.co
transfer.xethub-eu.hf.co
us.aws.cdn.hf.co
us.gcp.cdn.hf.co
cdn-lfs-us-1.hf.co
cdn-lfs-eu-1.hf.co
```

This list is documentation-backed, retrieved October 31, 2026. It is **not** a list
of hosts actually contacted or denied in this executor. Actual regional routing
can use a subset. No wildcard domain grant is requested. The documentation also
provides a current machine-readable endpoint list at
`https://huggingface.co/.well-known/meta.json`.

After configuration approval and startup, verify the current policy with the
supported environment status tool, then try the pinned download normally through
the inherited proxy and CA trust. If another host is denied, retain its exact
request and resolve the configuration rather than changing routes, disabling TLS,
using a mirror, or switching executors to evade the denial. No paid API or new
credential is needed by the prepared public-model loader.
