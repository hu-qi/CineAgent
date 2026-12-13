# ADR 001 — Runtime and model contracts

Status: implemented against public docs, not live-verified.

openJiuwen v0.1.22 (official release list): https://github.com/openJiuwen-ai/agent-core/releases/tag/v0.1.22
ReAct and LocalFunction example: https://github.com/openJiuwen-ai/agent-core
Skills documentation: https://github.com/openJiuwen-ai/agent-core/blob/develop/docs/en/2.Development%20Guide/Advanced%20Usage/Skills%20and%20System%20Operations.md

The official Agent Skills guide (https://github.com/openJiuwen-ai/agent-core/blob/develop/docs/en/2.Development%20Guide/Advanced%20Usage/Agent%20Skills.md) separates native register_skill from system-operation tools. The adapter calls native register_skill and supplies a conversation_id, but mounts only read_skill and submit_film (no filesystem or shell). Native registration and actual invocation remain live-unverified. Workflow is the explicit application state machine. Package installation was blocked by DNS/network in the development sandbox. Real LLM credentials were not provided.

Xing official: https://www.teleai.com.cn/doc/Im4Zp3LRtbMvyY8RiuUY/dRRAI3tnr4szrwlEF3bn (updated 2026-12-10). Product Xing-Video2.0, request model Xing-Video2.1, 5–15 seconds, 480P/720P, submit /v1/services/aigc/video-generation/video-synthesis, poll /v1/tasks/{task_id}, signed download path prefix per docs. Use explicit prompt, no unsupported negative_prompt field. No remote cancellation claimed.

Seedance public API: https://docs.volcengine.com/docs/ark/create-video-generation-task-api?lang=zh and https://docs.volcengine.com/docs/ark/get-video-generation-task-api?lang=zh . Configurable model ID required. Text content task, GET status, returned content.video_url. 480p; 15–30s app lengths. Provider account availability and actual model capability need live verification.

Conservative handling: no automatic paid submission retries. Persist remote IDs, submission attempts, plan hash; uncertain submissions stop. Resume of known remote IDs polls/downloads existing jobs, with explicit plan re-confirmation; unknown IDs stop for console reconciliation. Cancellation is local-only. No unrestricted media URL downloads. Single worker only; production auth, global quotas and job reconciliation still required.
