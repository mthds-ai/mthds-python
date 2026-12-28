# MTHDS protocol & runners

The `mthds` package is the Python client for the open-source `pipelex-api` runner — and, more generally, any server that speaks the [MTHDS Protocol](https://mthds.ai). One abstraction, `MTHDSProtocol`, mirrors the standard's required routes; `MthdsAPIClient` implements it over HTTP, along with the protocol's optional blob routes for sending a method's files by hash. It is **protocol-only** — the durable run lifecycle (polling a run to completion by id) is a hosted-API extension that lives in `pipelex-sdk` (`PipelexAPIClient`), built on this base.

## Package layout

The protocol contract and its implementations live in separate packages:

- `mthds/protocol/` — the MTHDS Protocol itself: `protocol.py` (the `MTHDSProtocol` interface), `models.py` (the run/discovery wire models — `RunResultExecute`, `RunResultStart`, `ModelDeck`, `ValidationReport`, `VersionInfo` — and those of the optional blob routes, `BlobRef`, `MissingBlobsRequest`, `MissingBlob`, `UploadTarget` and `MissingBlobsResult`), `pipe_io_contracts.py` and `input_form.py` (the two validate artifacts the standard owns — see [The validate artifacts](#the-validate-artifacts-pipe_io_contracts-and-input_form) below), `absence.py` (the document that stands for an absent value — see [The absence document](#the-absence-document) below), `method_files.py` (the catalog serialization of a stored method's source — see [The catalog serialization](#the-catalog-serialization-method_files) below), `options.py` (the run-source argument surface — see [Run sources: what may be combined](#run-sources-what-may-be-combined) below), `exceptions.py` (`PipelineRequestError`, the root of every request error, which carries its failure as a problem), `problem/` (the problem document and the core error registry — see [Errors: every failure is a problem](#errors-every-failure-is-a-problem) below), and the protocol's domain shapes — `concept.py`, `stuff.py`, `working_memory.py`, `pipe_output.py`, `pipeline_inputs.py` (the abstract, non-Dict base models the protocol is defined in terms of).
- `mthds/runners/` — every runner implementation, one subpackage per runner:
    - `api/` — the API runner: `client.py` (`MthdsAPIClient`, one file with its helpers), `models.py` (the Dict-serialized wire models — `DictStuffAbstract`, `DictWorkingMemoryAbstract`, `DictPipeOutputAbstract`, `DictRunResultExecute` — the runners' concrete JSON materialization of the protocol's domain shapes), `exceptions.py` (`ApiResponseError` for an answer that is a failure, `ApiTransportError` for a request that got no answer, `ClientNotConfiguredError`, `BlobUploadError` for a blob upload a target refused or that got no usable answer, and the protocol's 202-degrade error, `RunStillRunningError`), `problem.py` (how an httpx answer, or the lack of one, reads as a problem — see [Errors: every failure is a problem](#errors-every-failure-is-a-problem) below), `user_agent.py` (the `User-Agent` builder and `AppInfo` — see [Client identification](#client-identification-user-agent) below).
    - `pipelex/runner.py` — `PipelexRunner`, the local runner that shells out to the `pipelex` CLI.
    - `types.py` — `RunnerType`.

## Configuration

One URL, one key:

| Setting | Env var / config key | Default |
| --- | --- | --- |
| API base URL (host only, no path) | `MTHDS_BASE_URL` | `http://localhost:8081` |
| API key | `MTHDS_API_KEY` | — |

The client composes every endpoint as `{MTHDS_BASE_URL}/v1/{endpoint}`. It defaults to a local `pipelex-api` runner (`http://localhost:8081`), but the same paths work against any remote MTHDS-Protocol server; server-specific extensions are detectable via the `version()` handshake. Config lives in `~/.mthds/config` (the same file the `mthds` CLI reads/writes) — keys `MTHDS_BASE_URL` / `MTHDS_API_KEY`.

## The protocol surface (works on any runner)

`MTHDSProtocol` has one method per required route — `execute`, `start`, `validate`, `models`, `version`:

```python
from pathlib import Path

from mthds.method_tree.lister import list_method_tree
from mthds.runners.api.client import MthdsAPIClient

async with MthdsAPIClient() as client:
    # The method travels as `files`, its whole tree: list it from disk, and the client picks
    # each entry's form, inline or by hash (see "Sending a method" below)
    files = await client.prepare_files(list_method_tree(Path("my_method")))

    # Synchronous execution — the full output comes back in the response
    result = await client.execute(files=files, inputs={"topic": {"concept": "Text", "content": "owls"}})
    print(result.pipeline_run_id)  # the protocol's two base fields...
    print(result.pipe_output)
    # anything else the server returned (run state, timestamps, output naming)
    # is an implementation extension — preserved in result.model_extra

    # Validation (dry-run included) — 200-diagnostic: read the verdict from the body
    report = await client.validate(files)
    if report.is_valid is True:
        ...  # ValidationReport — structural artifacts ride model_extra
    else:
        for item in report.errors:  # InvalidValidationReport — one ProblemItem per fault
            print(item.code, item.detail, item.location)  # code, detail, params, location, suggested_fix typed
    for warning in report.warnings:  # both arms carry advisory warnings, in the same item schema
        print(warning.code, warning.detail)
    # `validate()` returns the protocol-neutral ValidationResult. pipelex-sdk's PipelexAPIClient
    # narrows the same 200 body to typed PipelexValidationReport / PipelexInvalidReport (structural
    # artifacts, typed locators like `source` / `pipe_code`, `rendered_markdown`).
    # An invalid bundle is a 200 InvalidReport, NOT a 422; non-2xx (request-shape 422,
    # auth, 5xx) means no verdict could be produced and raises ApiResponseError.
    # Server-specific extension args ride `extra` — e.g. a server may accept
    # validate(files, extra={"render": ["markdown"]}) to add a Markdown rendering of the
    # verdict to the body. The local PipelexRunner instead raises PipelexRunnerError on an
    # invalid bundle (the CLI's exit code).

    # Discovery
    deck = await client.models()  # optionally client.models(ModelCategory.LLM)
    info = await client.version()  # {protocol_version, runner_version, blob_store} + server-specific extensions (info.model_extra)
```

`execute` may raise `RunStillRunningError` if a server answers 202 (the protocol's optional async degrade) — the run keeps executing server-side, this client does not follow it, and the error carries `client.follow_failed` with `run_id`, `retry_after_seconds`, and `location`. Every failure, on any route, raises a `PipelineRequestError` carrying a problem (see [Errors](#errors-every-failure-is-a-problem) below). `execute` answers with `RunResultExecute` (`pipeline_run_id` + `pipe_output`, both present — a completed run has output); `start` answers with `RunResultStart` (`pipeline_run_id` only). Both are extension-open on the response side.

`models` answers with a `ModelDeck`, whose `models[]` entries carry a `name` and a `type`, the entry's category; a runner's own routing metadata (aliases, fallback chains) rides `model_extra`. The protocol's categories are the language's settings families — `llm`, `extract`, `img_gen`, `search`, `judgment`, and, since protocol `2.1.0`, `transcription` (`TranscriptionSetting`, served to `PipeTranscribe`) and `speech_gen` (`SpeechGenSetting`, served to `PipeSpeechGen`) — and `ModelCategory` carries them. The deck is read openly, as the protocol's reader rule requires ("A client reading a model list MUST NOT fail it because an entry carries a category it does not recognize; it keeps that entry with its raw value or leaves it out."): a category this package knows reads as its `ModelCategory` member, and one it does not, which a runner of a later protocol minor may report, keeps its raw string, so a consumer handles a `str` `type` instead of the whole call failing. The `category` filter stays closed: a runner answers a category it does not define with a `422`, raised as `ApiResponseError`.

The Dict wire models are extension-open at every level, matching the protocol's OpenAPI spec (which declares `pipe_output` as an open object). Base fields are typed; anything more a runner returns rides `model_extra`. The hosted `pipelex-api` runner dumps its full `PipeOutput` — per-stuff `stuff_code` / `stuff_name`, pipe-output `graph_spec` / `tokens_usages` / `working_memory_raw` and assembly errors — and all of it is preserved. The openness stops at a stuff's `concept`, which is the concept's ref string and nothing else: `DictStuffAbstract.concept` is a `str`, and a body whose stuff carries the concept object in its place fails validation at that stuff's `concept`. The local `PipelexRunner` holds the working memory the CLI writes to the same rule, passing each stuff's `concept` through rather than reducing whatever it finds, so a stuff with no concept or with the concept object is refused there too. That is the standard's wire form, and the hosted runner emits it — `tests/fixtures/hosted_run/` holds a working memory the hosted plane really delivered, and the suite parses it. `DictStuffAbstract.concept_ref` returns the same string.

On the producing side the protocol's own domain shapes say the same thing, and say it once: `ConceptAbstract` carries the reference alone (`code` + `domain_code`, with `concept_ref` joining them), and `StuffAbstract` serializes its `concept` field through that property, so every dump of a stuff emits `{"concept": "<domain>.<Code>", "content": …}` without a runner having to remember to reduce it. That is the standard's rule — a concept's definition (its description, its structure, what it refines, any runtime class name) belongs to the library the method loads and never travels beside a stuff, per the "Stuffs on the Wire" section of the [CLI I/O contract](https://mthds.ai/latest/spec/cli-io-contract/). A runtime that needs more of the definition in memory declares it on its own `ConceptAbstract` subclass, where it stays out of the wire form. Two consequences are worth naming. The crate key for a concept a dependency contributes is `<package_address>::<domain>.<Code>`, and the protocol model holds no declaring package address, so producing that form is a subclass's business — it overrides `StuffAbstract.serialize_concept` under that name, since a second `field_serializer` for the field under any other name is a class-definition error and a serializer re-annotated onto the field is ignored silently. Which override point a runtime picks decides what this SDK's own output path emits, since `DictRunResultExecute.from_pipe_output` reduces a stuff by `concept_ref` rather than through the serializer: a `concept_ref` override reaches it, a `serialize_concept` override does not. And the dump is one-way: these shapes are strict, so a stuff, a working memory or a pipe output cannot be validated back from what it dumped, the definition such a parse would need being precisely what no longer travels. A consumer that re-validated a dump resolves the concept by ref through the library the method loads instead, as the input side already does; the `Dict` wire models above are the other way to read one back, since they take the concept as its ref string and never ask for its definition.

### Sending a method: `files`, inline or by hash

Since MTHDS Protocol 1.0.0 a run or a validation carries its method as `files`: the method's whole tree, as a map from each tree path to a file entry (see [A tree in transit](./method-tree.md#a-tree-in-transit-the-file-entry)). `execute`, `start` and `validate` take it by name, typed `MethodFiles` (`mthds.method_tree.file_entry`), and inline `mthds_contents` is gone from the protocol and from this client. An entry is the file's text, its bytes as a `Base64FileEntry`, or a `HashFileEntry` naming bytes the runner already holds. An empty map is refused before any request is sent, since a method tree holds at least one file. A run names `pipe_code`, `files` or an extension arg; given `files` and no `pipe_code`, the runner runs the method's main pipe.

`prepare_files(tree)` builds the map from a tree listed with `list_method_tree`, and `prepare_files_from_contents(contents)` from bytes already at hand, keyed by tree path. Both follow one rule:

- A tree whose inline map is at most `inline_max_bytes` travels inline whole, with no round trip: text as text, any other bytes as Base64. The map is measured as the request spends it, written as JSON with no whitespace, in UTF-8, so a text entry counts with its escapes and a Base64 entry as its encoded text, about a third more than the file's bytes; that is how the hosted Pipelex API counts its inline limit. The default is `DEFAULT_INLINE_TREE_MAX_BYTES`, 256 KiB, so a binary file just under 256 KiB already travels by hash.
- A larger tree asks `version()` first, and a runner whose `VersionInfo.blob_store` is false gets it inline anyway.
- Otherwise the client asks `missing_blobs` which blobs the runner lacks, naming the tree's digest so that a runner holding the whole tree can answer at once, uploads each missing blob once, a bounded number at a time, and sends every file by hash. A second run of an unchanged method therefore uploads nothing.

The protocol leaves the choice between an inline entry and a hash entry to the sender and names no threshold, so 256 KiB is this client's own policy, the one the hosted Pipelex API asks its senders to use; a caller facing a runner with stricter limits passes its own `inline_max_bytes`. `prepare_files` reads each file when it needs it, at most once, and checks the bytes against the hash the listing recorded, raising `TreeSourceError` when a file changed after the tree was listed, so what travels is always the tree the digest names. Reading, hashing and encoding run in a thread, off the event loop.

The two optional blob routes are methods of their own, for a sender that manages its blobs itself:

- `missing_blobs(blobs, digest=None)` posts a `MissingBlobsRequest` to `/v1/blobs/missing` and answers with a `MissingBlobsResult`: every blob the runner lacks, each with an `UploadTarget` (`method`, `url`, `headers`). A runner that serves no blob routes answers non-2xx, raised as `ApiResponseError`. The route lists only blobs of the request, so an answer naming another, by its hash or its size, is not the route's answer: it raises `ApiResponseError` carrying `client.response_unreadable`, and nothing is uploaded.
- `upload_blob(blob, data)` sends the bytes to that target. The target is the runner's choice and may be another server, such as an object store behind a presigned URL, so the request carries exactly the target's headers and nothing of this client's: neither the API key nor the `User-Agent` goes with it. A `412` from a create-only target, one whose headers carry `If-None-Match`, means the bytes are already stored and counts as uploaded. Bytes that are not the named blob, by hash or by size, are refused before anything is sent. Any other non-2xx raises `BlobUploadError` (`mthds.runners.api.exceptions`), a `PipelineRequestError` carrying the problem the target's answer reads as (see [Errors](#errors-every-failure-is-a-problem) below) beside `sha256`, `status`, `status_text`, `response_body` and `upload_url`, the last without its userinfo, query or fragment, since a presigned query is itself the permission to write and a `user:password@` is a credential. For the same reason the message never quotes the target's body, as the TypeScript client never quotes it: an object store's refusal, such as S3's `SignatureDoesNotMatch`, echoes the key id, the signature and the presigned query it checked, so the body reaches neither the message nor the problem, and only `response_body` keeps it. An upload that gets no usable answer, because no connection opened, none came back in time, the connection was lost or the body cannot be decoded, raises `BlobUploadError` too, its `status`, `status_text` and `response_body` `None`, as the TypeScript client's carries no status then. It reads as a request that creates nothing does, `client.unreachable` naming the target as `upload_url` shows it, or `client.timeout`, since a blob is named by its bytes and storing it twice is harmless, so its upload is safe to repeat. A malformed target raises it carrying `client.response_unreadable`, naming the `200` of the `missing_blobs` answer that named it, since no repeat changes it: one that is no URL the client can send to, such as one whose port is no number or whose scheme is neither `http` nor `https`, and one with a header the client cannot write, a value not in ASCII or one holding a line break, which h11 refuses before writing a byte, rather than reading as a retryable `client.unreachable`. Its headers are never quoted, since they may carry credentials, and the refusal of a header is not chained as the error's cause, since h11's words quote the header's value.

A run whose files map breaks no other rule of the method tree but names a hash the runner does not hold is answered with a `422` carrying `request.blobs_missing`, raised as `ApiResponseError` with each hash the runner lacks on `exc.problem.params.missing_blobs`.

### Errors: every failure is a problem

Every failure of every route of the API runner, `MthdsAPIClient`, raises a `PipelineRequestError` (`mthds.protocol.exceptions`), and every one carries the failure on `exc.problem` as the protocol's problem document under a registered code, so `except PipelineRequestError` catches every failure of a call and a program branches on one shape. The local `PipelexRunner` does not follow this yet: it shells out to the `pipelex` CLI without reading its errors, and raises its own `PipelexRunnerError`, which carries no problem, or `NotImplementedError` for a route the CLI does not serve. The problem is the runtime's own when it answered with one, and otherwise the one the client states from the [core error registry](versioning.md#the-error-registry-follows-the-standards-releases) for what it met:

| What the client met | Raised as | `problem.code` |
| --- | --- | --- |
| An answer whose body is a problem document | `ApiResponseError` | the runtime's code, as sent |
| A `5xx` whose body is no problem document, on `/execute` or `/start` | `ApiResponseError` | `client.outcome_unknown`, since a gateway or a proxy may have answered in front of a run that started |
| A non-2xx whose body is no problem document, with a status exactly one core code carries and a caller can state | `ApiResponseError` | that code, today `request.method_not_allowed` for `405` and `runtime.unavailable` for `503` |
| Any other answer that is no problem document, such as a proxy's HTML page or a framework's `{"detail": ...}` | `ApiResponseError` | `client.response_unreadable`, naming the status |
| A success whose body is not the route's answer, a body whose bytes are not UTF-8 or holding the constants `NaN` or `Infinity` included, on a route that creates nothing; a success body is decoded from its bytes as `Response.json()` decodes it, within Python's own limits rather than a problem's, so that an output nested deeper than `MAX_BODY_NESTING` or holding an integer past the range of a double reads whole, and its numbers stay as written, so that a pipe output's `10.0` stays a float | `ApiResponseError` | `client.response_unreadable`, naming the status |
| A success whose body is not the route's answer, on `/execute` or `/start`, an answer to either whose `pipeline_run_id` is empty included | `ApiResponseError` | `client.outcome_unknown`, since the runtime accepted the request and the run may exist, naming the run in its parameters and as its `pipeline_run_id` when the body gives the run's id as a non-empty string |
| A `202` on `/execute` naming its run | `RunStillRunningError` | `client.follow_failed`, naming the run in its parameters and as the problem's `pipeline_run_id`, since the run exists |
| A `202` on `/execute` naming no run | `ApiResponseError` | `client.outcome_unknown`, since the runtime accepted the request and the run may exist under an id the client never learned |
| No request left: no connection opened, a proxy refused it, or httpx refused to write the request | `ApiTransportError` | `client.unreachable`, naming the base URL without its userinfo, query and fragment |
| No answer in time on a route that creates nothing | `ApiTransportError` | `client.timeout`, naming the time limit |
| A request to `/execute` or `/start` left and no answer came back | `ApiTransportError` | `client.outcome_unknown`, since the run may exist |
| An answer whose body cannot be read, such as one whose content encoding cannot be decoded (a broken gzip stream), whatever its status | `ApiTransportError` | `client.outcome_unknown` on `/execute` or `/start`, since the request left and the run may exist, and `client.unreachable`, naming the base URL without its userinfo, query and fragment, on any other route, as for a connection lost after the request left |
| An argument refused before any request left | `PipelineRequestError` | `client.argument_invalid`, naming the argument and the reason |
| An upload target that answers non-2xx, other than a create-only target's `412` | `BlobUploadError` | the target's own code when its body is a problem document, such as a runner's `PUT /blobs/{sha256}` refusal, else the one its status names, as for any answer that is no problem document |
| An upload that got no usable answer: no connection opened, none in time, a connection lost, or a body that cannot be decoded | `BlobUploadError` | `client.unreachable`, naming the target without its userinfo, query and fragment, or `client.timeout`, as on a route that creates nothing, since a blob is named by its bytes and its upload is safe to repeat |
| A malformed upload target: no URL the client can send to, or a header it cannot write, such as a value not in ASCII or holding a line break | `BlobUploadError` | `client.response_unreadable`, naming the `200` of the `missing_blobs` answer that named it |
| A `missing_blobs` answer naming a blob the request did not list, by its hash or its size | `ApiResponseError` | `client.response_unreadable`, naming the status, as for any success whose body is not the route's answer |
| No API key or no base URL at construction, an API key holding a character an HTTP header cannot carry, such as a line break or a space at its end, a base URL that makes no valid URL or does not start with `http://` or `https://`, or a `request_timeout_seconds` that is no `int` or `float` (a `bool` or a string such as `"30"` included), or no finite number of seconds a float can hold, never negative, whenever it is set | `ClientNotConfiguredError` | `client.not_configured`, naming the setting, never quoting the key, and the message quotes the base URL without its userinfo, query and fragment |

On a route that creates a run, a `5xx` that is no problem document, such as a gateway's `504` after its own time limit (`{"message":"Endpoint request timed out"}`) or a proxy's `502` page, reads as `client.outcome_unknown` rather than as `runtime.unavailable` or `client.response_unreadable`: the runtime did not word it, so it never invites a repeat, and the run may have started behind whatever answered, so the caller reads the run rather than starting it again. Any other status that is no problem document reads there as it reads on a route that creates nothing, except that a status whose code invites a retry reads as `client.response_unreadable`.

`Problem` (`mthds.protocol.problem.models`) reads the document as the protocol's reader rules ask:

- **As received.** Every member is kept as the runtime sent it, and a member the protocol does not declare, such as a runner's `request_id`, rides `problem.model_extra`; `problem.as_wire()` gives the members back in JSON types. `status` is filled from the answer when the body leaves it out and the answer's status is one HTTP defines, `100` to `599`, and `retry_after` from the `Retry-After` header when the body gives none and its retry verdict is `yes`. The header is read as seconds in ASCII digits, up to `2**53 - 1`, or as an HTTP date in exactly the three forms RFC 9110 (section 5.6.7) has a recipient accept, the IMF-fixdate `Sun, 06 Nov 1994 08:49:37 GMT`, the obsolete RFC 850 form `Sunday, 06-Nov-94 08:49:37 GMT` and the asctime form `Sun Nov  6 08:49:37 1994`; a header the client cannot read, such as one written with other digits, in another date form, naming no real moment or naming a leap second that carries it past the end of the year 9999, gives no delay.
- **Typed where the protocol types it.** `code`, `domain`, `retry`, `next_step`, `params`, `location`, `errors` (a `ProblemItem` per fault, each with its `suggested_fix`) and `pipeline_run_id` are typed. A body whose declared member has the wrong type, such as a `status` written as a string, a `null` member or a code outside the code pattern, is no problem document, and reads as `client.response_unreadable`. JSON is decoded as every reader of the protocol decodes it: the constants `NaN` and `Infinity`, a number past the range of a double such as `1e999`, which would read as an infinity, and a body nesting arrays and objects deeper than `MAX_BODY_NESTING` (512 levels, the body's own object or array included, the limit the TypeScript client pins too, checked before the body is parsed) are not JSON, and an integral number reads as an integer. `problem.as_wire()` writes back every problem read within that limit, where pydantic's own `model_dump` refuses a member nested a few hundred levels deep. Either way a member with no value is left out, never written as `null`.
- **Open for what it does not know.** A domain, a retry verdict, a step kind or a fix's safety the protocol does not list stays the plain string received. `effective_domain` and `effective_step_kind` read such a value by the code's family, as the generated registry declares it: the domain every core code of the family shares, and the step kind every one of them gives to the actor and to any other reader alike, since a reader that does not know a step kind cannot tell whose step it is. A family whose codes differ says nothing a reader can rely on and reads as a family it knows nothing of, `runtime` and `report`; in the core registry `14.0.0` no family shares a step kind, so an unknown step kind always reads as `report`, while `auth`, `account` and `input` share a domain. A retry verdict is never read by the family: `effective_retry` reads one it does not know as `no`, as the protocol requires, so that nothing is repeated on a guess. An item carries no verdict, so `ProblemItem.effective_domain` reads its domain from its code. A fix operation of a kind the protocol does not list reads as `UnknownFixOp`, and `SuggestedFix.is_applicable` is then false.
- **Never repeated on a guess.** This client never repeats a request by itself. `problem.is_retryable` is true only for a retry verdict of `yes`, so a caller that retries does it only then, after `retry_after` seconds when given; `problem.outcome_is_unknown` is true for `outcome_unknown`, where the run may already exist and the caller reads it rather than repeating the call.

The registry's generated module (`mthds.protocol.problem.registry`) gives a constant per core code (`CoreCode`), a typed parameters model per code (`problem.params_as(ModelUnknownParams).model`), and each code's entry (`CORE_CODE_SPECS`). An entry's `tolerable` says whether the output marker `??` turns a failure with that code into an absence. `is_tolerable_code(code, extension_entries)` (`mthds.protocol.problem.tolerance`) asks it from any code: the core registry alone answers for a core code, the entries a runtime passes, a mapping from each extension code to anything with a boolean `tolerable`, answer for theirs, and any other code is not tolerable. `is_batch_stopping_code(code, extension_entries)`, in the same module, asks an entry's `stops_batch` the same way: whether a batch starts no other item once one of its items failed with that code, because what the items draw on, such as a quota, is spent. Only a tolerable code stops a batch, so an extension entry must state both `tolerable` and `stops_batch`. A client states its own problems with `make_client_problem` (`mthds.protocol.problem.client_problems`), which fills the code's sentences from its parameters and picks the step aimed at the client's caller: the actor's for the domains `input` and `runtime`, the other reader's for `method`, `account` and `operator`.

```python
from mthds.protocol.exceptions import PipelineRequestError
from mthds.protocol.problem.registry import CoreCode, ProblemDomain

try:
    result = await client.execute(pipe_code="pitch_product", files=files, inputs=inputs)
except PipelineRequestError as exc:
    print(exc)
    # API POST /v1/execute failed (422): The method names the llm model 'gpt-5.1', which no catalog knows.
    # Next step: Ask the method's owner to name a model that exists in place of 'gpt-5.1'.
    problem = exc.problem
    if problem.effective_domain is ProblemDomain.METHOD:
        for item in problem.errors or []:
            print(item.code, item.detail, item.location)
    elif problem.is_retryable:
        ...  # repeat after problem.retry_after seconds, when given
```

`ApiResponseError` (`mthds.runners.api.exceptions`) keeps the transport's view beside the problem: `status` and `status_text`, `headers` with lower-case names, `response_body` the raw text, `request_url` the URL requested, `api_url` the runner's base URL, and `request_id`, the id to hand to support, which is the problem's own `request_id` member when the runtime sent one and otherwise the answer's `X-Request-ID` header, so that a gateway's page still names the request; the header's id is never added to the problem. `ApiTransportError` keeps `api_url` and `request_url`, and its cause is httpx's own exception. A problem and a message name the base URL without its userinfo, its query and its fragment, so a `user:password@` written in it is never quoted there, while `api_url` and `request_url` keep the URL as configured. `str(exc)` names the request, the status when there was an answer and the problem's `detail`, and every error of this package, from an `ApiResponseError` to a `ClientNotConfiguredError` and the `PipelineRequestError` that `make_argument_invalid_error` raises for a refused argument, ends on the problem's next step on its own line, `Next step: …`; a `RunStillRunningError`'s says to read the run by its id rather than start it again. When the answer's body is not the problem the error carries, such as a gateway's `{"detail":"Not authenticated"}` or a proxy's HTML page, the message also quotes the start of that body on a line of its own, `The server answered: …`, cut at 500 characters, so a person sees what the server said; the problem keeps the registry's words, and `response_body` keeps the body whole. A body that may carry the permission to write a blob is never quoted, as the TypeScript client never quotes it: a success of `POST /v1/blobs/missing`, whether malformed or naming a blob the request did not list, which names each upload target by its URL, whose query, such as a presigned signature, is that permission, and an upload target's refusal, which `BlobUploadError` raises, whose body, such as S3's `SignatureDoesNotMatch`, may echo that signature and query. Such a body reaches neither the message nor the problem, and only `response_body` keeps it. No error keeps the `httpx` request, which carries the API key, so each one pickles and copies like any other `PipelineRequestError`, every subclass of which survives a process boundary as itself, whatever its constructor asks for.

A client built on this one raises its own subclass of `ApiResponseError` by overriding the protected `_raise_api_response_error` seam (below), which receives the problem the answer already reads as and whether that problem is the body's own, and every inherited route then raises it. The shared reading cases in `tests/data/problem-reading-cases.json` pin what every answer reads as, and the TypeScript client in `mthds-js` reads the same file, so the two clients read every answer alike.

### The validate artifacts: `pipe_io_contracts` and `input_form`

Two artifacts of the valid `/validate` report are owned by the standard since `mthds` v0.9.0 — [Pipe I/O Contracts](https://mthds.ai/latest/spec/pipe-io-contracts/) and the [Input-Form Descriptor](https://mthds.ai/latest/spec/input-form-descriptor/) — and this package types them: `mthds/protocol/pipe_io_contracts.py` and `mthds/protocol/input_form.py` mirror those pages exactly, snake_case slot for snake_case slot. Both are **recommended extension fields** of the report, not base fields: the protocol's base did not change, and how a caller asks a runner for the descriptor is implementation-defined (the hosted Pipelex API gates it behind its `views` request extension). They therefore arrive beside the report's typed base fields, and you narrow them by declaring them as typed fields on a model that extends the report — pydantic parses the maps and the discriminated union from the plain annotations, with no adapter machinery (this is exactly how `pipelex-sdk`'s report narrowing consumes them):

```python
from mthds.protocol.input_form import InputForm, ListField
from mthds.protocol.models import ValidationReport
from mthds.protocol.pipe_io_contracts import IOMultiplicity, PipeIOContracts


class ValidReportWithArtifacts(ValidationReport):
    """The valid arm, narrowed: the standard's two artifacts as typed fields instead of `model_extra`."""

    pipe_io_contracts: PipeIOContracts | None = None
    input_form: InputForm | None = None  # served only when the runner was asked for the view


report = await client.validate(files)
if report.is_valid is True:
    narrowed = ValidReportWithArtifacts.model_validate(report.model_dump())
    if narrowed.pipe_io_contracts is not None:
        summarize = narrowed.pipe_io_contracts["legal.summarize_contract"]
        for input_name, slot in summarize.inputs.items():  # a map — the descriptor below carries the order
            print(input_name, slot.concept_ref, slot.presence, slot.multiplicity, slot.item_count, slot.json_schema)
        print(
            summarize.output.concept_ref, summarize.output.presence, summarize.output.optional, summarize.output.multiplicity is IOMultiplicity.SINGLE
        )

    if narrowed.input_form is not None:
        for field in narrowed.input_form["legal.summarize_contract"].fields:  # authored input order
            match field:
                case ListField():
                    print(field.name, "list of", field.item.kind, field.item_count)
                case _:
                    print(field.name, field.kind, field.required, field.gating)
```

What to know about the two modules:

- **They are closed shapes, unlike the report that carries them.** Every model is `extra="forbid"`: a member the standard does not define is version drift and fails the parse, where catching it is cheap. The report itself stays extension-open. The `hints` map on a field descriptor is the one exception, in content only — its shape is a strict flat map of string to string, and unknown keys and unknown intent words inside it are carried through, as the language's content-leniency rule requires.
- **The contract facts are typed slots of the node (MTHDS standard `9.2.0`).** A producer states each contract fact the method authors on the node of the site that declares it: the four numeric bounds, `unit` (the site's effective unit, carried as written) and `aggregate` (`Aggregate`: `sum` or `average`) on a `number` node, `min_length`, `max_length` (non-negative JSON integers, read strictly: never a boolean or a string), `pattern` and `format` on the text kinds, and `examples` (a non-empty list of strings and numbers, never a boolean) on any node. `format` is the closed `ContractFormat`: the language's seven formats (`email`, `uri`, `date-time`, `uuid`, `hostname`, `ipv4`, `ipv6`) and `time`, so a node carrying any other value fails the parse. The models check each slot's own shape and leave the relations between facts, such as contradictory bounds or an example breaking a constraint, to the producer's validation of the method: the descriptor is a presentation view, never a payload judge. A top-level node's `description` is the slot's own when it declares one, and otherwise its concept's.
- **A file node carries its site's file formats (MTHDS standard `11.2.0`).** A `document`, `image` or `audio` node carries `file_formats`, the site's effective list of format tokens in declared order: the site's own list when it declares one, and otherwise its concept's, inherited along `refines`. On a plural slot it rides the `item`, and the output node carries its concept's list, so a consumer can tell that a step writes a Word document before any run. A site with no list has no `file_formats` member, and a file in any format is valid there. The tokens are the closed `FileFormat` of `mthds.protocol.file_formats`, which also gives each token's file class (`FileClass`: `document`, `image`, `audio`) and media types, the first being the one a producer writes in `mime_type` (`FILE_FORMAT_MEDIA_TYPES`), the classes of format each class of site takes (`FILE_CLASS_TAKES`: a document site takes document and image formats), `file_class_takes_format(token, file_class)`, and `file_format_of_media_type(media_type)`, which compares a type and subtype ignoring letter case and parameters and gives `None` for a type no token lists, `application/octet-stream` or no type at all. A renderer maps the tokens to media types to narrow its file picker. A list that is empty, repeats a token, or holds a token the node's file class does not take, such as `mp3` on a `document` node, fails the parse; whether a list narrows its concept's is the producer's validation. The generated JSON Schema states the same rule, so the OpenAPI artifact a server publishes from these models offers no list the parse would refuse: `file_formats` is optional and never `null`, holds at least one token, each once, and its tokens are an enum of the formats the node's own file class takes, document and image formats on a `document` node, image formats on an `image` node and audio formats on an `audio` node.
- **An `enum` node carries its options' words beside `choices`.** `EnumField.choices` stays the list of values a renderer can rely on alone. `options`, present only when at least one option carries a `label`, a `description` or a `tone`, holds one closed `ChoiceOption` per value of `choices` in the same order, with `tone` the closed `OptionTone` (`positive`, `caution`, `negative`, `neutral`; an option without one reads as neutral). An `options` list that does not follow `choices`, or whose options carry no word, fails the parse.
- **The hint vocabularies are named, the map stays open.** `role` and `part` ride a node's `hints` like every other key, `role` on a top-level field and `part` on a nested one, and neither changes a node's kind. `mthds.protocol.intent_hints` names the keys and words the standard pins at `11.2.0` — `HintKey`, `IntentWord` (with `code`, `identifier`, `question`, `photo`, `screenshot`, `scan` and `webpage`, the word `11.1.0` added), `RoleWord` and `PartWord` — for a consumer reading a hint by name, and states the value classes of site (`IntentSiteClass`: `text`, `number`, `image`, `document`) each `intent` word applies to, in `IntentWord.site_classes`, `INTENT_WORD_SITES` and `intent_word_applies_to(word, site)`: `webpage` applies to a document-valued site only, `scan` to an image-valued or a document-valued one. Which class a site belongs to is judged from the site itself, which is narrower than a node's kind: a `text` node carrying `format: "time"` is of no class. Nothing validates a `hints` map against these words, so a word from a later version still parses. The output-form descriptor reuses the same node, so an output's fields carry the same facts, options and parts.
- **A pipe's own hints are named too, and ride no descriptor.** `11.2.0` gives a pipe a `hints` table of four keys that describe the step rather than a value: `stage` (`StageWord`), `task` (`TaskWord`), `focus` (`FocusWord`) and `stakes` (`StakesWord`, whose one word is `high`). `HintKey` lists them after the value keys, `HintKey.is_pipe_key` tells the two groups apart, `VALUE_HINT_KEYS` and `PIPE_HINT_KEYS` list each, and `is_value_hint_key`, `is_pipe_hint_key`, `is_stage_word`, `is_task_word`, `is_focus_word` and `is_stakes_word` answer for a string as a `hints` map carries it. A pipe key on a value site, or a value key on a pipe, applies to nothing, which a validating implementation warns about. A pipe's `hints` and its `action`, the step's task in the imperative beside its `activity`, are pipe facts carried by the library crate's pipe objects as authored, and this package types no crate, so no model here holds them; `method.hint_invalid` reports the new keys' findings with the reasons `unknown_stage`, `inapplicable_stage` and the like (`MethodHintInvalidReason`).
- **The presence and multiplicity vocabularies are `StrEnum`s** — `PresenceMarker` for an input (`plain` / `optional` / `force`, with `is_optional`), `OutputPresenceMarker` for an output (`plain` / `optional` / `tolerant`, with `may_be_absent` and `is_tolerant`) and `IOMultiplicity` (`single` / `variable` / `fixed`, with `is_plural`) — and the descriptor's closed `kind` union is `FieldKind`.
- **An input and an output each take their own markers (MTHDS standard `13.0.0`).** `!` (`force`) is written on an input alone and `??` (`tolerant`) on an output alone, so each side has its own type, and a type checker and the parse both refuse a marker on the wrong side. An output's contract requires `presence`, and `optional` beside it, which must be true exactly when `presence` is not `plain`. A plural slot always reports `plain`, on both sides. A runner built before `13.0.0` sends no `presence` on an output, which fails the parse, so a client that must read such a runner completes the payload before parsing it.
- **A list whose items may be absent states `optional_items` (MTHDS standard `14.0.0`).** An input or an output declared `X?[]` carries `optional_items: true` in its contract and on the `list` node of its form descriptor. The slot is otherwise that of `X[]`: `multiplicity` is `variable`, `item_count` is `null`, `presence` is `plain` and an output's `optional` is `false`, since the list as a whole is never absent. The member is written only as `true`. A contract or a node without it reads as `optional_items=False`, one built with `False` leaves it out of its dump, and an artifact that writes `false` fails the parse, as does the member beside any other multiplicity or on a nested field. On an input, `true` says that a caller may send gaps; on an output, that a result may hold some, which [`ListWithGaps`](#gaps-in-a-list) types.
- **A field descriptor is a discriminated union, `InputFormField`,** of one model per kind (`TextField`, `ProseField`, `DateField`, `NumberField`, `BooleanField`, `EnumField`, `DocumentField`, `ImageField`, `AudioField`, `ObjectField`, `ListField`, `UnknownField`), each carrying the common slots plus that kind's own, so a slot of another kind is rejected as an unknown member; an `object` recurses through `fields`, a `list` through `item`. Narrow a node with `match` or `isinstance`.
- **An `audio` node is a recording, never a transcript (MTHDS standard `10.0.0`).** `native.Audio`, and a concept refining it, is `kind: "audio"` (`AudioField` at a named position, `AudioItem` as a `list`'s `item`), a recording supplied as a file or a URL, which a renderer may play, carrying no upload affordance, like `document` and `image`, and taking audio formats only in its `file_formats`. A `native.Transcript` or `native.TranscriptSegment` is an `object` node whose `fields` come from the pinned definitions, so a consumer reads a transcript through the `object` arm it already handles. A consumer matching `FieldKind` exhaustively gains an `audio` arm; one reading `kind` as an open string sees the new value and nothing else changes.
- **A `list`'s `item` is a different shape, not a field with a blank name.** The page gives `name` as applicable on every node except a `list`'s `item`, which "has no authored name and carries no `name` member at all" — the index labels items, and a sentinel would be a value two producers could pick differently. So `ListField.item` is an `InputFormItem`: the same closed union one layer down (`TextItem`, `ObjectItem`, …), declaring every slot but `name`. `InputFormField` is that union plus a required `name: str`, which is what `PipeInputFormDescriptor.fields` and `ObjectField.fields` hold. Both halves of the rule are therefore structural — an item carrying a `name` and a named node missing one each fail the parse, and `field.name` is a `str` you never have to narrow. The TypeScript mirror declares the same pair (`InputFormField = InputFormItem & { name: string }`).
- **The two artifacts state `item_count` differently, on purpose.** A contract always carries it, `null` off the fixed arm; a descriptor's `ListField` carries it exactly on a fixed `[N]` slot and omits it otherwise. The descriptor models own that rule — an inapplicable slot is dropped at serialization, so a plain `model_dump()` reproduces the wire and you never need `exclude_none` (which would strip the contract's `null`).
- **The models describe themselves in serialization mode too.** The serializer that drops the inapplicable slots publishes no return schema of its own, so `model_json_schema(mode="serialization")` is identical to the validation one: every per-kind arm keeps its properties, its `kind` const and its closed shape. A server that embeds these models in a response model — FastAPI, and the OpenAPI artifact it generates in serialization mode — therefore publishes the per-kind field shapes rather than an opaque object behind the discriminator.
- **Parity with the TypeScript client is measured.** `tests/fixtures/protocol/` holds one real payload pair from the reference engine, committed byte-for-byte here and in `mthds-js`; the suite parses it strictly and asserts the dump equals the input. The fixture's README records the capture and the known engine drift the standard has since ruled on.
- **The descriptor projects to a fill-in inputs template, client-side.** `mthds.protocol.inputs_template` turns one `PipeInputFormDescriptor` into the template somebody fills in and hands back — the compact and explicit shapes, as JSON or as TOML — so a client needs no server round trip to offer one for a method it does not have on disk. It is held to byte identity with the twin projection in the `mthds` npm package. See [docs/inputs-template.md](./inputs-template.md).

### The absence document

A completed run always has an output, and an output declared `?` or `??` may be absent. An absent value is written, wherever its content would stand, as an absence document, which the standard defines in its [CLI I/O contract](https://mthds.ai/latest/spec/cli-io-contract/#the-absence-document) and `mthds.protocol.absence` types.

```python
from mthds.protocol.absence import AbsenceDocument, is_absence_document

if is_absence_document(decoded):
    origin = AbsenceDocument.model_validate(decoded).origin
    print(origin.variable_name, "is absent:", origin.reason)
    if origin.problem is not None:  # exactly when its kind is `failed`
        print(origin.problem.code)
```

- **`is_absence_document(value)` decides from the object alone.** It is true exactly for an object holding `_absent` with the value `true`, a key no field of a concept can have. It does not check the rest, so an absence whose members break a rule is still an absence, never a value, even where `AbsenceDocument.model_validate` refuses it. The object of a `native.JSON` that a CLI prints bare is the one value whose keys are free.
- **The members follow the kind.** `AbsenceKind` lists `declared_absent`, `skipped`, `not_provided`, `failed` and `not_attempted`, the last for an item that a batch never started because another item failed with a code that stops it. `problem` is present exactly when the kind is `failed`, and has no `status`; `upstream` exactly when it is `skipped`, and is an `Absence`, the same members without `_absent`. A member with no value is left out, so a `null` is refused.
- **The kinds can grow.** A kind this version does not list reads as the plain string received, with whatever members it came with, and an undeclared member stays in `model_extra`. An implementation writes only the listed kinds.
- **`origin` is the first absence of the chain**, which holds the reason to show to a person: a `skipped` absence only says that a step was skipped, so its `upstream` is followed, and an absence of any other kind, an unknown one included, is shown with its own reason.
- **A runtime builds one with the marker spelled out**, `AbsenceDocument(_absent=True, variable_name=…, kind=…, reason=…)`, and writes it with `as_wire()` or `model_dump()`, which give the same members; `model_dump()` also takes `include` and `exclude`, and in JSON mode refuses a member nested a few hundred levels deep. For a tolerated failure, `problem` is `Problem.without_status()` and `reason` is the problem's `detail`.

### Gaps in a list

The content of a list declared `X?[]` is an array with one entry per slot, and each item that is missing is a **gap**: an absence document in its slot. `ListWithGaps[X]` types it.

```python
from pydantic import BaseModel

from mthds.protocol.absence import AbsenceDocument, ListWithGaps


class GroupReading(BaseModel):
    readings: list[str]


class Result(BaseModel):
    groups: ListWithGaps[GroupReading]


for position, entry in enumerate(Result.model_validate({"groups": content}).groups):
    if isinstance(entry, AbsenceDocument):
        print(position, "is missing:", entry.origin.reason)
    else:
        print(position, entry.readings)
```

- **Each entry is read by its marker alone.** A plain `list[GroupReading | AbsenceDocument]` lets pydantic choose the model that fits, and a concept with no required field, or one that admits unknown members, can accept an absence document as a value. `ListWithGaps` never does: an entry holding `_absent: true` is a gap, and one that breaks a rule of the absence document fails the parse as a gap. The JSON Schema of an entry is `anyOf` the two, the value first, as the standard writes it, so whoever reads the schema tests `_absent` too rather than the branch that matched.
- **Without a model of the concept**, `is_absence_document(entry)` answers the same question for an entry of the decoded array.
- **The position of an entry is the position of its item**, which no member of the document repeats.
- **`origin.reason` is the reason to show**, since a gap may be a `skipped` absence whose cause is further up. The gap is due to a failure exactly when its `origin.kind` is `failed`.

### The catalog serialization: `method_files`

A stored method's source is persisted by the hosted platform as one string in the **catalog** form — the JSON `[{ name, content }]` array the Pipelex Studio's method editor writes, one entry per bundle-relative file, for the method's `.mthds` source and again for its custom PipeFunc `python`. `mthds.protocol.method_files` is the one Python definition of that form: `MethodFile` (`name` + `content`, a closed strict shape) and the pair `serialize_method_files` / `parse_method_files` between a list of them and the stored string. It mirrors `protocol/method_files.ts` in the `mthds` npm package, so a client that fetches a stored method and wants its bundle back — an MCP server, your own code — reads it here instead of re-porting the platform's decoder. That is what the module is for, not yet a description of every consumer: `pipelex-sdk` still carries its own copy of this format, which disagrees with this one on blankness and on bytes, and moving it across is tracked as ledger item L-260912-6ef508.

```python
from mthds.protocol.method_files import MethodFile, parse_method_files, serialize_method_files

files = parse_method_files(stored_method["mthds"])  # -> list[MethodFile], in stored order; "" and "[]" both give []
for method_file in files:
    print(method_file.name, len(method_file.content))

stored = serialize_method_files([MethodFile(name="bundle.mthds", content=bundle_text)])  # -> the catalog string
```

What to know about it:

- **It is the at-rest representation, not the run surface.** The catalog is an ordered, named array; a run request's `files` is an unordered map from tree path to file entry. They are different shapes for different moments, and this module owns only the first.
- **No files is `""`, never `"[]"`.** The empty string is the platform's "no source" / "clear the field" sentinel, so the empty list serializes to it; the literal `"[]"` would be stored as a source. On the way back, a blank string, `None` and the empty array all parse to `[]`.
- **A blank file is not a file.** An entry whose content is empty or whitespace-only is dropped on both directions, so the round-trip is stable and the canonical form never carries an empty file. "Whitespace" here is what ECMAScript's `trim` strips — the byte-order mark included, U+001C–U+001F and U+0085 excluded — because the twin's verdict on a file must be this side's, and Python's `str.isspace` disagrees at both ends. One test derives that set from the Unicode categories rather than sampling it, so a code point cannot quietly go missing. Note that a zero-byte file is therefore not representable: an empty `__init__.py` does not survive a round trip.
- **The bytes are the twin's.** Serialization writes what `JSON.stringify` writes: compact separators, UTF-8 left as is, and only the JSON-mandated escapes. Surrogates take two rules, because Python addresses code points where JavaScript addresses UTF-16 code units: an unpaired surrogate is escaped rather than written raw — `ensure_ascii=False` alone would produce a string that cannot be encoded as UTF-8 at all — while two adjacent halves of a pair, which Python can hold as two code points and the twin cannot, are combined into the astral character the twin writes. The suite pins both against strings the twin printed.
- **Anything but the named array is a contract violation.** A source that is not JSON — a legacy raw bundle string included — a non-array value, an entry that is not an object with string `name` and string `content`, one of the three constants Python's `json` accepts and `JSON.parse` refuses (`NaN`, `Infinity`, `-Infinity`, an ignored extra member included) all raise `PipelineRequestError`. An entry's extra members are tolerated and stripped; a blank name is not a reason to drop an entry; duplicate names are kept, and since the platform refuses a method whose file names collide, uniqueness is the producer's obligation. An oversized integer is *not* a violation: Python's bounded `int()` conversion would refuse bytes the twin accepts, so integers are decoded as floats, which is the twin's own number model.
- **Deep nesting is the one place the two sides differ, and not by choice.** A source nested deeply enough to exhaust Python's recursive decoder raises `PipelineRequestError` rather than letting a `RecursionError` escape the typed surface — but the twin's `JSON.parse` is iterative and accepts any depth, so this side refuses what the twin accepts. The depth that trips it is an interpreter build constant: it rose by an order of magnitude in CPython 3.14 and differs between patch releases, so treat the guard as best-effort and never as a depth you can rely on.
- **A `name` is untrusted text.** Neither this module nor the twin checks that it is really bundle-relative, so an absolute or `..`-walking name round-trips untouched. Validate containment before writing a catalog to disk.
- **Where it departs from the platform's own decoder, it follows the twin.** The platform has no blank-source guard on its contents path at all, so a whitespace-only raw source fails downstream at the TOML parse; its own blankness is Python's `str.strip()`, which disagrees with the twin in both directions on an entry's content (a BOM-only file is content there and blank here, a U+001C–U+001F or U+0085 file the reverse); it drops blank-named entries; and it reads a non-array source — or a whole array containing one malformed entry — as a single legacy bundle, while silently dropping an entry whose content is not a string. This module and the TypeScript twin agree with each other on every one of those instead, so the three implementations never split two against one. **This package does not decode the legacy bare-bundle shape**, so a consumer reading one of the platform's very old plain-string rows must handle the `PipelineRequestError` itself — the example above assumes a catalog-form row.

### Basic args vs extension args

The abstract `MTHDSProtocol` interface carries the protocol's **basic** arguments only. Implementations may accept more (the protocol's extension policy), and the SDK passes any of them through:

- Extension args never appear in this SDK — not even as convenience params. They ride the generic `extra` mapping on both `execute` and `start`: `client.start(pipe_code="answer", extra={"some_server_arg": True})` merges `some_server_arg` into the request body as a top-level property. The server you call defines and handles its own extension args; consult that server's API documentation for what it accepts.
- Protocol args inside `extra` are rejected client-side with `PipelineRequestError` — pass them as named parameters.

### Run sources: what may be combined

A run request has to name something to run, and several of the ways to name it exclude each other. That rule is an invariant of the request itself rather than of any one runner, so it lives in `mthds.protocol.options` for any Python client to enforce from one place instead of re-deriving it. **The definitions are there; no client enforces from them yet** — see "What is actually wired" below. The module is the twin of `mthds-js/src/protocol/options.ts`, whose two exported predicates it matches message for message; it is **not** a twin of either server, so a rejection here can read differently from the 422 it pre-empts (`pipelex-api` and the hosted platform each word these refusals their own way, and the platform checks the two exclusivity arms in the opposite order — `pipelex-api` has no two-encodings check at all).

Three layers of argument meet in it: the protocol's own source (`pipe_code`, and `files`, the method's whole tree, which replaced inline `mthds_contents` in MTHDS Protocol 1.0.0), the pipelex-api extensions that carry the same tree as a zip (`bundle_b64`), name a published method by its address (`method_ref`) or still carry inline `mthds_contents` until that runner retires it, and the hosted platform's catalog id (`method_id`). Only the first layer is a named parameter of `execute` / `start`; the others ride `extra` here, and are named parameters on a client that types its own stack's arguments.

| Function | What it decides |
| --- | --- |
| `assert_exclusive_run_sources` | A bundle is self-contained, so it cannot be combined with `mthds_contents`, and `files` / `bundle_b64` are two encodings of one bundle. Keys off **presence** (`files={}` beside a zip is still two encodings), while `mthds_contents` counts only when non-empty. |
| `has_bundle_payload` | Whether a **runnable** bundle is present — an empty map or string carries no method, so it satisfies nothing. |
| `assert_method_ref_pairs_with_nothing` | A `method_ref` is a complete run source: exclusive with `mthds_contents`, with a bundle encoding, and with `method_id`. `pipe_code` beside it is legal (it overrides the fetched manifest's `main_pipe`), and inline source + `method_id` stays legal (the inline source runs, the id becomes run-history linkage). |
| `normalized_selector` / `run_selector_extensions` | The boundary normalization a selector goes through: a non-string is refused rather than silently dropped or forwarded to a server 422, and an absent or empty selector contributes nothing. |

#### What is actually wired

The table above describes the predicates, not a guarantee any client makes: **nothing in this package calls them.** `MthdsAPIClient.execute` / `start` check only that something to run was named — a pipe, a `files` map, or any extension arg — and forward the keys inside `extra` without interpreting them. That is the client's documented contract: it serves any MTHDS-compliant runner, and which extension arg names a run source is that runner's to define. So an illegal combination sent through `extra` still reaches the server and comes back as its own 422, exactly as it did before this module existed.

The predicates are there for a client that takes these arguments by name, which is where the combination is knowable before the request leaves. `PipelexAPIClient` in `pipelex-sdk` is the first such client; it still carries its own private copies and pins an older `mthds`, so replacing them waits on a release that ships this module. Which layer should enforce the extension rules — the generic client here, the client that names the arguments, or a Pipelex-scoped module beside this one — is still an open question, and the `pipe-selector` campaign will change this same surface after it is settled.

## The durable run lifecycle (hosted API only) — lives in `pipelex-sdk`

`start` (a protocol route) returns a `pipeline_run_id` only; turning that id into a result means polling the run to completion. That **durable run lifecycle is not part of the MTHDS Protocol** — it is a hosted-API extension, so it no longer lives in this package. It is exposed by `PipelexAPIClient` in `pipelex-sdk` (`get_run_status` / `get_run_result` / `wait_for_result` / `start_and_wait`), which builds on this protocol base. A bare runner serves no run store; the SDK detects that via the `version()` handshake and falls back to a blocking `execute`.

```python
async with MthdsAPIClient() as client:
    # Submit a long run and get back its authoritative id (no output yet):
    started = await client.start(pipe_code="answer", inputs=inputs)  # POST /v1/start → 202 RunResultStart (id only)
    # server-specific args (defined by the server, not this SDK) ride `extra`:
    # started = await client.start(inputs=inputs, extra={...})
    # ...then poll it to completion via pipelex-sdk's PipelexAPIClient.
```

- `start` carries the protocol's basic args only. Anything beyond them — including a client-supplied run identifier, where a server supports one — is server-specific and rides `extra`; see the server's own documentation for the extension args it accepts. The `pipeline_run_id` returned by `start` is always the authoritative one.

## Client identification (`User-Agent`)

Every request `MthdsAPIClient` sends carries a `User-Agent` built from RFC 9110 product tokens, outermost first. The spec `conformance/specs/client-identification.md`, which lives in the `conformance` repo beside the test that verifies it, fixes this form for every first-party client:

```
[<app_info>] mthds-python/<package version> python/<major.minor.micro> (<os>; <arch>)
```

The library's own token is `mthds-python` (the repo name, since the npm twin is also published as `mthds`) followed by `mthds.version.__version__`, which is read from the installed distribution rather than typed by hand. The runtime token closes the value, with `<os>` from `platform.system().lower()` and `<arch>` from `platform.machine()`. The value is computed once at construction, stored on `client.user_agent`, and set both as a default header of the `httpx.AsyncClient` and on every request `_send` issues, so no request path can miss it. The header is self-declared: the hosted platform uses it for analytics and diagnostics only, never for authorization, and it must never carry a secret, a user identifier, an email or a hostname.

An integrator names itself with `app_info`, shaped like Stripe's `appInfo`:

```python
from mthds.runners.api.client import MthdsAPIClient
from mthds.runners.api.user_agent import AppInfo

client = MthdsAPIClient(app_info=AppInfo(name="acme-invoicer", version="1.4.0", url="https://acme.example", details=("batch",)))
# User-Agent: acme-invoicer/1.4.0 (batch; +https://acme.example) mthds-python/0.15.0 python/3.12.4 (linux; x86_64)
```

`name` is required and, like `version`, must be an RFC 9110 token; each `details` entry is a `token` or `token=value` comment parameter; `url` must be visible ASCII with no whitespace, parenthesis, semicolon or backslash and renders last in the comment as `+url`; an empty `version` or `url` counts as absent. An invalid field raises `ValueError` when the `AppInfo` is built, and a header over 512 characters raises `ValueError` when the client is built; nothing is silently dropped or rewritten.

The helpers live in `mthds.runners.api.user_agent`: `AppInfo`, `product_token(name, version)`, `render_app_info(app_info)`, `mthds_python_token()`, `runtime_token()` and `build_user_agent(app_info, sdk_tokens)`.

## Protected extension surface (for `pipelex-sdk`)

`pipelex-sdk`'s `PipelexAPIClient` subclasses `MthdsAPIClient` to add the durable run lifecycle, the product surface, and a richer error layer on top of the protocol base. To make that cross-package coupling intentional rather than accidental, these single-underscore members are a **protected extension surface** — a subclass in `pipelex-sdk` may rely on them, and they will not be renamed or have their signatures changed without coordinating a `pipelex-sdk` release:

- `_send(method, url, *, content, request_timeout)` — issue one HTTP request, return the raw `httpx.Response` with no status interpretation (the caller decides), its body read whole. It raises httpx's transport errors, and `httpx.DecodingError` for an answer whose body cannot be decoded, such as a broken gzip stream, which `_request` reads as no usable answer.
- `_request(method, endpoint, *, content, creates_run)` — send one request through `_send` and raise `ApiTransportError` for a request that got no answer, reading it as `client.unreachable`, `client.timeout` or, when `creates_run` and the request left, `client.outcome_unknown`; an answer whose body cannot be decoded reads as a connection lost after the request left. Every route sends through it, and a subclass's own routes should too.
- `_parse_answer(*, method, endpoint, response, creates_run, parse)` — raise `ApiResponseError` for a non-2xx, with the problem it reads as, and for a success that `parse` cannot validate, with `client.response_unreadable`, or with `client.outcome_unknown` naming the run the body gives when `creates_run`; otherwise return what `parse` returns.
- `_url(endpoint)` — compose `{base}/v1/{endpoint}`.
- `_build_run_body(...)` and `_build_extensions(extra, *, protocol_args=...)` (module-level) — assemble the `execute` / `start` request body and validate the generic `extra` passthrough (rejecting protocol args smuggled through it).
- `user_agent_sdk_tokens()` (a classmethod) and `init_user_agent(app_info)` — the client-identification seam. A subclass on the same transport overrides `user_agent_sdk_tokens` to prepend its own token and keep the base's, `return (product_token("pipelex-sdk-python", __version__), *super().user_agent_sdk_tokens())`, and a subclass whose `__init__` does not call `super().__init__()` calls `self.init_user_agent(app_info)` from it, which sets `self.app_info` and `self.user_agent`. A subclass that overrides `start_client` should put `self.user_agent` in its default headers; `_send` sets it per request regardless.
- `_post_validate(files, allow_signatures, extra)` — build + send the `/validate` request and return the raw 200-diagnostic `httpx.Response`, leaving the verdict-union parse to the caller. The base's own `validate()` parses it through `_parse_answer` into the neutral `ValidationResult`; `pipelex-sdk` reuses this seam to parse the same body into its Pipelex-branded narrowing. Both arms carry `warnings`, and the invalid arm its faults in `errors`, each a `ProblemItem`, generic so a client can narrow the item type.
- `_raise_api_response_error(*, method, endpoint, response, problem, problem_from_body)` — turn an answer that is a failure, and the problem it reads as, into the error every route raises (`NoReturn`); `problem_from_body` says whether the problem is the body's own problem document, and when it is not the message quotes the body. The base raises `ApiResponseError`; a subclass overrides it to raise its own subclass of `ApiResponseError` (see [Errors](#errors-every-failure-is-a-problem) above), and every inherited route then raises that. `mthds.runners.api.problem.read_error_answer(response, creates_run=...)` reads a non-2xx answer as an `AnswerReading`, its problem and whether that problem is the body's own, decoding the body once.

Everything else (private methods not listed here, internal constants) is implementation detail and may change freely.

## Runners

Construct a runner directly — both implement `MTHDSProtocol`:

- `MthdsAPIClient` (`mthds.runners.api.client`) — the API runner; the MTHDS Protocol surface over HTTP (the durable run lifecycle lives in `pipelex-sdk`).
- `PipelexRunner` (`mthds.runners.pipelex.runner`) — shells out to a locally installed `pipelex` CLI (`execute` via `pipelex run bundle`, or `pipelex run pipe` when given no `files`, and `validate` via `pipelex validate bundle`; `version` raises `PipelexRunnerError` until the CLI reports the protocol version it implements, and `start`/`models` raise `NotImplementedError`). It writes the `files` map out as a directory and hands that directory to the CLI, reading the map first as a receiver does: it keeps no blob store, so a hash entry is refused with `PipelexRunnerError`, and so is a key that is not a tree path, before anything is written. The run's inputs and working memory are written beside that directory, never inside it. A `pipe_code` must be a pipe reference of the standard's grammar, bare (`answer`), domain-qualified (`legal.contracts.answer`) or package-qualified with its domain (`docproc->extraction.extract_text`), each part matching `[a-z][a-z0-9_]*`; any other code, such as one starting with `-` that the CLI would read as an option, is refused with `PipelexRunnerError` before the CLI runs, and `pipelex run pipe` receives the code last, behind `--`.
