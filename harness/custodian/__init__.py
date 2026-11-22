"""Held-out custody (decover-eval PLAN M1.4, M7.2; LC-16).

Held-out tasks are written by the data contractor, who is also their custodian, and
must never be seen by anyone who tunes Decover or by the build agent. This package keeps
them encrypted at rest (age format, to the custodian's key), runs only for the custodian
role, decrypts only in memory, prints counts and aggregates only, and logs every access
in a hash-chained log.

On a machine others control, this is procedural protection, not a cryptographic one:
whoever controls the machine can read memory during a custodian command. The recommended
setup (STATUS open question Q1 / O-8) is that the custodian runs held-out campaigns from
their own machine.
"""
