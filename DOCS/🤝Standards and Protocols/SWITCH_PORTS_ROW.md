# The `ports` leaf names one decoded row shape, and only one crate conforms to it

> Companion to `NAMING_GLOSSARY.md` and
> `TOPIC_RENAME_CHECKLIST.md`.
> Written for `PLAN-759.01`, which found two switch agents publishing a leaf
> called `ports` whose payloads had nothing in common but the name.

A leaf name in `APK.audio/System/Protocols/{proto}/Device/{host}/{leaf}` is a
promise about the **payload**, not just an address. A subscriber that renders
"the ports table" must not have to ask which switch answered.

---

## The ruling

**`ports` names a decoded row shape.** A crate may publish `ports` only if every
key on every row is a name this repository chose and can defend. A crate that
republishes a vendor's own JSON verbatim publishes it under a **different leaf
name carrying the `-vendor` suffix**, because the keys on that object were
chosen by the vendor and can change on a firmware release with no error message
worth reading.

Conforming today: **`apkaudio-trendnet`** — `src/mib.rs`'s `COLUMNS`, decoded out
of MIB-II, IF-MIB and EtherLike-MIB.

Not conforming: **`apkaudio-netgear`** — its M4350 REST body is passed through
untouched, so its leaf is `ports-vendor`.

## The row

An array, one object per interface, each carrying an `ifIndex` number and sorted
by it. `COLUMNS` in
`mib.rs`
is the definition; this table is its reading.

| Key | Required | Meaning |
|---|---|---|
| `descr` | yes | `ifDescr` — the switch's own name for the interface. |
| `type` / `typeName` | yes | `ifType` as its IANA code, and the name for it when one is known. |
| `speedBps` | yes | `ifSpeed`, bits per second as the switch reported it. |
| `mac` | yes | `ifPhysAddress`. Omitted, not `""`, on a logical interface that has none. |
| `admin` / `adminCode` | yes | `ifAdminStatus` as a word, and the RFC 2863 code. |
| `oper` / `operCode` | yes | `ifOperStatus` as a word, and the code. `notPresent` is not `down`. |
| `inOctets` · `outOctets` | yes | 32-bit counters, published as counters. Nothing here computes a rate. |
| `inErrors` · `outErrors` | yes | 32-bit error counters. |
| `alias` | no | `ifAlias`, `ifXTable` — what an operator typed into the web UI. |
| `duplex` / `duplexCode` | no | `dot3StatsDuplexStatus`, EtherLike-MIB. Absent on a non-ethernet-like interface rather than wrong. |

An optional key is **absent**, never null and never a guess. A display reads the
absence as "this switch was not asked to know that".

## Why NETGEAR was renamed rather than decoded

Both were defensible; this is the evidence that decided it. The M4350's
`swcfg_ports_status` row carries four fields — `portId`, `linkStatus`, `speed`,
`portDesc` — and the row above needs twelve. There is no `ifIndex` to key on, no
MAC, no octet counters and no error counters anywhere in the body, and `speed`
is a display string (`"10G Full"`) that fuses two of the columns and is
documented nowhere in this tree. Decoding it would produce four keys agreeing
and eight absent, which is the same fault with a smaller number on it.

That is a decision about **today's evidence**, not a permanent one. When an
M4350 has been walked and its body written down the way `mib.rs` writes SNMP
down, a decoder can be written and `apkaudio-netgear` may then publish `ports`
as well. Until then the leaf name tells the truth about what is on it.

## Known non-conformance, named rather than hidden

`device` has the same fault: `apkaudio-trendnet` publishes the SNMP system group
under SNMP's own names, and `apkaudio-netgear` publishes `deviceInfo` under
NETGEAR's. `PLAN-759.01` scoped itself to `ports` and this document does not
pretend otherwise. `poe` and `neighbors` are NETGEAR pass-throughs too, but no
second crate publishes either, so nothing yet claims they are shared.

## Renaming a leaf is a broker sweep

`ports-vendor` is a new topic segment. Everything in
`TOPIC_RENAME_CHECKLIST.md` applies: the code
changes atomically and the broker does not, so a retained
`…/Device/{host}/ports` published by a NETGEAR agent before this change will sit
on the bus wearing the conforming name and carrying a non-conforming payload
until it is swept.
