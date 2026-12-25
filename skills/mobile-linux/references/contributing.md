# Getting a change merged

A maintainer has little time and no context. Make the change easy to believe and quick to read.

## What is worth sending
- A fix for something other people hit, in the layer that owns it.
- **A test of somebody else's fix on real hardware.** Omamobile has many fixes nobody has run on a phone. This is cheap for us and unblocks them.
- A cause, even without a fix. A bug understood is most of the work.

Look first: open and closed issues, open pull requests, the device notes. If someone is on it, help theirs.

## Shape
- **One idea per pull request,** the smallest change that is right. Split off a part that stands on its own.
- **The first sentence says what a person saw before and what they see now.** Then the cause, then why this is the right place to fix it.
- **Say what ran:** phone, `uname -r`, package versions, with and without the change. The maintainer asks for the exact kernel every time.
- **Say what you didn't test.** That is what makes the rest believable.
- Draft if it depends on something unmerged, and name it.

## Kernel changes
- Separate commits: binding, driver, device tree. Order them so each stands alone and builds.
- Per-board values belong in the device tree, never a machine check in shared code. Show the other phones don't change.
- Name the source of every magic number.
- Changes to shared code (memory, power) are a design question. Ask with a working prototype and numbers, then let the maintainer choose the shape.
- New nodes go in disabled. A later change turns them on.
- `Signed-off-by` is the human's. Credit the AI with `Assisted-by:`.

## Review
- Check each comment against the code. Fix what's right, and answer the rest with a reason.
- Push all answers at once with a short list of what changed.
- After an approval, leave it alone. A new push can undo the approval.
- A maintainer may push to your branch. Fetch before you push.
- Waiting is normal. Work on something else.

## Omamobile
- `tools/pr-check origin/main`, the package's own `test/all`, and `tests/all` (over 10 minutes; `TMPDIR` on disk). `tools/kernel-pr-check` for the kernel.
- Bump the package's `version` and put it in the subject. Look for open pull requests that already use that number.
- AI help is credited with a trailer. No session links.
- Its `AGENTS.md` and `CONTRIBUTING.md` win over this page.

## Trying somebody else's fix
1. Read the change first. Know what should differ, and where it could still go wrong.
2. See the problem on your phone without the change. If it doesn't happen, that is the report.
3. Apply only their change, look again, then put the phone back or keep it.
4. Say what you saw both ways, the exact versions, how you applied it, and what you didn't try.

Nothing public carries serials, MACs, IMEIs, network names, carrier details, Google's files or raw logs.

## The general craft
This page is only what's special about phones. For everything that holds in any project (picking and claiming work, duplicate checks,
identity and sign-off, CI, review manners, after the merge), use the **`oss-contribute`** skill:
[flyboy-byte/oss](https://github.com/flyboy-byte/oss/tree/main/skill/oss-contribute). Lessons about phones are written here and in
[debugging.md](debugging.md); lessons about contributing in general go there.
