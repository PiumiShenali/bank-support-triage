# Demo script (aim for 4 minutes 30 seconds; the limit is 5)

Have the endpoint and app deployed, and the commands ready in a terminal.

| Time | Show | Say, in your own words |
|---|---|---|
| 0:00-0:30 | Architecture diagram | The problem, the two AI models and what each one does |
| 0:30-1:15 | Pipeline graph, then the approved version in the registry | Three release criteria, and why fraud recall matters more than accuracy |
| 1:15-1:40 | The GitHub Actions run | Deployment is separate, and only an approved package is accepted |
| 1:40-2:15 | `bash scripts/verify-inference.sh` | The signed call works, the unsigned call gets 403, and `modelVersion` matches the approved one |
| 2:15-3:10 | `bash scripts/submit.sh events/message-pii.json` | The routing, the handover note, and personal data replaced by labels |
| 3:10-4:10 | `submit.sh` in `unsafe_output` or `bedrock_unavailable` mode (deploy it just before, or pause the recording) | The fault is injected on purpose. Unsafe text is withheld, or routing continues with the fixed note |
| 4:10-4:30 | Evidence index | Where the remaining evidence is |
