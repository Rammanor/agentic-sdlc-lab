# 0013: Reject titles with no visible characters

Status: Accepted (2026-12-30)

## Context
Issue #58: a title of only a zero-width space was accepted and showed as
blank. Trimming removes whitespace but not other invisible characters.

## Decision
`POST /tasks` returns 422 and saves nothing if the trimmed title has no
visible character. A character is invisible if its Unicode category is `Cc`,
`Cf`, `Zs`, `Zl` or `Zp`, or if it is on the short list in `app/main.py`.
Everything else is visible, including unassigned (`Cn`) and private use
(`Co`) characters, so an emoji newer than Python's Unicode data is not
rejected. Titles are only rejected, never stripped or normalised further:
invisible characters in an accepted title are kept.

## Alternatives
Stripping invisible characters: breaks joined emoji and Persian text.
Categories alone: miss variation selectors, Hangul fillers and blank Braille.
A Unicode library: a new dependency for one check.

## Consequences
The short list is maintained by hand. A title made only of `Cf` characters
that some fonts draw, such as U+0600, is also rejected.
