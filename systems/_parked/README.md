# Parked lanes (never deleted)

Lanes made by tools/channel_factory.py that are not running. A parked lane has its workflows INSIDE its own folder
(`workflows/`), so nothing in it runs. `python tools/channel_factory.py activate --slug <slug> --owner-done` brings one back;
`park` sends a live lane here. Docs: studio-private _parked/<slug>/HANDBOOK.md and PLATFORM.md (E4).

| lane | parked | why |
|---|---|---|
| demo | 2026-12-20 11:31 PM CT | proof that the factory makes a whole lane that passes its own 8 tests; never meant to post |
