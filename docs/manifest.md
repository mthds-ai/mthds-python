# The manifest

`mthds.package.manifest` reads and writes a package's `METHODS.toml`, as the standard's [manifest format](https://mthds.ai/latest/spec/manifest-format/) defines it. That page is the reference for what each key means; this one says what this package does with them.

`parse_methods_toml` returns a validated `MethodsManifest`. It raises `ManifestParseError` when the text is not valid TOML and `ManifestValidationError` when the manifest breaks a rule of the format, a key or a section the format does not define included, since the model is closed. `serialize_manifest_to_toml` writes a manifest back, leaving out an optional key that holds nothing.

Two keys have a page of their own here: `mthds_version` in [versioning](./versioning.md), and `exclude` in [the method tree](./method-tree.md).

## Categories

```toml
[package]
address     = "github.com/acme/legal-tools"
version     = "0.3.0"
description = "Legal document analysis"
categories  = ["legal", "customer-support"]
```

```python
from mthds.package.manifest.parser import parse_methods_toml

manifest = parse_methods_toml(methods_toml_text)
manifest.categories  # ["legal", "customer-support"]
```

`categories` declares the categories a method belongs to, so that a catalog can offer it to a person browsing by category.

- **An entry must match the standard's pattern as a whole**, `^[a-z0-9]+(-[a-z0-9]+)*$`: runs of lowercase ASCII letters and digits, joined by single hyphens. An entry that does not, such as `Legal`, `customer_support` or `-legal`, refuses the manifest with `ManifestValidationError`, and so does a value that is not an array of strings. `is_valid_category`, in `mthds.package.manifest.schema`, checks one value.
- **The values belong to each catalog.** The standard lists none, so this package has no list either: any value that matches the pattern is accepted, and deciding which ones mean something is the catalog's work.
- **Repeats and order mean nothing and stay as written.** `["legal", "legal"]` is accepted and reads back as that same list, so the package neither sorts nor removes anything, and a reader that needs a set makes one. A manifest rewritten with `serialize_manifest_to_toml` carries the entries as they were.
- **An empty array declares no category**, as leaving the key out does. Both read as `[]`, and neither is written back.

## Result line and example inputs

```toml
[package]
address     = "github.com/acme/nda-review"
version     = "1.2.0"
description = "Review an NDA clause by clause against the company playbook"
main_pipe   = "review_nda"
result_line = "{{ output.clauses | length }} clauses reviewed"
examples    = ["examples/mutual-nda.json"]
```

`result_line` is a Jinja2 template wording a finished run of the main pipe in one line, reading the main pipe's output as `output`, and `examples` lists files of the method's tree, each holding a complete set of example inputs for the main pipe. `MethodsManifest.result_line` reads as `None` and `MethodsManifest.examples` as `[]` when the manifest leaves them out, and `serialize_manifest_to_toml` writes back each one the manifest declares, as written.

The model checks the rules a manifest can break on its own, and `ManifestValidationError.reason` names the `method.package_invalid` reason the manifest format gives each one, as a `ManifestPackageReason`:

- **Both keys require the manifest's own `main_pipe`.** A `result_line` without one is refused with `result_line_without_main_pipe`, and a non-empty `examples` without one with `examples_without_main_pipe`. An empty `examples` array declares no example, as leaving the key out does.
- **A result line holds something.** An empty template, or one holding only white space, which would render to no line at all, is refused with `result_line_invalid`.

Every other refusal of a manifest, such as a key the format does not define or a value of the wrong type, leaves `reason` at `None`, for the runtime to report under a reason of its own. A caller that validates a manifest with `MethodsManifest.model_validate` itself reads the same reason from pydantic's `ValidationError` with `manifest_rule_reason`, in `mthds.package.manifest.parser`.

The rest is the runtime's to judge, because it needs what a manifest alone does not hold: whether the template parses as Jinja2 and reads no free variable but `output`, which needs a template engine and is reported as `result_line_invalid`; whether each example names a file of the tree, which needs the tree and is reported as `method.resource_missing`; and whether each file holds a valid set of inputs for the main pipe, which needs the resolved library and is reported as `example_invalid`, the one member of `ManifestPackageReason` this package never raises. Rendering the line when a run succeeds, and offering the examples, are the runtime's as well.
