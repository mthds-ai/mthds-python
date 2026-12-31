# Changelog

## [v0.36.1] - 2026-12-31

### Fixed

- **The manifest's `mthds_version` and `address` patterns follow the documented grammar**: in a constraint, a patch is read only after a minor, and an address's host is read label by label. The values a manifest may hold are unchanged.

## [v0.36.0] - 2026-12-28

### Added

- **Lists with gaps, `X?[]`**: `mthds.protocol.absence.ListWithGaps[X]` types the content of a list whose items may be absent, as MTHDS standard `14.0.0` defines it: one entry per slot, each an `X` or the `AbsenceDocument` of a missing item. A field annotated with it reads each entry by its `_absent` marker alone, so a gap is never taken for a value that would accept it, and its JSON Schema gives an entry as `anyOf` the two. `is_absence_document` answers the same for an entry of a decoded array.
- **`optional_items` on contracts and form descriptors**: `PipeInputContract`, `PipeOutputContract` and the `list` node of the input and output forms (`ListField`, `ListItem`) carry `optional_items`, true exactly for a slot declared `X?[]`. It is written only as `true`. A contract or a node without it reads as `False` and dumps unchanged, so what parsed before still does, and an artifact that writes `false` is refused. The inputs template writes such a slot's signature as `Concept?[]`.
- **The absence kind `not_attempted`**: `AbsenceKind.NOT_ATTEMPTED` is the gap of an item that a batch never started, because another item failed with a code that stops the batch. It carries no `problem` and no `upstream`. Code that matches exhaustively over `AbsenceKind` must add the arm.
- **`stops_batch` on each error code**: `CodeSpec.stops_batch` says whether a batch starts no other item once one of its items failed with that code, and `is_batch_stopping_code(code, extension_entries)` (`mthds.protocol.problem.tolerance`) asks it from any code, an extension registry's included. Only a tolerable code stops a batch.

### Changed

- **Standard version `14.0.0` and core error registry `14.0.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moves from `13.0.0` to `14.0.0`, so a manifest's `mthds_version` of `>=14.0.0`, as the standard's own example now reads, passes, while one capped below `14.0.0`, such as an exact `13.0.0`, `^13.0.0`, `13.*` or `>=13.0.0, <14.0.0`, no longer does, and `>=13.0.0` still does. `CORE_ERROR_REGISTRY_VERSION` moves with it, the registry being vendored from the standard's `v14.0.0` tag. What a batch keeps, where `X?[]` may be declared and the guards of a template are the runner's to enforce, and the native set is still the one pinned at `10.0.0`. `PROTOCOL_VERSION` stays at `2.1.0`.

## [v0.35.0] - 2026-12-27

### Added

- **The absence document**: `mthds.protocol.absence` types the document that MTHDS standard `13.0.0` writes wherever the content of an absent value would stand. `is_absence_document(value)` says whether a decoded JSON value is one, from its `_absent: true` alone. `AbsenceDocument` reads and writes it, with its `kind` (`AbsenceKind`: `declared_absent`, `skipped`, `not_provided`, `failed`), its `reason`, the `problem` of a tolerated failure and the `upstream` absence that caused a skip, an `Absence`, whose chain ends at `origin`. A kind the package does not know reads as the string received.
- **`tolerable` on each error code**: `CodeSpec.tolerable` says whether the output marker `??` turns a failure with that code into an absence, and `is_tolerable_code(code, extension_entries)` (`mthds.protocol.problem.tolerance`) asks it from any code, an extension registry's included. A code that no registry states is not tolerable.
- **`Problem.without_status()`**: a copy of a problem without its `status`, the form it takes inside an absence document.

### Changed

- **An output contract states its presence marker (Breaking)**: `PipeOutputContract` requires `presence`, an `OutputPresenceMarker` (`plain`, `optional`, `tolerant`, the word for `??`), and `optional` must be true exactly when it is not `plain`. `PresenceMarker` stays the type of an input's marker (`plain`, `optional`, `force`), so neither side accepts the other's word. A contract from a runner built before `13.0.0` has no `presence` on its output and fails the parse.
- **Standard version `13.0.0` and core error registry `13.0.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moves from `12.0.0` to `13.0.0`, so a manifest's `mthds_version` of `>=13.0.0`, as the standard's own example now reads, passes, while one capped below `13.0.0`, such as an exact `12.0.0`, `^12.0.0`, `12.*` or `>=12.0.0, <13.0.0`, no longer does, and `>=12.0.0` still does. `CORE_ERROR_REGISTRY_VERSION` moves with it, the registry being vendored from the standard's `v13.0.0` tag. The rules `13.0.0` adds on the multiplicity of sequences, conditions and batches are the runner's to enforce, and the native set is still the one pinned at `10.0.0`. `PROTOCOL_VERSION` stays at `2.1.0`.
- **`model_dump` leaves out what a problem does not state (Breaking)**: `Problem`, and each model it holds, dumps without its members that have no value, where `model_dump` wrote them as `null`, which the protocol refuses and `Problem.model_validate` rejects. Nested in another model, a problem dumps the same way. A `null` inside a member the protocol does not declare is kept.

## [v0.34.0] - 2026-12-25

### Added

- **A limit on the work of the exclusion patterns (Breaking)**: `TreeLimits` gains `max_match_steps`, which bounds the steps a listing spends reading its `.gitignore` files and `[package] exclude` patterns and matching them against every entry visited, directories included. Steps are counted, never timed, so a tree takes the same number on every machine. A listing that passes the limit, even in the middle of one match, raises `TreeLimitError` with the new kind `TreeLimitKind.MATCH_STEPS` (`match_steps`). Left at `None`, the default, nothing is limited. Code that matches exhaustively over `TreeLimitKind` must add the arm.
- **`StepCounter`**: `PatternList.make_from_bytes`, `PatternList.make_from_entries`, `PatternList.last_match` and `wildmatch` take an optional `counter`, which counts the steps they take and, given a limit, stops them with `MatchStepLimitError`.

### Changed

- **An inputs template shows one example element for a `Concept[N]` slot (Breaking)**: `project_inputs_template` and `render_inputs_template` wrote the element N times, and now write it once, as they do for `Concept[]`, so a template is short whatever count a slot declares. Whoever fills the template in repeats the element, since a run takes exactly N. The `# concept: Concept[N]` comment of the compact TOML states that count, and for the other renderings it is the descriptor's `item_count`.
- **The `.gitignore` matcher is a new implementation (Breaking)**: `mthds.method_tree.gitignore` is a port of a clean-room TypeScript matcher, written from git's manual pages and checked against `git check-ignore`. Reading a pattern costs time in proportion to its length, and asking it about a path never more than the product of the two lengths, and about their sum for ordinary patterns. A `PatternList` is built by `PatternList.make_from_bytes` or `PatternList.make_from_entries`, its constructor taking `base` alone, and a `GitPattern` holds `negative` and `line` and nothing else. `parse_pattern`, `parse_pattern_lines`, `EXCLUDE_LINE_BREAKS` and `UTF8_BOM` are gone from the module.

### Fixed

- **The release tag names the published commit**: `publish.yml` passes `--target "$GITHUB_SHA"` to `gh release create`, so the `vX.Y.Z` tag is created on the merge commit on `main` that the run built and uploaded to PyPI, rather than on the head of the default branch, `dev`.
- **`pylint` in the `dev` extra**: the extra pins `pylint==4.0.9` instead of `4.0.4`, the release that fixes how it reads its stats cache from `PYLINT_HOME`.

## [v0.33.0] - 2026-12-14

### Added

- **The `construct_field` site of `method.optional_unhandled` (Breaking)**: `MethodOptionalUnhandledSite` gains `CONSTRUCT_FIELD`, the site MTHDS standard `12.0.0` names when a `from` path of a PipeCompose construct reads an optional input into a required field or under `list_to_dict_keyed_by`. Code that matches exhaustively over the site must add the arm.

### Changed

- **Standard version `12.0.0` and core error registry `12.0.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moves from `11.2.0` to `12.0.0`, so a manifest's `mthds_version` of `>=12.0.0`, as the standard's own example now reads, passes, while one capped below `12.0.0`, such as an exact `11.2.0`, `^11.0.0`, `11.*` or `>=11.2.0, <12.0.0`, no longer does, and `>=11.2.0` still does. The rules `12.0.0` adds on how a PipeCompose construct reads an optional input are the runner's to enforce, since this package validates no bundle, and the native set is still the one pinned at `10.0.0`. `CORE_ERROR_REGISTRY_VERSION` moves from `11.2.0` to `12.0.0`, with the registry vendored from the standard's `v12.0.0` tag: besides the new site, the next steps of `method.optional_unhandled` name every remedy, which are guarding the value where it is used, declaring the receiving side optional, or making the value itself no longer optional. `PROTOCOL_VERSION` stays at `2.1.0`.

## [v0.32.0] - 2026-12-10

### Added

- **The pipe hint vocabularies (Breaking)**: `HintKey` gains `STAGE`, `TASK`, `FOCUS` and `STAKES`, the keys MTHDS standard `11.2.0` defines for a pipe's own `hints` table, with their words in `StageWord`, `TaskWord` (`extraction`, `classification`, `scoring`, `comparison`, `decision`, `summarization`, `writing`, `translation`, `transformation`, `consolidation`, `planning`, `verification`, `ranking`, `calculation`, `inspection`), `FocusWord` and `StakesWord`; `HintKey.is_pipe_key`, `VALUE_HINT_KEYS`, `PIPE_HINT_KEYS`, `is_value_hint_key`, `is_pipe_hint_key`, `is_stage_word`, `is_task_word`, `is_focus_word` and `is_stakes_word` tell a pipe key from a value key and a known word from an unknown one. Code that matches exhaustively over `HintKey` must add the four arms.
- **The file-format tokens**: `mthds.protocol.file_formats` names the standard's format tokens (`FileFormat`), the file class each names (`FileClass`: `document`, `image`, `audio`), each token's media types, the first being the one to write in `mime_type`, and the classes of format each class of site takes, and answers `is_file_format`, `file_class_takes_format` and `file_format_of_media_type`, which compares a type and subtype ignoring case and parameters and gives `None` for an unknown type.
- **`file_formats` on a file node**: the input-form and output-form descriptors' `document`, `image` and `audio` nodes carry the site's effective `file_formats`, absent when the site has none, so a renderer can narrow its file picker and a consumer can tell what kind of file a step writes. A list that is empty, repeats a token, or holds a token the node's file class does not take fails the parse. The models' JSON Schema, in validation and serialization mode alike, states the same rule: `file_formats` is optional but never `null`, with at least one item, unique items, and an enum of the tokens the node's file class takes, written as plain strings, so the OpenAPI artifact a server generates from them offers no list the parse refuses and dumps to YAML as well as to JSON.

### Changed

- **Standard version `11.2.0` and core error registry `11.2.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moves from `11.1.0` to `11.2.0`, so a manifest's `mthds_version` of `>=11.2.0`, as the standard's own example now reads, passes, while one capped below `11.2.0`, such as an exact `11.1.0`, `~11.1.0` or `11.1.*`, no longer does. `CORE_ERROR_REGISTRY_VERSION` moves to `11.2.0`: `MethodHintInvalidReason` gains `unknown_stage`, `inapplicable_stage`, `unknown_task`, `inapplicable_task`, `unknown_focus`, `inapplicable_focus`, `unknown_stakes` and `inapplicable_stakes`, and the sentences of `method.contract_fact_invalid`, `input.invalid` and `pipe.output_invalid` cover a file outside its site's formats: the file is judged on the media type learned when its bytes are read, its declared `mime_type` deciding only when the read gives none, and is named by the dotted path to its `mime_type`, such as `report.mime_type`, which `PipeOutputInvalidParams.fields` describes. The registry is vendored from the standard's `v11.2.0` release. `PROTOCOL_VERSION` stays at `2.1.0`.

## [v0.31.0] - 2026-12-08

### Added

- **The `webpage` intent word (Breaking)**: `IntentWord` gains `WEBPAGE`, which MTHDS standard `11.1.0` defines for a document-valued site whose value is a page on the web, given by its address, so a consumer can ask for the address first rather than for an upload. Code that matches exhaustively over `IntentWord` must add a `webpage` arm.
- **The sites each intent word applies to**: `mthds.protocol.intent_hints` names the value classes of site (`IntentSiteClass`: `text`, `number`, `image`, `document`), states the classes each `intent` word applies to in `IntentWord.site_classes` and `INTENT_WORD_SITES`, and answers `intent_word_applies_to(word, site)`, so a consumer can tell an applicable word from one it ignores: `webpage` applies to a document-valued site only, `scan` to an image-valued or a document-valued one, and a word this version does not define to none.

### Changed

- **Standard version `11.1.0` and core error registry `11.1.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moves from `10.0.0` to `11.1.0`, so a manifest's `mthds_version` of `>=11.1.0`, as the standard's own example now reads, passes, while one that `10.0.0` satisfied and that is capped below `11.1.0`, such as an exact `10.0.0`, `^10.0.0`, `10.*` or `>=10.0.0, <11.0.0`, no longer does, and `>=10.0.0` still does. The native set is still the one pinned at `10.0.0`, and the rules `11.0.0` added on a contract fact's `pattern` and a PipeExtract's `page_views_dpi` are the runner's to enforce. `CORE_ERROR_REGISTRY_VERSION` moves from `10.0.0` to `11.1.0`, with the registry vendored from the standard's `v11.1.0` tag, whose codes are those of `10.0.0`. `PROTOCOL_VERSION` stays at `2.1.0`.

## [v0.30.1] - 2026-12-06

### Fixed

- **Gitignore matching of `**/` patterns**: `mthds.method_tree` remembers the intermediate results of matching a `.gitignore` or `[package] exclude` pattern holding `**/`, so matching one takes less work; every pattern matches exactly as before, as git matches it.

## [v0.30.0] - 2026-12-04

### Added

- **The `audio` field kind (Breaking)**: the input-form and output-form descriptors carry MTHDS `10.0.0`'s `audio` kind, which a consumer matching `FieldKind` exhaustively must add an arm for, `FieldKind.AUDIO`, as `AudioField` at a named position and `AudioItem` as a `list`'s `item`, for a `native.Audio` or a concept refining it, with no slot beyond the common ones. A `native.Transcript` or `native.TranscriptSegment` reaches the descriptors as an `object` node. The inputs-template projection renders an `audio` slot as the file leaf an `image` or a `document` slot is: the bare URL in the compact shape, `{"url": …}` in the explicit one.
- **The `transcription` and `speech_gen` model categories**: `ModelCategory` gains `TRANSCRIPTION` and `SPEECH_GEN`, the categories of protocol `2.1.0` serving `TranscriptionSetting` and `SpeechGenSetting`, so a deck entry of either reads as its member and `models(category=…)` sends either as the `?type=` filter.
- **The audio error codes of the `10.0.0` registry**: `model.speaker_missing` (`ModelSpeakerMissingParams`: `model` and the position of the first `segment` left without a speaker) and `pipe.prompt_too_long` (`PipePromptTooLongParams`: `pipe`, `part` as a `PipePromptTooLongPart`, `limit` and `size` in characters).
- **Dev tooling: `make local-test`**: runs only the tests CI never runs because they need macOS while CI runs on Linux, today the method-tree lister's letter-case test; they skip with their own reason on Linux. Nothing shipped changes.

### Changed

- **Standard version `10.0.0`, protocol `2.1.0` and core error registry `10.0.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moved from `9.2.0` to `10.0.0`, so a manifest's `mthds_version` of `>=10.0.0`, as the standard's own example now reads, passes while an exact `9.2.0`, a `~9.2.0`, a `^9.0.0` or a `9.*` no longer does, and the native set it selects is the one pinned at `10.0.0`, which adds `native.Audio`, `native.Transcript` and `native.TranscriptSegment`; `PROTOCOL_VERSION` moved from `2.0.1` to `2.1.0`, for the two model categories; and `CORE_ERROR_REGISTRY_VERSION` moved from `9.2.0` to `10.0.0`, with the registry vendored from the standard's `v10.0.0` tag and `mthds.protocol.problem.registry` generated from it.
- **`input.too_large` states its `unit` (Breaking)**: `InputTooLargeParams` gains the required `unit` (`InputTooLargeUnit`: `bytes`, `cells` or `seconds`), what `size` and `limit` count, and the code's sentences name it, so a client tells a file too heavy from a recording too long.
- **`pipe.prompt_empty` reports an empty speech text**: `PipePromptEmptyPart` gains `speech_text`, which a `PipeSpeechGen` whose `text` renders empty reports.

## [v0.29.0] - 2026-11-28

### Added

- **`unit` and `aggregate` on a `number` node**: the input-form and output-form descriptors carry the facts MTHDS `9.2.0` authors on a number: `NumberField.unit`, the site's effective unit, carried as written, and `aggregate` (`Aggregate`: `sum` or `average`).
- **Choice options on an `enum` node**: `EnumField.options` lists one `ChoiceOption` per value of `choices`, in the same order, with its optional `label`, `description` and `tone` (`OptionTone`: `positive`, `caution`, `negative`, `neutral`), and is present only when at least one option carries a word. An `options` list that does not follow `choices`, or whose options carry no word, fails the parse.
- **The intent-hint vocabularies of `9.2.0`**: `mthds.protocol.intent_hints` names the `hints` keys (`HintKey`), the `intent` words including `code`, `identifier`, `question`, `photo`, `screenshot` and `scan` (`IntentWord`), the `role` words for an input slot (`RoleWord`) and the `part` words for a structure field (`PartWord`), for a consumer reading a hint by name; a `hints` map is still carried as written, unknown words included.
- **`result_line` and `examples` in a manifest**: `MethodsManifest` reads the optional `result_line` template and `examples` file list of `[package]`, and `serialize_manifest_to_toml` writes them back. A `result_line` or a non-empty `examples` without `main_pipe`, and an empty or blank `result_line`, refuse the manifest, and `ManifestValidationError.reason` then names the `method.package_invalid` reason as a `ManifestPackageReason` (`result_line_without_main_pipe`, `examples_without_main_pipe`, `result_line_invalid`), which `manifest_rule_reason` also reads from a `ValidationError`; parsing the template and checking the example files are left to the runtime.

### Changed

- **Standard version `9.2.0` and core error registry `9.2.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moved from `9.0.0` to `9.2.0`, so a manifest's `mthds_version` of `>=9.2.0`, as the standard's own examples now read, passes while an exact `9.0.0` or a `~9.1.0` no longer does; and `CORE_ERROR_REGISTRY_VERSION` moved from `9.0.0` to `9.2.0`, with `mthds.protocol.problem.registry` generated from the standard's `v9.2.0` registry, which adds `method.contract_fact_invalid` (`MethodContractFactInvalidParams`: `fact`, `field_path` and a `reason` among `inapplicable`, `not_value_slot`, `malformed`, `contradictory`, `value_breaks_contract` and `duplicate_option`) and the warning `method.choice_option_dubious` (`field_path`, and a `reason` of `empty_value` or `duplicate_value`), and gives `method.hint_invalid`'s `reason` the values `unknown_role`, `inapplicable_role`, `unknown_part`, `inapplicable_part` and `duplicate_part`. `PROTOCOL_VERSION` stays at `2.0.1`, and the pinned native set is still the one pinned at `9.0.0`.
- **Descriptor contract-fact slots are typed (Breaking)**: a text node's `format` takes a `ContractFormat`, the language's formats `email`, `uri`, `date-time`, `uuid`, `hostname`, `ipv4` and `ipv6` plus `time`, so any other format, such as `phone`, fails the parse where it was an open string; `min_length` and `max_length` must be non-negative JSON integers, never a boolean or a string; and `examples` must be a non-empty list of strings and numbers, where it took any list.
- **A `JSON` slot's compact inputs template is the bare object (Breaking)**: `project_inputs_template` and `render_inputs_template` with `explicit=False` now render a `native.JSON` slot, a slot of a concept refining it and each element of a `JSON[]` slot as the object it carries, `{}`, in place of the `{"concept": "native.JSON", "content": {"json_obj": {}}}` envelope, matching the reference projection and the runtime's input shaper, which reads a bare object at a `JSON` position literally; the explicit shape is unchanged.

### Security

- **`PipelexRunner.execute` refuses a pipe code outside the pipe-reference grammar**: a `pipe_code` must be a bare, domain-qualified or package-qualified pipe reference (`answer`, `legal.contracts.answer`, `docproc->extraction.extract_text`, a package alias always followed by a domain, every part matching `[a-z][a-z0-9_]*`), or the runner raises `PipelexRunnerError` before anything is written or the `pipelex` CLI runs, so a code starting with `-` can no longer be read by the CLI as one of its options; `pipelex run pipe` now also receives the code last, behind `--`.

## [v0.28.0] - 2026-11-15

### Changed

- **Standard version `9.0.0` and core error registry `9.0.0` (Breaking)**: the package follows the standard's `v9.0.0` release, which carries `v8.2.0` with it: `MTHDS_STANDARD_VERSION` moved from `8.1.0` to `9.0.0`, so a manifest's `mthds_version` of `>=9.0.0`, as the standard's own examples now read, passes while `^8.0.0`, `8.*`, `~8.2.0` or an exact `8.2.0` no longer does, and a crate stamped with it materializes the native set pinned at `9.0.0`, in which `native.Text`, `native.Html` and `native.JSON` may carry a stored value at `url` with its `size`, `mime_type` and `preview` in place of the inline `text`, `inner_html` or `json_obj`, which are no longer required; and `CORE_ERROR_REGISTRY_VERSION` moved from `8.1.0` to `9.0.0`, with `mthds.protocol.problem.registry` generated from that release's registry, whose codes did not change. `PROTOCOL_VERSION` stays at `2.0.1`.

## [v0.27.0] - 2026-11-06

### Added

- **`categories` in a manifest**: `MethodsManifest` reads the optional `categories` key of `[package]`, the categories a catalog can offer a method under, and `serialize_manifest_to_toml` writes them back as written. An entry that does not match the standard's `^[a-z0-9]+(-[a-z0-9]+)*$` as a whole refuses the manifest, while a repeated entry, the order of the entries and a value no catalog knows never do, and an empty array reads as leaving the key out. `is_valid_category` checks one value.

### Changed

- **Standard version `8.1.0` and core error registry `8.1.0` (Breaking)**: the package follows the standard's `v8.1.0` release: `MTHDS_STANDARD_VERSION` moved from `8.0.1` to `8.1.0`, so a manifest's `mthds_version` of `>=8.1.0`, as the standard's own examples now read, passes while an exact `8.0.1` or a `~8.0.0` no longer does; and `CORE_ERROR_REGISTRY_VERSION` moved from `8.0.1` to `8.1.0`, with `mthds.protocol.problem.registry` generated from that release's registry, whose codes did not change. `PROTOCOL_VERSION` stays at `2.0.1`.

## [v0.26.0] - 2026-10-29

### Changed

- **Standard version `8.0.1`, Protocol `2.0.1` and core error registry `8.0.1` (Breaking)**: the package follows the standard's `v8.0.1` release: `MTHDS_STANDARD_VERSION` moved from `8.0.0` to `8.0.1`, so a manifest's `mthds_version` of `>=8.0.1`, as the standard's own examples now read, passes while an exact `8.0.0` no longer does; `PROTOCOL_VERSION` moved from `2.0.0` to `2.0.1`, the cut that states the order of a files map's refusals, which `read_file_map` already followed; and `CORE_ERROR_REGISTRY_VERSION` moved from `8.0.0` to `8.0.1`, with `mthds.protocol.problem.registry` generated from that release's registry. The titles of the codes a run can raise, and the next steps they give a reader other than the method's author, are reworded for someone following a run of a method they did not write: `pipe.output_invalid`, for one, is now titled "A step's result does not have the structure the method declares" where it read "A pipe's output does not fit its concept". No code, domain, retry verdict, step kind or status changes.
- **Dev tooling: the development Python is pinned in `.python-version`**: the Makefile, uv and CI read the version from that file, `PYTHON_VERSION=<version> make install` still builds `.venv` on another supported version, and each job of the CI matrices now fails unless its environment ran the version the job names. Nothing shipped changes.

## [v0.25.0] - 2026-10-18

### Added

- **The core error registry, generated**: `mthds.protocol.problem.registry` is generated from the standard's core error registry `8.0.0`, vendored byte for byte from the standard's `v8.0.0` release in `vendor/mthds-error-registry/` with its source tag and commit, and gives a constant per core code (`CoreCode`), a typed parameters model per code, reading a number strictly as `JsonInteger` and `JsonNumber` (`mthds.protocol.problem.json_types`) do, never from a string or a boolean, each code's entry (`CORE_CODE_SPECS`) and the readings a client falls back on; `CORE_ERROR_REGISTRY_VERSION` in `mthds.protocol.protocol` declares the version, and `make check-error-registry` fails when the vendored files, the declared version and the generated module disagree.
- **`Problem` and `ProblemItem`**: `mthds.protocol.problem.models` reads the protocol's problem document as received, its undeclared members on `model_extra`, with `effective_domain` and `effective_step_kind` reading a value the protocol does not list by the code's family, `effective_retry` reading an unknown verdict as `no`, `is_retryable` true only for a retry of `yes`, `outcome_is_unknown`, `params_as` to read the parameters as the code's model, and each fault of `errors` and its `suggested_fix` typed; `make_client_problem` in `mthds.protocol.problem.client_problems` states a client's own problem from the registry.

### Changed

- **Standard version `8.0.0` and Protocol `2.0.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moved from `7.0.0` to `8.0.0` and `PROTOCOL_VERSION` from `1.0.0` to `2.0.0`, the release of the standard in which every error is a problem document, so a manifest's `mthds_version` is evaluated against `8.0.0`, and `^7.0.0`, `~7.0.0`, `7.*` or an exact `7.0.0` no longer pass.
- **Every request error carries a problem (Breaking)**: `PipelineRequestError(message, *, problem)` requires the failure as a `Problem`, read on `exc.problem`, and every error this package raises carries one under a registered code: an argument refused before any request leaves, by `options`, `method_files` or the client, carries `client.argument_invalid` naming the argument and the reason, and `RunStillRunningError`, raised on a `202` from `execute` that names its run, carries `client.follow_failed` with the run as the problem's `pipeline_run_id`, while a `202` naming no run raises `ApiResponseError` carrying `client.outcome_unknown`, since the run may exist. `BlobUploadError`, raised when an upload target refuses a blob, carries the target's own problem document, or else the problem its status names, its message never quoting the target's body, which an object store's refusal such as S3's `SignatureDoesNotMatch` fills with the presigned signature and query that grant the write, while `response_body` keeps it whole, and an upload that gets no usable answer raises it too, with `status`, `status_text` and `response_body` `None`, carrying `client.unreachable` or `client.timeout` as a request that creates nothing does, since a blob's upload is safe to repeat, or `client.response_unreadable` when the target is malformed, no URL the client can send to or a header it cannot write, such as a value not in ASCII or holding a line break, its headers never quoted, and a `missing_blobs` answer naming a blob the request did not list raises `ApiResponseError` carrying `client.response_unreadable`, as any success that is not its route's answer does. A subclass built elsewhere passes a problem to the constructor, and every error, the `PipelineRequestError` that `make_argument_invalid_error` raises for a refused argument included, ends `str(exc)` on the problem's next step, on a line of its own.
- **`ApiResponseError` reads every answer as a problem by its code (Breaking)**: a failed answer raises `ApiResponseError` carrying the runtime's problem document, with `status` and `retry_after` filled from the answer when the body leaves them out, and an answer that is no problem document reads as `client.outcome_unknown` when it is a `5xx` on `execute` or `start`, where a gateway may stand in front of a run that started, as the problem its status names for `503` on a route that creates nothing and for `405` on any route, and else as `client.response_unreadable`. A success whose body is not the route's answer reads as `client.response_unreadable` on a route that creates nothing, and on `execute` or `start`, where the runtime accepted the request and the run may exist, as `client.outcome_unknown`, naming the run as its `pipeline_run_id` when the body gives the run's id as a non-empty string; an `execute` or `start` answer whose `pipeline_run_id` is empty names no run, so it reads as `client.outcome_unknown` naming none, as a `202` on `execute` does. Neither raises a pydantic or JSON error, and `str(exc)` then quotes the start of the body the server sent, except a `missing_blobs` success's, whose upload URLs carry the permission to write and which only `response_body` keeps. An error body is decoded refusing `NaN`, `Infinity`, a number past the range of a double and nesting deeper than `MAX_BODY_NESTING` (512 levels, checked before parsing), and reads an integral number such as `2.0` as the integer `2`, as a JavaScript client reads it, while a success body is decoded from its bytes as `Response.json()` decodes it (`decode_success_json`): strictly as UTF-8, so that a body that is not UTF-8 is unreadable rather than read with its bytes replaced, refusing `NaN` and `Infinity`, and otherwise within Python's own limits, so that a run's output nested deeper or holding an integer past a double's range reads whole and its numbers stay as written, a pipe output's `10.0` reaching the caller as a float. The members `type_uri`, `title`, `instance`, `server_message`, `error_type`, `error_domain`, `retryable`, `user_action` and `validation_errors` are gone, read from `exc.problem` instead, and so are `ProblemDocument` and `UserAction`, while `request_id` stays, the problem's own `request_id` member or else the `X-Request-ID` header; `mthds.runners.api.problem.read_error_answer` reads an answer as an `AnswerReading`, its problem and whether that problem is the body's own, as `mthds.protocol.problem.answers.read_answer` does, and the protected `_raise_api_response_error` receives the problem and `problem_from_body`.
- **A request that gets no answer raises `ApiTransportError` (Breaking)**: httpx's transport and decoding exceptions no longer escape a route; the request raises `ApiTransportError`, carrying `client.unreachable` when no request left, `client.timeout` when none came back in time, and on `execute` and `start` `client.outcome_unknown` once the request has left, since the run may exist. An answer whose body cannot be read, such as one whose content encoding cannot be decoded, is no usable answer either, whatever its status: it raises `ApiTransportError` carrying `client.outcome_unknown` on `execute` and `start` and `client.unreachable` on any other route, as the TypeScript client reads it. The client never repeats a request by itself.
- **`ClientNotConfiguredError` replaces `ClientAuthenticationError` (Breaking)**: the client raises it, a `PipelineRequestError` carrying `client.not_configured` and the setting, when no API key or base URL resolves at construction, when the API key holds a character an HTTP header cannot carry, such as a line break or a space at its end, which httpx would refuse to write at every request, when the base URL does not make a valid URL or does not start with `http://` or `https://`, or when `request_timeout_seconds` is set to anything but an `int` or a `float`, never a `bool`, holding a finite number of seconds a float can hold, never negative, each reading as a setting to fix rather than as an unreachable runtime to retry; the key is never quoted, and neither is a `user:password@` written in the base URL, which this error's message and `client.unreachable` name without its userinfo, query and fragment.
- **The validate verdict's items are problem items (Breaking)**: `InvalidValidationReport.errors` replaces `validation_errors`, each fault a `ProblemItem` with its `code`, `detail`, `params`, `location` and `suggested_fix`, both arms carry advisory `warnings` in the same schema, and the invalid arm's `message` is optional; the reports are generic over the item type, and `ValidationDiagnostic` is gone.

## [v0.24.0] - 2026-10-17

### Changed

- **A run's inputs file is out of the method tree (Breaking)**: `list_method_tree` and `list_method_tree_at_root` keep a regular file or a symbolic link named exactly `inputs.json` or `inputs.toml`, at any depth, out of every tree under the new `ExclusionRule.RUN_INPUTS` (`run_inputs`), which a reference refused as not in the tree names in `excluded_by`, while a directory of either name excludes nothing. `read_file_map`, and `PipelexRunner` with it, refuses a key whose last segment is either name as `excluded_name`, so a tree that held such a file has a new digest, and a method ships example inputs under any other name, such as `examples/invoice-inputs.json`.

## [v0.23.0] - 2026-10-17

### Added

- **Sending a method by hash**: `MthdsAPIClient.missing_blobs` and `upload_blob` call the protocol's optional blob routes, typed by `BlobRef`, `MissingBlobsRequest`, `MissingBlobsResult`, `MissingBlob` and `UploadTarget`, and `prepare_files` and `prepare_files_from_contents` build a request's `files` from a listed tree or from bytes at hand: inline when the map, written as compact JSON in UTF-8 so that Base64 counts as its encoded text, is at most `DEFAULT_INLINE_TREE_MAX_BYTES` (256 KiB), or when the runner keeps no blob store, and otherwise uploading only the blobs the runner lacks and sending every file by hash. Files are read and hashed off the event loop, an upload carries exactly its target's headers and never the API key, and a refused one raises `BlobUploadError`, whose URL keeps no userinfo, query or fragment.
- **`VersionInfo.blob_store`**: the `version()` handshake reads whether the runner keeps a blob store, false when the runner does not say.
- **`EmptyMethodTreeError`**: `list_method_tree` and `list_method_tree_at_root` refuse a directory whose own tree is empty with this `MethodTreeRefusedError`, which also carries the listing's `root`, `excluded_files`, `excluded_directories` and `raw_paths`, so a caller that lists a directory to find the packages and repositories nested in it learns them even when the directory holds nothing but nested packages. The refusal's code stays `empty_tree` and its record stays the conformance corpus's, so a caller catching `MethodTreeRefusedError` is unaffected; its message now says when the root is itself a virtual environment.
- **Resolving a file reference over a set of tree paths**: `resolve_reference_in_paths` runs the standard's resolution steps, the same implementation `resolve_reference` runs, in a set of tree paths rather than a `MethodTree`, for a runtime that holds only a tree's listing; with `holder=None` it resolves from the root a reference written in no file of the tree, `is_one_file_tree` gives the one-file tree's refusal, and a refusal as not in the tree names no membership rule, which a set of paths does not record. Steps 1 and 3 in URL context are public as `url_path_of` and `percent_decode_url_path`, which refuses as `reference_invalid`, naming the path, what step 3 refuses, and `lexical_join` takes `holder=None` to join from the root.

### Changed

- **A method travels as `files` (Breaking)**: `MthdsAPIClient.execute`, `start` and `validate`, the `MTHDSProtocol` interface and `PipelexRunner` take the method as `files`, a map from tree path to file entry typed `MethodFiles`, in place of `mthds_contents`, and the protected `_post_validate` seam takes `files` too; an empty map is refused before any request. A runner that still accepts inline `mthds_contents` receives it through `extra`, and `PipelexRunner` writes the map out as a directory for `pipelex run bundle` and `pipelex validate bundle`, refusing a hash entry.
- **Typed file entries (Breaking)**: `encode_file_entry` and `encode_file_map` return `FileEntry` values, a `str`, a `Base64FileEntry` or a `HashFileEntry`, instead of plain dictionaries, and `pydantic_core.to_json` writes them in their wire form.

## [v0.22.0] - 2026-10-16

### Added

- **`mthds.method_tree`**: lists a method tree from a directory or a `.mthds` file named alone (`list_method_tree`, `list_method_tree_at_root`), rooted by Manifest Discovery and filtered by the membership rule, the tree's own `.gitignore` files and `[package] exclude` matched as git matches them, and computes its tree digest. A refused tree raises `MethodTreeRefusedError`, whose `refusal.code` is the conformance corpus's code, and `TreeLimits` stops a walk at a file count, a total size or a file size before any file is hashed, raising `TreeLimitError`.
- **File references and `PipeFunc` modules**: `resolve_reference` resolves a reference written in a bundle field or a template URL by the standard's resolution steps, the first failing step deciding the refusal and a URL with a scheme, an authority or no path left as written, and `locate_function` maps a `function_name` to its module, `<path>.py` or `<path>/__init__.py`, refusing a segment that is not an identifier, is a keyword or changes under NFKC.
- **File entries**: `read_file_map` reads a map of file entries from its JSON text as a receiver of `files` does, against a `BlobStore`, refusing a key given twice, non-canonical Base64 and a `size` written with a fraction or an exponent, and `encode_file_map` writes one, with `Base64FileEntry` and `HashFileEntry` as the strict models of the object forms.
- **`[package] exclude`**: `MethodsManifest.exclude` reads and writes the manifest's exclude patterns, refusing an entry holding a line break.
- **Reading a package's manifest at its root**: `read_package_manifest_at` reads the regular file named exactly `METHODS.toml` in one directory and never looks above it, and `ManifestReadError` is the `ManifestError` raised when a manifest, or a directory on the way to it, cannot be read, or when `METHODS.toml` is not a regular file.

### Changed

- **Standard version `7.0.0` and Protocol `1.0.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moved from `5.0.0` to `7.0.0` and `PROTOCOL_VERSION` from `0.7.0` to `1.0.0`, so a manifest's `mthds_version` is evaluated against `7.0.0`, and `^5.0.0`, `~5.0.0`, `5.*` or `6.0.0` no longer pass. `MthdsAPIClient` still sends a run's bundles as `mthds_contents`, not yet as the protocol's `files`.
- **The lock records tree digests (Breaking)**: a `methods.lock` entry's `hash` is now `digest`, the tree digest of the package's cached copy read back as written, `LockedPackage.hash` is `LockedPackage.digest` and `compute_directory_hash` is replaced by `compute_package_digest`. A lock carrying `hash` is refused by `parse_lock_file` with a message saying `lock` regenerates it, and its old hash is never verified.
- **The package cache holds the package's tree, in a new layout (Breaking)**: `store_in_cache` writes the fetched package's method tree, each file at its tree path and with its permission bits, rather than the whole clone minus `.git/`, and refuses a package whose tree the standard refuses, such as one holding a symbolic link. A copy is written into a hidden sibling directory renamed into place once complete, so an interrupted store is never taken for a cached package, and `write_tree` refuses a destination already holding files. The cache's layout is versioned, a package now living at `{cache_root}/v2/{address}/{version}/`, so a copy written before is never read back as a tree: the package is fetched again, and the old copies under `{cache_root}/{address}/` can be deleted.
- **Manifest Discovery stops at any `.git` entry (Breaking)**: `find_package_manifest` matches `METHODS.toml` and `.git` by their exact names whatever the file system's letter case, and stops at a `.git` file or symbolic link as it stops at a `.git` directory. It asks each directory for those names and lists it only when one answers, so an ancestor that may be searched but not read stands in the way only when it holds such an entry, and that case raises `ManifestReadError`.
- **A dependency's manifest is read at its root only (Breaking)**: the dependency resolver and `make_package_from_directory` read the regular file named exactly `METHODS.toml` in the package's own directory, so a `methods.toml` is no manifest, a linked `METHODS.toml` is refused as a `DependencyResolveError` or a `ManifestError`, and the lookup never walks up to the manifest of the package holding the dependency.

## [v0.21.0] - 2026-10-10

### Changed

- **Standard version `5.0.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moved from `4.0.0` to `5.0.0`, the cut in which a PipeJudge judges the evidence its `prompt` presents and asks its `question` or several `questions`, yes/no criteria declare both answers, and the native set is re-pinned at `5.0.0` with an optional `label` on `Rating`; this package reads no PipeJudge field, and the inputs-template projection takes a `Rating` slot's fields from the descriptor the runner sends, so the claim is the only code that moves, and a compact `Rating` slot's template carries `"label": "label_value"` between `level` and `confidence` once the runner's descriptor states the new field. A manifest's `mthds_version` is evaluated against `5.0.0`, so `>=4.0.0` and `^5.0.0` pass while `^4.0.0`, `~4.0.0`, `4.*` or an exact `4.0.0` no longer does, and `pipelex` stamps the crates it normalizes with `5.0.0`, whose natives are the set pinned at `5.0.0`. `PROTOCOL_VERSION` is unchanged.

## [v0.20.0] - 2026-10-09

### Changed

- **Standard version `4.0.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moved from `3.0.0` to `4.0.0`, the cut in which an input name is a plain name on every pipe and a PipeSequence gains the binding step; this package reads no input name, `batch_over` or sequence step, so the claim is the only behaviour that moves, and `PipeInputContract`'s docstring no longer describes dotted input names. A manifest's `mthds_version` is evaluated against `4.0.0`, so `>=3.0.0` and `^4.0.0` pass while `^3.0.0`, `~3.0.0` or an exact `3.0.0` no longer does, and `pipelex` stamps the crates it normalizes with `4.0.0`. The native set stays pinned at `3.0.0`, and `PROTOCOL_VERSION` is unchanged.

## [v0.19.0] - 2026-10-04

### Changed

- **Standard version `3.0.0` (Breaking)**: `MTHDS_STANDARD_VERSION` moved from `2.0.0` to `3.0.0`, since this package now obeys the standard's `2.1.0` rule that a stuff's `concept` on the wire is the concept's crate key, and the inputs-template projection takes the `3.0.0` verdict natives through the descriptor's own kinds: a compact template keeps the `{concept, content}` envelope of a `Choice` or `Rating` slot, and leaves a `YesNo` slot a bare boolean. A manifest's `mthds_version` is evaluated against `3.0.0`, so `>=2.0.0` and `^3.0.0` pass while `^2.0.0`, `~2.0.0` or an exact `2.0.0` no longer does, and `pipelex` stamps the crates it normalizes with `3.0.0`. `PROTOCOL_VERSION` is unchanged.

### Removed

- **`DictConcept`, and the concept object as a stuff's `concept` (Breaking)**: `DictStuffAbstract.concept` is a `str` again, the concept's ref string, which is what the standard puts on the wire and what the hosted runner now emits. A stuff carrying the concept object in its place, or no concept at all, now fails validation at its `concept`, in a `/v1/execute` body and in the working memory `PipelexRunner.execute` reads from the CLI alike, where the local runner used to reduce the object to a ref and turn a missing concept into the ref `"None"`. Code that read `stuff.concept.code` or `stuff.concept.domain_code` reads the ref string from `stuff.concept`, or from `stuff.concept_ref`, which returns the same string.

## [v0.18.0] - 2026-10-03

### Added

- **`ModelCategory.JUDGMENT`**: the protocol's `judgment` model category, the models a `PipeJudge` names through `JudgmentSetting`, so `models(ModelCategory.JUDGMENT)` filters a runner's deck to them and a deck entry reporting `judgment` reads as the enum member.

### Changed

- **Protocol `0.7.0`: `ModelInfo.type` keeps a category this package does not know (Breaking)**: `PROTOCOL_VERSION` is `0.7.0`, the protocol cut that adds `judgment` and requires a client reading a model list not to fail it on a category it does not recognize. `ModelInfo.type` is now `ModelCategory | str | None`, so such an entry keeps its raw string instead of failing `ModelDeck` validation, and with it the whole `MthdsAPIClient.models()` call; a known category still reads as its `ModelCategory` member. Code that treats `type` as a `ModelCategory` handles the `str` case too.

## [v0.17.0] - 2026-09-27

### Added

- **`ApiResponseError`, `ProblemDocument` and `UserAction`**: the typed error of a non-2xx answer, in `mthds.runners.api.exceptions`, and the lenient read of its RFC 9457 problem document, in `mthds.runners.api.problem`. The error carries the members the `mthds` npm package's `ApiResponseError` keeps — `type_uri` (the problem's `type`), `title`, `instance`, `server_message` (its `detail`), `error_type`, `request_id` (the `X-Request-ID` header when the body has none), `error_domain`, `retryable`, `user_action` and the refusal's `validation_errors` — plus the decoded `problem` whole, the answer's `headers` and the `request_url`, and its `str()` names the request, the status, the reason and the advised next step. It is generic over the diagnostic type of `validation_errors`, and a client built on `MthdsAPIClient` raises its own subclass from every inherited route by overriding the protected `_raise_api_response_error` (see `docs/runners.md`).

### Changed

- **`MthdsAPIClient` routes raise `ApiResponseError` instead of `httpx.HTTPStatusError` (Breaking)**: `execute`, `start`, `validate`, `models` and `version` raise it on any non-2xx answer, whatever the body, so the runner's reason, next step and diagnostics reach the caller instead of httpx's bare status line. A caller that caught `httpx.HTTPStatusError` catches `ApiResponseError` (or its base `PipelineRequestError`) and reads `exc.status`, `exc.headers` and `exc.request_url` where it read `exc.response.status_code`, `exc.response.headers` and `exc.request.url`; the 202 degrade of `execute` still raises `RunStillRunningError`.

### Fixed

- **Request errors survive pickling and copying**: every `PipelineRequestError` subclass, `RunStillRunningError` and `ApiResponseError` included, is rebuilt from its message and attributes without calling its constructor again, so one raised in a process pool or sent through a task queue arrives as itself instead of as a `TypeError` about missing arguments.

## [v0.16.1] - 2026-09-25

### Fixed

- **Project links on PyPI**: `Repository` and `Changelog` pointed at the standard's repository, `mthds-ai/mthds`, and `Documentation` at `docs.mthds.ai`, a host that does not resolve. They now point at this package's repository, its `docs/` directory and its `CHANGELOG.md`; `Homepage` still leads to the standard at `https://mthds.ai`.

## [v0.16.0] - 2026-09-23

### Added

- **Client identification — `MthdsAPIClient` sends a `User-Agent` on every request**, following the workspace spec `docs/specs/client-identification.md`: `[<app_info>] mthds-python/<version> python/<major.minor.micro> (<os>; <arch>)`, so the hosted platform can tell SDK traffic, and the integrator behind it, from other clients. The constructor accepts a Stripe-style `app_info: AppInfo | None` (`name`, optional `version`, `url` and `details`), rendered in front of the library's token and refused with `ValueError` when a field is not a valid token, the `url` is not visible ASCII free of whitespace, `(`, `)`, `;` and `\`, or the header would exceed 512 characters; an empty `version` or `url` counts as absent. The helpers live in the new `mthds.runners.api.user_agent`, and a subclass extends the header through `user_agent_sdk_tokens()` and `init_user_agent(app_info)` (see `docs/runners.md`).
- **`mthds.version`** — `PACKAGE_NAME` and the package release `__version__`, read from the installed distribution metadata and guarded by a test against `pyproject.toml`. It is distinct from `MTHDS_STANDARD_VERSION` and `PROTOCOL_VERSION`.

## [v0.15.0] - 2026-09-18

### Added

- **`mthds.protocol.method_files` — the catalog serialization of a stored method's source**: `MethodFile` (`name` + `content`) and the pair `serialize_method_files` / `parse_method_files` between a list of files and the JSON `[{ name, content }]` string the hosted platform persists for a method's `.mthds` source and its custom PipeFunc `python`. The empty list serializes to `""`, the platform's "no source" sentinel, never to `"[]"`; blank-content entries are dropped in both directions; anything but the named array raises `PipelineRequestError`, including the three constants Python's `json` accepts and `JSON.parse` refuses. It mirrors the `mthds` npm package's `protocol/method_files.ts` edge for edge — blank is ECMAScript-blank, and the bytes are `JSON.stringify`'s down to both surrogate rules, an unpaired one escaped and an adjacent pair combined into the astral character Python alone can spell two ways — so a Python client reads a stored method's bundle from here rather than re-porting the platform's decoder. Python's own number model is kept out of the way too: integers decode as floats, the twin's single number type, so a literal longer than `sys.get_int_max_str_digits()` cannot raise a bare `ValueError` through the typed surface. One divergence from the twin is forced rather than chosen and is documented as such: Python's decoder recurses where `JSON.parse` iterates, so a deeply nested source is refused here and accepted there, at a depth that is an interpreter build constant.
- **`mthds.protocol.options` — the run-source argument surface:** predicates that decide which combinations of `pipe_code`, `mthds_contents`, the bundle encodings `files` / `bundle_b64`, `method_ref` and `method_id` may be sent together (`assert_exclusive_run_sources`, `has_bundle_payload`, `assert_method_ref_pairs_with_nothing`), plus the selector normalization `normalized_selector` / `run_selector_extensions`, which refuses a non-string selector. Nothing in this package calls them, so no client behaviour changes: `MthdsAPIClient` still forwards the keys inside `extra` without interpreting them.

### Changed

- **`ConceptAbstract` names a concept and nothing more, and `StuffAbstract` serializes `concept` as the ref string (Breaking)**: the protocol's concept model keeps `code`, `domain_code` and the `concept_ref` property — `description`, `structure_class_name` and `refines` are gone, since a concept's definition belongs to the library the method loads and never travels beside a stuff, and a runtime that needs one of them in memory declares it on its own subclass. `StuffAbstract` now carries a field serializer on `concept`, so every dump of a stuff emits `{"concept": "<domain>.<Code>", "content": …}` — the wire form the standard's [CLI I/O contract](https://mthds.ai/latest/spec/cli-io-contract/) requires — instead of leaving each runner to reduce the object itself. The dependency-contributed crate key `<package_address>::<domain>.<Code>` is a subclass's to produce, by overriding `StuffAbstract.serialize_concept` under that name: the protocol model holds no declaring package address. The dump is one-way, which is the point rather than an oversight — a `StuffAbstract`, a `WorkingMemoryAbstract` or a `PipeOutputAbstract` can no longer be validated back from its own dump, since the definition such a parse would need is exactly what no longer travels. A consumer that used to re-validate a dump resolves the concept by ref through the library the method loads, the way the input side already does. Which of the two override points a runtime picks decides what this SDK's own output path emits: `DictRunResultExecute.from_pipe_output` reduces a stuff by `concept_ref`, so a `concept_ref` override reaches it and a `serialize_concept` override does not.

## [v0.14.0] - 2026-09-06

### Added

- **Version constraint evaluation helper:** Added `is_mthds_version_satisfied` to `mthds.package.manifest.schema`, letting runtimes evaluate a manifest's `mthds_version` constraint against the implemented `MTHDS_STANDARD_VERSION`. Manifest parsing deliberately skips this check, leaving the decision to warn or fail up to the runtime.
- **Versioning documentation:** Added `docs/versioning.md` defining the four version numbers in play (Standard, Protocol, Package release, and Runner) and how manifest constraints and crate stamps interact with them.
- **New test fixtures:** Expanded the projection fixture corpus to cover `native.Anything` at an input slot and a structured concept using text fields named `url` and `homepage_url`.

### Changed

- **Standard version bump (Breaking):** `MTHDS_STANDARD_VERSION` moved from `1.0.0` to `2.0.0`. Manifest constraints are now evaluated against `2.0.0` (e.g., `>=1.0.0` still passes, but `^1.0.0` no longer does), and `pipelex` now stamps normalized crates with this version. `PROTOCOL_VERSION` remains at `0.6.0`, as the HTTP runner contract and routes are unchanged.
- **Version constant docstrings:** `MTHDS_STANDARD_VERSION` and `PROTOCOL_VERSION` now include docstrings pointing to the governing specification pages and clarifying that these values are copies of standard cuts rather than package-level decisions.
- **Fixture unshapeable records:** Updated the fixture manifest's `unshapeable` array to track a second open engine bug (`L-260902-10eb56`), where the input shaper incorrectly refuses the empty object template for `native.Anything` slots.

### Fixed

- **Compound version constraint parsing:** Fixed `parse_constraint` raising a `SemVerError` on compound constraints containing a space (e.g., `">=1.0.0, <2.0.0"`). Whitespace around blocks is now stripped, aligning the parser with the documented manifest format.
- **Specification site links:** Fixed broken 404 links to the MTHDS specification site across documentation and docstrings; links now use the `/latest/` prefix (e.g., `https://mthds.ai/latest/spec/...`).
- **Fixture README provenance:** Corrected the fixture corpus `README.md` to match the current capture state, adding `output_bundle.mthds` to the bundle list and `output_form.json` to the required copy instructions.

## [v0.13.0] - 2026-09-02

### Added

- **`mthds.protocol.output_form` — the output-form descriptor.** `PipeOutputFormDescriptor` and `OutputForm` mirror the input-form descriptor over the same key set as `pipe_io_contracts` and `input_form`. The descriptor carries a single `field` rather than a `fields` list, since a pipe has exactly one output, and reuses `InputFormField` verbatim rather than declaring a second node union that could drift. It enforces the absence of the input-specific slot facts `presence` and `gating`, failing the parse when a producer supplies them, and states plurality by wrapping the field in a `list` node derived from the contract's multiplicity.
- **A CI gate on the shared protocol fixture corpus.** `.github/workflows/protocol-corpus-parity.yml` checks out `mthds-js` on every pull request and compares `tests/fixtures/protocol/` byte for byte, so a one-sided recapture fails the pull request that causes it instead of surfacing weeks later in `conformance`. It needs no secret — both mirrors are public — and compares against the sibling's branch of the same name when one exists, `dev` otherwise. The file is a vendored copy of `conformance/tests/mthds/fixtures/protocol_corpus_parity_workflow.yml`; edit the canonical copy and re-vendor.
- **`tests/unit/test_protocol_output_form.py`** — parity against the new `output_form.json` capture, covering the shared key set, the absence of both slot facts, and the plural wrap, which is the one rule a type cannot state and the one that fails silently.

### Changed

- **`PipeOutputContract.json_schema` is now required.** The output contract is a closed shape and the member has no default, so a payload from an earlier engine fails the parse. Where an input's schema describes what a caller sends — a plural slot's being a bare array — an output's describes what comes back, which is the concept's content model: a plural output resolves to the list content model rather than a bare array, and a fixed arm carries `minItems`/`maxItems` equal to `item_count`. Since `optional` already states the output may be absent, the schema describes the shape when present and carries no null arm. **(Breaking)**
- **The projection fixture corpus covers the natives whose payload shape the descriptor states openly.** A recapture from `pipelex` `dev` adds a pipe placing `native.JSON`, `native.Dynamic` and `native.Composite` at slot positions. `Dynamic` and `Composite` are structureless, so their node is `unknown` and both renderers agree on the empty mapping; `JSON` carries a required `json_obj`, which puts an unknown node at a required object-field position for the first time and declares a new divergence class, `unknown-empty-object` — the projection renders the empty object where the reference engine fills in a sample pair. `input_form.json`, `pipe_io_contracts.json` and `inputs_template/manifest.json` move with it, and `mthds-js` commits the identical bytes.
- **The corpus suite notices a capture that arrives half-formed.** `test_inputs_template_projection.py` now enforces two properties it always had but never asserted: the README's divergence bullets must match the manifest's declarations in both directions, so a retired class cannot leave its prose behind, and `input_form.json` and `pipe_io_contracts.json` must name the same set of pipes, since they are one capture and nothing outside the contracts file's own parse test read it.

## [v0.12.0] - 2026-09-01

### Added

- **Client-side inputs-template projection** — Added `mthds.protocol.inputs_template`, which generates a fill-in inputs template directly from a pipe's input-form descriptor, letting clients offer templates for methods not on disk (e.g., via `method_ref` or `method_id`) without a server round-trip. It renders in both **compact** (lightweight, for smart-inputs) and **explicit** (`{concept, content}` envelopes) shapes, outputs JSON and TOML, and walks the descriptor rather than runtime content classes (enums take the first choice, fixed `Concept[N]` slots render exactly N elements). Ships with `docs/inputs-template.md` and unit suites (`test_inputs_template_projection.py`, `test_inputs_template_rendering.py`).
- **Deterministic TOML emitter** — Added `mthds.protocol.toml_emitter`, a custom serializer guaranteeing byte-for-byte identical output—including `# concept:` comments and blank-line layout—with the TypeScript twin in the `mthds` npm package, which standard TOML libraries cannot ensure. Covered by `test_toml_emitter.py`.
- **Shared projection fixture corpus** — Added a cross-language fixture corpus (`tests/fixtures/protocol/inputs_template/`) with a `manifest.json` that enforces strict byte parity between the Python and TypeScript projections, ensures full coverage of the closed `FieldKind` vocabulary, tracks deliberate divergences from the reference engine's renderer, and maintains an `unshapeable` record of templates the runtime's input shaper currently refuses.

### Changed

- Updated `README.md` and `docs/runners.md` to reference the new client-side inputs-template projection.

- **The shared projection fixture corpus.** `tests/fixtures/protocol/inputs_template/` pairs each captured pipe's input-form descriptor with the fill-in inputs template a client-side projection must produce from it — the compact and explicit shapes, as JSON and as TOML — and `tests/unit/test_inputs_template_projection.py` holds the corpus to five properties: the whole closed `FieldKind` vocabulary is exercised, every pipe is present in both shapes and both formats, each deliberate departure from the reference engine's own renderer is still visible in the committed bytes, the manifest's `unshapeable` record stays keyed to this corpus, and (skip-gated until `mthds.protocol.inputs_template` lands) the projection reproduces every file byte for byte. That `unshapeable` array is the capture's own statement about which of its pinned templates the runtime's input shaper refuses today: the generator round-trips every projected template through `InputShaper.shape` and records each refusal with the error's class name and the ledger item whose fix retires it, so a template that cannot be filled in and handed back is declared rather than discovered. The corpus is committed identically in `mthds-js`, which runs the twin of that suite, and `conformance` compares the two mirrors file by file — that byte identity is the point, since the two projections are written in different languages and must agree exactly, TOML comment lines included. The descriptor and contract captures are regenerated from the same command and gain a third bundle covering a text field merely named `url` beside a real file position, optional file fields nested inside a structure, and both a fixed `[N]` and a variable `[]` slot over a structured concept, plus a fourth covering OUTPUTS — flat and nested structures, both plural arms, an optional output, a wrapping native scalar and a file-bearing one. That fourth bundle exists because the three before it all resolved to `Text`: a corpus whose every pipe outputs one native scalar can only capture one output descriptor and one output schema, and the two facts most likely to be got wrong would never appear in it.

## [v0.11.1] - 2026-08-28

### Fixed

- The input-form models now publish their real JSON Schema in serialization mode. The wrap serializer shared by every field descriptor carried a `-> dict[str, Any]` return annotation, and pydantic turns such an annotation into the model's serialization schema in preference to the one it would generate — so `TextField.model_json_schema(mode="serialization")` and every one of its siblings came back as an opaque `{"type": "object", "additionalProperties": true}`, with no properties, no `kind` const and no closed shape. That is the mode a server generating response-model schemas asks for, so a FastAPI consumer embedding `PipeInputFormDescriptor` published a `kind`-discriminated union whose arms described nothing. Dropping the annotation restores the per-kind shapes; the models themselves never loosened, and parsing, dumping and slot ordering are unchanged.

## [v0.11.0] - 2026-08-27

### Changed

- The parser now rejects top-level input-form fields that combine `gating: true` with an `optional` presence marker, raising a `ValueError` during parsing. Since an optional slot can be omitted, it can never block a run; this aligns the Python implementation with the specification and the `mthds-js` type pin. Only this negative half of the gating derivation is enforced — on a non-optional field, `gating` stays a stated wire fact. Documentation for `InputFormItemBase` and test coverage (including the `TOP_LEVEL_OPTIONAL_YET_GATING` fixture) were updated accordingly. (Breaking)

## [v0.10.0] - 2026-08-27

### Changed

- Enforced coherence between `required` and `presence` on top-level input-form fields. The parser now rejects contradictory states (e.g., `required: true` with `presence: "optional"`, or `required: false` with `plain`/`force`). **(Breaking)**
- Explicit `null` values on input-form wire slots now fail parsing, enforcing the "absent, never `null`" rule for raw wire mappings. `default_value` is exempt, since `null` explicitly means "no default". Programmatic construction (e.g., `TextField(..., title=None)`) remains fully supported; validation only targets raw wire dictionaries. **(Breaking)**
- Split the input-form descriptor's field union into distinct nameless (`InputFormItem`) and named (`InputFormField`) shapes to enforce rules structurally. A `list`'s `item` uses the nameless union (`TextItem`, `ObjectItem`, etc.) and fails parsing if a `name` is provided; standard fields use the named union (`TextField`, `ObjectField`, etc.), which requires a `name: str`. Base classes were renamed accordingly (e.g., `InputFormFieldBase` → `InputFormItemBase`, `TextValuedFieldBase` → `TextValuedItemBase`). **(Breaking)**
- Updated `docs/runners.md` to document the structural differences and parsing rules between nameless list items and named fields.
- Recaptured protocol parity fixtures using the updated engine (`pipelex` at `bdd853c41`), resolving all previously known divergences from the specification: list items correctly carry no `name`; description-only concepts no longer carry a fabricated `refines: ["native.Text"]`; `native.Date` and `native.Html` now land on the `object` arm, with `native.Html`'s `css_class` correctly marked optional.

### Fixed

- Fixed the Sigstore signing step in the GitHub publish workflow by upgrading `sigstore/gh-action-sigstore-python` from `v3.0.0` to `v3.5.0` (pinned via SHA), resolving deterministic failures caused by the Sigstore TUF trust-root rotation. This broke the GitHub-release half of the v0.9.0 publish; PyPI publication was unaffected.

## [v0.9.0] - 2026-08-26

### Added

- **`mthds.protocol` types the two validate artifacts the standard owns since MTHDS v0.9.0.** Both ride the validation report as the recommended extension fields `pipe_io_contracts` and `input_form`, reachable by declaring them as typed fields on a model that extends the report (`pipe_io_contracts: PipeIOContracts | None = None`, `input_form: InputForm | None = None`) — the same narrowing the SDKs use, with no adapter machinery.
  - **Pipe I/O contracts:** `mthds/protocol/pipe_io_contracts.py` mirrors `docs/spec/pipe-io-contracts.md` — `PipeInputContract`, `PipeOutputContract`, `PipeIOContract`, the `PipeIOContracts` map alias, and the `PresenceMarker` / `IOMultiplicity` enums.
  - **Input-form descriptor:** `mthds/protocol/input_form.py` mirrors `docs/spec/input-form-descriptor.md`, with its `hints` slot shaped by `docs/spec/intent-hints.md` — `FieldKind`, one model per kind behind the `InputFormField` discriminated union, `PipeInputFormDescriptor`, and the `InputForm` map alias.
- **Strict parsing, with the pages' cross-field invariants enforced at the parse.** Both artifacts are closed shapes (`extra="forbid"`), so an unknown member is version drift and fails the parse, while the validate report itself stays extension-open. Alongside the shapes: a slot's `item_count` pairs with its `multiplicity`, a presence marker is never combined with multiplicity (a plural input reports `plain`, a plural output is never `optional`), and `presence` and `gating` are pipe-slot facts that every top-level field states and a nested field or a list's item never carries.
- **A parity fixture pins the models to the reference engine.** `tests/fixtures/protocol/` is captured from the engine and committed byte-for-byte by `mthds-js`, so the two clients mirror each other by measurement rather than by intent. `tests/unit/test_protocol_input_form.py` and `tests/unit/test_protocol_pipe_io_contracts.py` cover the strictness, the closed shapes, and the parity.

### Changed

- **`docs/runners.md` and the `ValidationReport` docstrings** now explain the two validate artifacts and show the typed-field narrowing that parses them off the report.
- **Dev tooling: pylint's type-alias naming rule follows the class naming style** (`typealias-rgx` in `pyproject.toml`), so a wire-named alias such as `PipeIOContracts` passes `make check`. Nothing shipped changes.

## [v0.8.2] - 2026-08-21

### Changed

- **Ruff moves to 0.16.4, matching the version the VS Code extension bundles.** The extension now syncs `pyproject.toml` and `ruff.toml` documents to the language server, because Ruff from 0.16 on lints its own config files. A binary older than that parses those documents as Python source and paints phantom `invalid-syntax` diagnostics across every `pyproject.toml`. Pinning the dev dependency to the exact version the extension ships keeps the editor and the command line on one binary. This is a dev-dependency change: nothing shipped changes.

  Two mechanical conversions ride along, both applied by `ruff check --fix` and therefore not deferrable, since `make lint` would re-apply them on first contact: selector lists in `pyproject.toml` now name rules rather than code them, and `# noqa: CODE` suppressions became `# ruff: ignore[rule-name]`. Of the rules newly reported under `preview`, `too-many-statements-in-try-clause` is ignored globally — shrinking an existing `try` clause changes which statements its handlers cover, so it is an error-handling refactor rather than lint cleanup — and `float-equality-comparison` only under `tests/`, whose float literals round-trip exactly.

- **The `runner_type` property docstrings read as noun phrases.** A property is a value rather than a call, so "The runner type" describes it where "Return the runner type" described a method that does not exist.

## [v0.8.1] - 2026-07-06

### Changed

- **Dev tooling: upgraded pytest to `>=9.0.3` and adopted the pytest-9 config norm.** The dev dependency moves from `pytest>=8.0.0,<9.0.0` to `pytest>=9.0.3`, and the pytest settings switch from the legacy `[tool.pytest.ini_options]` table to the native `[tool.pytest]` table with `minversion = "9.0"`, matching the `pipelex` repo. No change to the shipped package.

## [v0.8.0] - 2026-07-06

### Fixed

- **Blocking `execute()` no longer rejects the hosted runner's enriched `/v1/execute` response.** The Dict wire models (`DictStuffAbstract`, `DictWorkingMemoryAbstract`, `DictPipeOutputAbstract`) were `extra="forbid"`, contradicting the protocol's extension-openness — parsing a hosted `pipelex-api` response (which dumps the full `PipeOutput`: per-stuff `stuff_code` / `stuff_name`, pipe-output `graph_spec` / `tokens_usages` / `working_memory_raw` / assembly errors) raised a pydantic `ValidationError` after the run had succeeded server-side. They are now `extra="allow"` like every other protocol response model; extension fields ride `model_extra`.

### Changed

- **Breaking: dropped Python 3.10 support — `requires-python` is now `>=3.11,<3.15`.** The 3.10 compatibility bridges are gone: `StrEnum` and `Self` are imported directly from the stdlib (`enum` / `typing`, the `mthds._compat` shim is removed), `tomllib` replaces the `tomli` fallback, and the `backports.strenum` / `tomli` conditional dependencies are dropped. Install on Python 3.11 or newer.
- **Breaking: `DictStuffAbstract.concept` is now `str | DictConcept`** — a stuff's `concept` arrives on the wire either as the reduced namespaced ref string (what this SDK's own serialization emits) or as the full concept object the hosted runner dumps, now modeled by the new extension-open `DictConcept` (`code` + `domain_code` typed, the rest in `model_extra`). Use the new `DictStuffAbstract.concept_ref` property to get the ref string regardless of wire form.

## [v0.7.1] - 2026-07-02

### Fixed

- **`MthdsAPIClient(request_timeout_seconds=0.0)` is now honored** as the per-request ceiling instead of silently falling back to the default. The resolution tests presence (`is not None`).

## [v0.7.0] - 2026-07-02

`mthds` is now positioned as the client for the open-source `pipelex-api` runner rather than the hosted MTHDS API: it defaults to a local runner, and `MthdsAPIClient` construction speaks the runner's vocabulary.

### Breaking Changes

- **Default `MTHDS_BASE_URL` is now `http://localhost:8081`** (a local `pipelex-api` runner, using `pipelex-api`'s default port), was `https://api.pipelex.com`. The hosted API is no longer the default target — point `MTHDS_BASE_URL` at any MTHDS-Protocol server to use another. A caller that relied on the implicit hosted default must now set `MTHDS_BASE_URL` explicitly.
- **`MthdsAPIClient.__init__` renamed its arguments** — `api_token` → `api_key` and `api_base_url` → `base_url` — to match the `MTHDS_API_KEY` / `MTHDS_BASE_URL` config keys. Update keyword call sites.
- **Renamed the config surface `mthds.config.credentials` → `mthds.config`.** The credential-flavored names become config-flavored: `load_credentials` → `load_config`, `get_credential_value` → `get_config_value`, `set_credential_value` → `set_config_value`, `list_credentials` → `list_config`, `CredentialSource` → `ConfigSource`, `CredentialEntry` → `ConfigEntry`. Update imports and call sites (`from mthds.config import load_config`).
- **Renamed the `api_url` internal key and `api-url` CLI flag to `base_url` / `base-url`, and the shared env/file key `MTHDS_API_URL` to `MTHDS_BASE_URL`.** All three naming layers now align (`base_url` internal, `base-url` CLI flag, `MTHDS_BASE_URL` env/file). The wire-key rename is coordinated with the `mthds` npm CLI, which makes the same change. Migration: an `MTHDS_API_URL=…` line in an existing `~/.mthds/config` is now an unknown key — ignored on read, preserved on write — so re-set it with `mthds config set base-url <url>` (or rename the key in the file), and update any `MTHDS_API_URL` environment variables.
- **Removed telemetry handling from the Python client.** `is_telemetry_enabled()` and the `telemetry` / `DISABLE_TELEMETRY` key are gone — telemetry lives only in the `mthds` npm client. A `DISABLE_TELEMETRY` line written into the shared config file by that client is harmlessly ignored on the Python side.

### Added

- **`MthdsAPIClient(request_timeout_seconds=…)`** — the per-request timeout is now an overridable constructor argument (default `1200.0`, the runner blocking-execute ceiling).
- **Shared config-dialect conformance fixture.** The `~/.mthds/config` dotenv dialect is now pinned by a spec (workspace `docs/specs/mthds-config-file.md`) and a shared case fixture whose canonical copy lives in the `conformance` repo; this package vendors a byte-identical copy (`tests/fixtures/config_dialect_cases.json`, drift-gated by conformance) and runs every case in its own unit suite (`tests/unit/test_config_dialect.py`), so the Python and TypeScript parsers cannot silently diverge.

### Changed

- **Config-file parsing splits lines on `\n` only**, per the config-file spec. Previously `splitlines()` also treated a lone `\r` (and other Unicode line boundaries) as line separators, diverging from the `mthds` npm client; a lone `\r` now stays inside the surrounding value. Files using `\n` or `\r\n` line endings parse exactly as before.

## [v0.6.1] - 2026-06-30

### Fixed

- **`guard-branches.yml`: the `protect-workflows` job no longer silently passes.** Under `pull_request_target` the `actions/checkout` default is the BASE branch, so `git diff FETCH_HEAD HEAD` was comparing base-against-base and never saw a fork's workflow edits. The checkout now pins `ref: github.event.pull_request.head.sha` (safe here — the job only fetches/diffs/greps, it never executes the untrusted tree).
- **`guard-branches.yml`: the `protect-workflows` association gate now blocks all external authors.** The previous `author_association == 'CONTRIBUTOR'` check skipped `FIRST_TIME_CONTRIBUTOR` / `FIRST_TIMER` / `NONE`, letting first-time external authors modify workflow files unguarded. Inverted to a maintainer allow-list (`OWNER` / `MEMBER` / `COLLABORATOR`).
- **`tests-check.yml`: dropped `id-token: write` from the `matrix-test` job.** The job runs untrusted PR code but no step uses OIDC, so the unused permission only created a path to mint a repo OIDC token. Reduced to `contents: read` (least privilege).

## [v0.6.0] - 2026-06-30

`mthds` becomes **protocol-only and brand-neutral**: it now mirrors the MTHDS Protocol's five routes and nothing more, and its `/validate` surface carries only the standard's neutral verdict shapes. Two hosted-API / Pipelex-branded extensions move out of `mthds` into `pipelex-sdk` (`PipelexAPIClient`), which builds on this base — the durable run lifecycle (polling a started run to completion by id) and the Pipelex narrowing of the validation verdict union. This completes the MTHDS-vs-Pipelex brand boundary on these surfaces and mirrors the `mthds-js` / `@pipelex/sdk` split on the TypeScript side.

### Breaking Changes

- **Removed the durable run lifecycle from `MthdsAPIClient`.** The `get_run_status`, `get_run_result`, `wait_for_result`, and `start_and_wait` methods are gone. They live in `pipelex-sdk`'s `PipelexAPIClient` now (which adds a bare-runner blocking-execute fallback on top). `execute`, `start`, `validate`, `models`, and `version` — the protocol routes — are unchanged.
- **Removed the run-lifecycle models module `mthds.runners.api.runs`.** `RunStatus`, `RunPublic`, `RunRead`, `RunResults`, the `RunResultRunning` / `RunResultCompleted` / `RunResultFailed` discriminated union (`RunResultState`), `PollInfo`, and `WaitForResultOptions` are no longer part of this package; they live in `pipelex-sdk` (`pipelex_sdk.runs`).
- **Removed the lifecycle errors from `mthds.runners.api.exceptions`.** `RunFailedError`, `RunTimeoutError`, and `RunLifecycleUnavailableError` are gone (they now live in `pipelex-sdk`). `ClientAuthenticationError` and `RunStillRunningError` — the latter being the protocol's optional 202-degrade signal raised by `execute` — remain.
- **Removed the Pipelex validation narrowing from `mthds.runners.api.models`.** `PipelexValidationReport`, `PipelexInvalidReport`, `PipelexValidationResult`, `PipelexValidationResultAdapter`, `ValidationErrorItem`, `ValidationErrorCategory`, `ValidatedPipeEntry`, and `DryRunStatus` are gone from this package; they are Pipelex-branded implementation envelopes and now live in `pipelex-sdk` (`pipelex_sdk.validation_models`). The neutral protocol bases they narrowed — `ValidationReport`, `InvalidValidationReport`, `ValidationResult`, `ValidationDiagnostic` (in `mthds.protocol.models`) — are unchanged.
- **`MthdsAPIClient.validate()` now returns the protocol-neutral `ValidationResult`** (`ValidationReport | InvalidValidationReport`), not the Pipelex narrowing. Implementation-specific artifacts (structural blueprints, `rendered_markdown`, etc.) ride `model_extra`; a consumer that wants them typed uses `pipelex-sdk`'s `PipelexAPIClient`, whose `validate()` narrows the same 200 body to `PipelexValidationReport` / `PipelexInvalidReport`.

### Added

- **`MthdsAPIClient._post_validate(...)`** — a protected transport seam (alongside `_send` / `_url` / `_build_run_body`) that builds + sends the `/validate` request and returns the raw 200-diagnostic response, leaving the verdict-union parse to the caller. The `pipelex-sdk` subclass reuses it to parse the same body into its Pipelex-branded narrowing without re-implementing the wire call.

### Unchanged

- The `Dict*` wire models (`DictStuffAbstract`, `DictWorkingMemoryAbstract`, `DictPipeOutputAbstract`, `DictRunResultExecute`, `MAIN_STUFF_NAME`) stay in `mthds.runners.api.models`. They are brand-neutral and a shared wire contract — the in-process `PipelexRunner`, the API client, and the `pipelex` runtime all build on them.

## [v0.5.0] - 2026-06-18

The 200-diagnostic `/validate` contract: a produced verdict — valid or invalid — rides a 200 body discriminated on `is_valid`; non-2xx is reserved for "no verdict could be produced". Brings `mthds-python` in line with the MTHDS Protocol (`mthds-protocol.openapi.yaml`) and its `mthds-js` twin.

### Breaking Changes

- **`ValidationReport` is now the VALID arm of a discriminated union.** It carries the `is_valid: Literal[True]` discriminant; an invalid bundle is the sibling `InvalidValidationReport` (`is_valid: false`, with `validation_errors[]`) returned at **200**, not a 422 RFC 7807 problem. `POST /validate` is 200-diagnostic.
- **`MthdsAPIClient.validate()` returns `PipelexValidationResult` and no longer raises on an invalid bundle.** It reads the verdict from the 200 body discriminant; `httpx.HTTPStatusError` now surfaces only for no-verdict responses (request-shape 422, 401/403, 5xx). Previously an invalid bundle (then a 422) raised — under the new server contract that 422 became a 200, which the old `raise_for_status()`-then-parse path would have silently mistaken for valid.
- **`MTHDSProtocol.validate()` and `PipelexRunner.validate()` return `ValidationResult`.** The local CLI runner keeps surfacing an invalid bundle as a raised `PipelexRunnerError` (the CLI's exit code) — a documented divergence from the wire's 200 invalid arm.

### Added

- Protocol wire models: `ValidationDiagnostic` (neutral `category` + `message` base — named to stay distinct from `pydantic.ValidationError`), generic `InvalidValidationReport`, and the `ValidationResult` discriminated union.
- Pipelex narrowing (`mthds.runners.api.models`): `ValidationErrorItem`, `ValidationErrorCategory` (closed set incl. `dry_run`), `ValidatedPipeEntry`, `DryRunStatus`, `PipelexValidationReport`, `PipelexInvalidReport`, `PipelexValidationResult`.
- Generic `extra` passthrough on `validate()` (mirrors `execute`/`start`) — server-specific extension args merge into the request body as top-level properties; protocol args (`mthds_contents`, `allow_signatures`) inside `extra` are rejected client-side with `PipelineRequestError`. Server extensions like `mthds_sources` (per-content source names threaded onto each diagnostic's `source`) ride it. The local `PipelexRunner.validate()` rejects any `extra` (the CLI runner defines no extension args).
- Typed `rendered_markdown: str | None` on both `PipelexValidationReport` and `PipelexInvalidReport` — the opt-in Pipelex-API presentation extra (the server-rendered Markdown view of the verdict, present only when the request asked for it via `render: ["markdown"]`) is now a first-class field on both verdict arms instead of riding `model_extra`. SDK peer of the `mthds-js` parity change.

### Changed

- The validate consumer reads the body discriminant instead of `raise_for_status`-on-invalid; the abstract interface, the local runner, and the docs are aligned to the contract.

## [v0.4.1] - 2026-06-11

### Fixed

- Fixed protocol version (0.1.0 -> 0.6.0)

## [v0.4.0] - 2026-06-11

The MTHDS Protocol release: `mthds-python` is reorganized around the [MTHDS Protocol](https://mthds.ai) standard — one `/v1` HTTP surface, a slim `mthds.protocol` package, and per-runner implementations under `mthds.runners`.

### Breaking Changes

- **`RunnerProtocol` → `MTHDSProtocol`.** The runner abstraction now mirrors the protocol's five routes: `execute` (was `execute_pipeline`), `start` (was `start_pipeline`), plus the new `validate`, `models`, `version`. `execute`/`start` carry the protocol's basic args only — `pipe_code`, `mthds_contents`, `inputs`, `output_name`, `output_multiplicity`, `dynamic_output_concept_ref` — plus a generic `extra` mapping for server-specific extension args (protocol args inside `extra` are rejected client-side).
- **Package restructure — `mthds.client` is gone.** The protocol lives in `mthds.protocol`: `protocol.py` (`MTHDSProtocol`), `models.py` (the wire models), `exceptions.py` (`PipelineRequestError`), and the domain shapes `concept` / `stuff` / `working_memory` / `pipe_output` / `pipeline_inputs`. Implementations live in `mthds.runners`: `api.client` (`MthdsAPIClient`), `api.models` (Dict wire models + `DictRunResult`), `api.runs` (hosted polling), `api.exceptions`, and `pipelex.runner` (`PipelexRunner`). The `mthds.models` package, the `create_runner` factory (`registry.py`), and `ApiRunner` are removed — construct the runner you need directly. Layering is strict: `mthds.protocol` depends on nothing under `mthds.runners`.
- **Single `/v1` base path.** `MthdsAPIClient` composes every endpoint as `{MTHDS_API_URL}/v1/{endpoint}`; the old `runner/v1` / `platform/v1` prefixes are gone. Requires the hosted MTHDS API after the `/v1` cutover, or a `pipelex-api` image that mounts at `/v1`.
- **No request model.** There is no `RunRequest` class; the runner assembles the request body from the basic args + the `extra` passthrough and serializes it with `pydantic_core.to_json` (which handles pydantic `inputs`). A server that wants a typed request model (e.g. pipelex-api) defines its own.
- **Two run responses, one per route.** `execute` answers with `RunResultExecute{pipeline_run_id, pipe_output}` (both required — a completed run always has output); `start` answers with `RunResultStart{pipeline_run_id}` (just the authoritative id; the output is delivered later, out of band). Both are extension-open (`extra="allow"`): run states, timestamps, output naming, workflow ids ride `model_extra`, never named by the SDK. There is no `StartAck` / `RunState`, and the request side carries no `pipeline_run_id` (a client-supplied run id is an extension arg via `extra`).
- **Discovery/validation response models slimmed, extension-open.** `VersionInfo` = `{protocol_version, runner_version?}` (runner_version optional); `ValidationReport` declares no body fields (the 200 IS the verdict); `ModelDeck` = `models[{name, type}]`. Everything else a server returns rides `model_extra` — the response-side mirror of the request-side `extra`.
- **Config unified to `~/.mthds/config`.** The client reads/writes the same dotenv file and `MTHDS_*` keys as the `mthds` CLI (mthds-js). Legacy support is dropped: `~/.mthds/credentials`, `config.json`, `.env.local`, and the `PIPELEX_API_URL` / `PIPELEX_API_KEY` read aliases.

### Added

- `validate(mthds_contents, allow_signatures)` → `ValidationReport`; `models(category)` → `ModelDeck`; `version()` → `VersionInfo` — on both `MthdsAPIClient` and `PipelexRunner` (the local CLI runner implements `validate` + `version`; `models` / `start` raise `NotImplementedError`).
- The hosted run-lifecycle extension on `MthdsAPIClient`: `start` (202), `get_run_status`, `get_run_result`, `wait_for_result`, and `start_and_wait(...)` — the whole async lifecycle in one call. Bare runners (no run store) raise `RunLifecycleUnavailableError`.
- Typed errors `RunStillRunningError` (a `202` degrade on `execute`) and `RunLifecycleUnavailableError`.

### Docs

- Library-first README — `mthds-python` has no CLI (the `mthds` CLI ships as the npm package); `CLI.md` removed. Protocol + runners reference in `docs/runners.md`.

## [v0.3.0] - 2026-04-29

### Breaking Changes

- **`dynamic_output_concept_code` → `dynamic_output_concept_ref`** — Renamed across `RunnerProtocol`, `MthdsAPIClient`, `ApiRunner`, `PipelexRunner`, and `PipelineRequest`. The HTTP request body key consumed by `PipelineRequest.from_body()` is also renamed; API callers must update their payloads accordingly. Aligns the parameter name with pipelex core, where this value is a concept ref (e.g. `document_qa.ReferenceCount`), not a bare code.

## [v0.2.0] - 2026-03-19

### Breaking Changes

- **`mthds_content` → `mthds_contents`** — All runner protocol methods (`execute_pipeline`, `start_pipeline`) and `PipelineRequest` now use `mthds_contents: list[str] | None` instead of `mthds_content: str | None`. This applies to `RunnerProtocol`, `MthdsAPIClient`, `ApiRunner`, and `PipelexRunner`. Callers passing a single bundle content string should wrap it in a list: `mthds_contents=[content]`.
- **`PipelineRequest.from_body()` legacy compat** — `from_body()` still accepts `mthds_content` (singular) in request bodies for backward compatibility, wrapping it into a single-element list.

## [v0.1.1] - 2026-03-12

### Changed

- **Cross-package reference validation deferred to runtime** — `PackageVisibilityChecker.validate_cross_package_references()` is now a no-op. Cross-package refs (the `->` syntax) are resolved at runtime by the consuming runtime (e.g., Pipelex's address-based dependency loading), which has visibility into installed method packages. The base `mthds` layer only sees manifest and bundle metadata and cannot determine whether a referenced package is installed.

## [v0.1.0] - 2026-03-02

### Breaking Changes

- **Method names: strict snake_case** — `METHOD_NAME_PATTERN` now enforces snake_case only (pattern `[a-z][a-z0-9_]{1,24}`). Hyphens are no longer allowed — names like `my-method` must become `my_method`.

## [v0.0.7] - 2026-03-01

### Added

- Added `clone_default_branch()` to `mthds/package/vcs_resolver.py` — shallow-clones a git repository's default branch (`git clone --depth 1`), alongside the existing `clone_at_version()`. Same error handling pattern (catches `FileNotFoundError`, `CalledProcessError`, `TimeoutExpired` → raises `VCSFetchError`).
- **`main_pipe` must be in exports** — added `validate_main_pipe_in_exports` model validator to `MethodsManifest`. When `main_pipe` is set, it must appear in at least one domain's exported pipes, otherwise a `ManifestValidationError` is raised.

### Changed

- **Moved models from `mthds.client.models` to `mthds.models`** — `concept`, `pipe_output`, `pipeline_inputs`, `stuff`, and `working_memory` modules relocated to a top-level `mthds/models/` package. All internal imports (`client`, `pipeline`, `protocol`, `runners`) updated accordingly. The old `mthds/client/models/` directory has been removed.

## [v0.0.6] - 2026-02-25

### Breaking Changes

- **`[dependencies]` removed from METHODS.toml** — the `dependencies` field has been removed from `MethodsManifest`. A `[dependencies]` section in METHODS.toml now raises a `ManifestValidationError`. The `PackageDependency` class has been moved internally to `dependency_resolver.py` for backward compatibility with the resolver and lock file modules.

### Added

- **`name` field on `MethodsManifest`** — optional method identifier (2-25 lowercase chars, regex `^[a-z][a-z0-9_-]{1,24}$`).
- **`main_pipe` field on `MethodsManifest`** — optional default pipe code to execute (must be valid snake_case pipe code).
- **Method discovery module (`installed_methods.py`)** — `discover_installed_methods()` scans `~/.mthds/methods/` (global) and `./.mthds/methods/` (project-local) for installed methods with METHODS.toml manifests. Includes `find_method_by_name()` and `find_method_by_exported_pipe()` lookup functions.
- **New exceptions** — `MethodNotFoundError`, `DuplicateMethodNameError`, `AmbiguousPipeCodeError`, `PipeCodeNotFoundError` for method discovery error handling.

## [v0.0.5] - 2026-02-24

- bump to redeploy

## [v0.0.4] - 2026-02-24

- pytest and vscode settings
- removed CLI

## [v0.0.3] - 2026-02-23

### Changed

- Move all METHODS.toml validation logic into the `MthdsPackageManifest` Pydantic model via a `model_validator(mode="before")`, so the model can be constructed directly from a raw TOML dict (`MthdsPackageManifest.model_validate(raw)`). Simplify `manifest_parser.py` from ~155 lines of manual validation to a thin TOML-parse + `model_validate` wrapper.

### Added

- Add `bundle_scanner` module (`mthds/packages/bundle_scanner.py`) with `scan_bundles_for_domain_info()` and `build_domain_exports_from_scan()` for scanning `.mthds` files and building `DomainExports` from scan results.
- Add `bundle_metadata` module (`mthds/packages/bundle_metadata.py`) with minimal `BundleMetadata` model for visibility checking.
- Add `visibility` module (`mthds/packages/visibility.py`) with `PackageVisibilityChecker` enforcing MTHDS visibility rules: pipes default to private, only exported or `main_pipe` pipes are public across domains, and cross-package references must use declared dependency aliases.
- Add full unit test suite for METHODS.toml parsing and validation (`tests/test_manifest.py`, 62 tests).
- Add pytest configuration in `pyproject.toml` and Makefile targets: `test`, `test-with-prints`, `t`, `tp`, `gha-tests`, `agent-test`.

## [v0.0.2] - 2026-02-19

- Fix StrEnum compatibility for Python 3.10: use `sys.version_info` guard instead of `try/except ImportError` in `_compat.py` so that mypy and pyright resolve the type correctly on all supported Python versions.

## [v0.0.1] - 2026-02-17

- Initial release: The Python interface for methods — base structures for structured outputs and the base runner for executing methods via API.
