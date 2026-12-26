# 001 · Local collection boundary

Accepted. One Python service owns SQLite and a private Unix socket. Use the standard library including argparse to keep service and headless installs dependency-free. GTK and Shell are independent clients. No HTTP listener. Accept small unobserved gaps after crashes in exchange for never guessing missing time. Use a process wrapper with inherited terminal descriptors. Provider hooks that would require inspecting prompts, tools or transcripts are out of scope. Manual imports are metadata only.
