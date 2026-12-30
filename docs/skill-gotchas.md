# Skill gotchas

- `references/platform-ps1.md` — mkpsxiso 2.30 joins multi-BIN dumps. Split at Track 2 INDEX 00 to preserve the 150 pregap sectors in the audio file and keep the data track byte-identical.
- `references/pipeline.md` §Extract — a VM HALT can precede more valid bytecode. Stopping there missed 100 viewer blocks in two SCRP files. Walk to the CODE boundary and cross-check every LEA.
