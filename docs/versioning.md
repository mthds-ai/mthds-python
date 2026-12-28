# Versions this package carries

Several different numbers are in play when you use `mthds`, and only some of them are the standard's. Confusing them is what let the standard version sit still for six months while the language underneath it changed, so this page says what each one is and where it is written.

| Number | Declared at | What it versions |
|---|---|---|
| **MTHDS standard version** | `MTHDS_STANDARD_VERSION`, `mthds/package/manifest/schema.py` | The language, the native concept set, the `METHODS.toml` and `methods.lock` formats, the library crate format, the namespace resolution rules |
| **MTHDS Protocol version** | `PROTOCOL_VERSION`, `mthds/protocol/protocol.py` | The HTTP runner contract — its routes and the shapes they exchange |
| **MTHDS core error registry version** | `CORE_ERROR_REGISTRY_VERSION`, `mthds/protocol/protocol.py` | The registry of error codes a problem document carries, vendored under `vendor/mthds-error-registry/` and generated into `mthds/protocol/problem/registry.py` |
| This package's release | `pyproject.toml` | This library, and nothing else |
| A runner's version | `VersionInfo.runner_version`, reported by the runner | That runner's own build |

The standard's numbers are **copies of a cut made by the standard**, not decisions this package makes. The rule that moves them — what counts as a major, a minor and a patch for each — is [`https://mthds.ai/latest/spec/versioning/`](https://mthds.ai/latest/spec/versioning/), and each constant is declared once, in one place, with that page named in its docstring. Following a cut is therefore a single edit per number.

Two properties of the rule are worth knowing before you read a version out of this package:

- **The standard version and the protocol version are independent.** The protocol version never tracks the standard version. A release of the standard that leaves the routes alone leaves `PROTOCOL_VERSION` exactly where it is, which is why `2.1.0` and `14.0.0` are as far apart as they are.
- **The standard version moves on every release of the specification**, including one that changes nothing normative. So the number rising is not by itself evidence that anything you depend on changed; the standard's changelog is. The corollary is that the pinned native set is identified by the standard version in which it *last changed*, and an implementation of version `V` materializes the set pinned at the greatest version less than or equal to `V`.

## `mthds_version` in a manifest is a constraint

A package's `METHODS.toml` may declare a `mthds_version`. It is a constraint — the versions of the standard the package says it works with — and it is evaluated against `MTHDS_STANDARD_VERSION` and nothing else: never against this package's release, a runner's version, or the protocol version.

```python
from mthds.package.manifest.parser import parse_methods_toml
from mthds.package.manifest.schema import is_mthds_version_satisfied

manifest = parse_methods_toml(methods_toml_text)
if manifest.mthds_version is not None and not is_mthds_version_satisfied(manifest.mthds_version):
    ...  # this runtime implements a standard version the package does not accept
```

Parsing a manifest deliberately does **not** evaluate the constraint. A package asking for a standard version this runtime does not implement is a well-formed manifest, and what to do about it — warn, refuse to load it, fail validation — belongs to the runtime, which is why the evaluation is a helper you call rather than something `parse_methods_toml` decides for you. The parser checks only that the constraint is *spellable*: `is_valid_version_constraint` accepts the range syntax the manifest format documents (`2.0.0`, `^2.0.0`, `~2.0.0`, `>=2.0.0`, `>=2.0.0, <3.0.0`, `*`, `2.*`), and `is_mthds_version_satisfied` raises `SemVerError` on anything it cannot parse.

The same number appears in a library crate as a **stamp** rather than a constraint: the exact standard version the crate was normalized against, recording which pinned native set produced its materialized natives. Crates are produced by the runtime (`pipelex`), which stamps them with this package's `MTHDS_STANDARD_VERSION`.

The set this package's `14.0.0` selects is still the one pinned at `10.0.0`, since no cut after it, `14.0.0` included, changed a native definition. That set adds `native.Audio`, a recording or generated speech carried as a file, `native.Transcript` and `native.TranscriptSegment` to the set pinned at `9.0.0`. A bundle declaring its own concept under one of those three codes is refused, since native codes are reserved, which is why the standard moved a major. This package meets the three only through the descriptors: an `Audio` is an `audio` node, and a `Transcript` or `TranscriptSegment` an `object` node, as [the runners page](runners.md) describes. In the set pinned at `9.0.0`, which `10.0.0` keeps, `native.Text`, `native.Html` and `native.JSON` may hold their value in storage: the inline value (`text`, `inner_html`, `json_obj`) is no longer required, and each of the three gains the optional `url`, `size`, `mime_type` and `preview`, a compliant value carrying exactly one of its inline value and `url`. This package declares no model of those contents. Where it meets them, in the pipe I/O contracts and the input-form and output-form descriptors, it reads the shapes the runtime that produced the artifact states, so the stored form reaches it through that runtime's artifacts rather than through a model here. A crate stamped from `9.0.0` to `9.2.x` materialized the set without the audio natives, and one stamped from `5.0.0` to `8.2.0` the earlier set, in which the inline value is required and there is no `url`.

The two rules `11.0.0` added bound what a bundle may say: a contract fact's `pattern` is bounded by its source and its written-out size, and a PipeExtract's `page_views_dpi` is at least `1`. This package validates no bundle, so it enforces neither; the runner it sends a method to does. What `11.1.0` added is the `intent` word `webpage`, which `mthds.protocol.intent_hints` lists with the document-valued sites it applies to. What `11.2.0` added reaches this package as the pipe hint vocabularies (`stage`, `task`, `focus`, `stakes`) in `mthds.protocol.intent_hints`, the format tokens in `mthds.protocol.file_formats`, and `file_formats` on the descriptors' file nodes; a pipe's `action`, the rules on how a `file_formats` list narrows, the step consistency checks and the media-type checks at the input gate are the runner's to enforce, since this package validates no bundle and runs no step.

What `12.0.0` changed is what a PipeCompose construct may do with an optional (`?`) input. A field's `from` path that starts from one may neither feed a `required` field nor carry `list_to_dict_keyed_by`, and a field's `template` must guard each reference to one, so a bundle the previous version accepted can now be refused, which is why the standard moved a major. The cut also states that a `from` path starting from an absent input gives its field nothing rather than failing the run, and that the `$`, `@` and `@?` shorthands are expanded in a construct's field templates. All of this is the runner's to enforce and to apply, for the same reason. What reaches this package is the vocabulary of the refusal, in the core error registry: `method.optional_unhandled` gains the site `construct_field` (`MethodOptionalUnhandledSite.CONSTRUCT_FIELD`), which names such a `from` path, while an unguarded field template is reported under the existing site `template`, and the code's next steps now name every remedy. `11.2.1`, the cut before it, changed nothing normative.

What `13.0.0` added for a method's author is the output marker `??`, which turns a pipe's own failure into an absence that carries the problem. It reaches this package in three places: the `presence` of an output in `mthds.protocol.pipe_io_contracts`, the absence document in `mthds.protocol.absence`, and `tolerable` on each code of the core error registry, all described on [the runners page](runners.md). The cut also requires a manifest's `main_pipe` to be listed under `[exports]`, which `parse_methods_toml` already required. Its rules on the multiplicity of sequences, conditions and batches are the runner's to enforce, for the same reason as above. The readings it defines for a method whose hints are silent (`stage`, `task`, `focus`, `role`) have no vocabulary here yet.

What `14.0.0` added is the list whose items may be absent, declared `X?[]`: a batch keeps the place of an item that gave nothing or failed, with the reason it is missing. It reaches this package as `optional_items` on the pipe I/O contracts and on the `list` node of the two form descriptors, `ListWithGaps` and the kind `not_attempted` in `mthds.protocol.absence`, and `stops_batch` on each code of the core error registry, all described on [the runners page](runners.md). A runner built before the cut writes none of these, and `14.0.0` changes nothing in how its contracts and descriptors parse. Where `X?[]` may be declared, what a batch keeps or raises, and the guards a template needs are the runner's to enforce and to apply. Because a batch now keeps the place of an item without a result, where it used to drop it, a method whose steps read such a list can behave differently, which is why the standard moved a major.

## Reading a runner's versions

`VersionInfo`, returned by a runner's `version()` route, carries `protocol_version`, an optional `runner_version`, and `blob_store`, true when the runner keeps a blob store and so accepts files sent by hash (false when the runner does not say). The protocol version a runner reports is the one it implements — compare it against `PROTOCOL_VERSION` to know whether this client and that runner agree on the wire contract. `runner_version` is that server's own build number and means nothing outside it.

## The error registry follows the standard's releases

The core error registry is published with each release of the standard, under that release's number, and a new code moves no protocol number: that is why the registry has a version of its own here, and why it can stand ahead of `MTHDS_STANDARD_VERSION`, which follows the language rather than the codes. The registry's JSON snapshot and its schema are vendored byte for byte from the `mthds` repository, with a sidecar (`vendor/mthds-error-registry/source.json`) recording the ref, the commit and each file's SHA-256, and the module `mthds/protocol/problem/registry.py` is generated from them. Following a registry release takes three steps:

```bash
make vendor-error-registry MTHDS=<path to an mthds checkout> REF=<tag, such as v14.0.0>
make generate-error-registry
# then set CORE_ERROR_REGISTRY_VERSION in mthds/protocol/protocol.py to the registry's version
```

`make check-error-registry` runs offline and fails when the vendored files differ from the hashes their sidecar records, when the snapshot's version differs from `CORE_ERROR_REGISTRY_VERSION`, or when regenerating the module from the vendored snapshot would change it; `tests/unit/test_error_registry_vendored.py` checks the same in the test suite, which CI runs on every pull request. `make check-error-registry-upstream MTHDS=<path> REF=<tag>` additionally compares the vendored snapshot with the one the given ref publishes, and is never required.
