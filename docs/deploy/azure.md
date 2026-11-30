# Azure Functions recipe

The adapter in deploy/azure-functions/function_app.py uses AsgiFunctionApp with
function-key authentication and the same engine. It restricts processing to lightweight
text formats, 2 MiB input, 20-second worker deadline and one concurrent request.
Install the built wheel with `[api,azure]`, copy function_app.py/host.json to the Function
app root, and use a supported Python 3.11+ Linux worker. Set CHUNKFORGE_API_TOKEN for
additional application authentication. Never commit keys in local.settings.json.

This recipe uses bounded process execution, not a native filesystem sandbox, because
managed Functions may not permit bubblewrap/user namespaces. Office/PDF/media/OCR are
not allowed by its server format policy. Use the native sandbox/container recipe for
those formats. Semantic/advanced assets/providers are not configured. No cloud account,
resource, deployment or billing setting was changed or tested in this workspace.

Set FUNCTIONS_REQUEST_BODY_SIZE_LIMIT below the platform ceiling, accounting for
multipart overhead (for example 2300000 bytes here). Platform ceilings and plan timeouts
change: verify your plan against the official [hosting limits](https://learn.microsoft.com/en-us/azure/azure-functions/functions-scale)
and [application settings](https://learn.microsoft.com/en-us/azure/azure-functions/functions-app-settings)
before deployment. Keep our synchronous deadline below the hosting HTTP limit. Large
models have cold-start/memory costs; prefer container hosting for those workloads.
No permanently free Azure hosting is promised.
