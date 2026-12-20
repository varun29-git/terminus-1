# LM Studio Hub listing

Published at [hobermallow/terminus-1](https://lmstudio.ai/hobermallow/terminus-1),
revision 3. Install through Discover or the CLI.

```sh
lms get hobermallow/terminus-1
```

The checked-in [model.yaml](model.yaml) is the published metadata. It points to
the HF GGUF repository, sets an 8,192-token initial context, and declares an
**Enable Thinking** control using the embedded template's `enable_thinking`
variable. Thinking starts off. The model supports English and seven Indian
languages. Tool-call support is declared; applications must validate arguments
and returned results.

To maintain the Hub entry, sign in to the owner account, clone its metadata,
review changes, then publish a revision. This does not require uploading the
weights again.

```sh
lms login
lms clone hobermallow/terminus-1 terminus-hub
cd terminus-hub
# Review model.yaml and README.md changes here.
lms push --yes --write-revision
```

The CLI accepted and published revision 3. UI rendering and inference behavior
of that revision have not been independently checked in a clean LM Studio
installation. See the [local setup guide](../../quickstarts/lmstudio.md).
