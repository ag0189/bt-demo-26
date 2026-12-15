# BDR Agent UI update (12/08 comparison)

Brings `demos/bdr-agent` and `demos/bdr-agent-external` in line with the current BDR Agent UI. It follows Olivia Carden's comparison of the new UI against this demo (items 1–6). It's an interim update made while Andy was out.

Only UI elements, labels and wording changed. The demo's story copy is kept: the Coforge summary, the fake contacts and emails, the drafts and the scripted RevvyAI answers.

## What changed

| # | Area | Change |
|---|------|--------|
| 1 | Alert email | Subject is now "15 accounts ready for you to act on". Teal banner with "Activities on 2026-11-04". New "Accounts ready for your move" intro. "15 new accounts" with a **Go to queue** button (was "Open plays"). A "Product:" line on each account. |
| 2 | Account view | "Why make your move now?" panel: white with a teal border and teal title, "Generated" under the title, summary in paragraphs. **Dismiss** replaces Skip. **Beta** badge next to the BDR Agent title. The help (?) icon is removed from the header. |
| 2 | RevvyAI | "Continue last conversation" card under the suggestions. It opens the talking-points answer. |
| 3 | Loading state | Each account shows "Update available. Regenerating…" with skeleton lines for about 1.5 s the first time it opens. |
| 4 | Opportunity table | New columns: Opportunity, Stage, Type, Opportunity owner, Open date, ACV Amount, under a "Product:" label. Coforge now has the "Prospect — Past Lost Opportunity" badge. Owners and ACV amounts are fictional. |
| 5 | Locked contact | Graham Kellerman (Coforge) shows **Unlock (1 credit)**. Review drafts opens the "1 of 13 contact details are locked" pop-up. **Unlock and continue** keeps his draft. **Continue with unlocked contacts** drops it. |
| 6 | Delivery | **Choose delivery method** in the drafts header opens the side panel ("Email is connected", "Send emails directly to prospects", "Send to your Outlook drafts"). Each draft gets a **Choose delivery method** dropdown ("Save draft to Outlook", "Send mail") next to Copy. |

### From Caroline Charles's walkthrough (12/15)

| Area | Change |
|------|--------|
| Mark as done | Shows a "Move marked as done" toast after the move closes. |
| Dismiss | Now works. The move leaves the queue for History as **Dismissed**, with a "Move dismissed" toast. That toast wording is assumed; the walkthrough didn't show it. |
| History | Cards show **Complete** or **Dismissed** with "Completed on" or "Dismissed on" and the story date (04 Nov 26). The History tab shows its count. |
| RevvyAI | Follow-up prompts after an answer sit under **"Suggestions:"** with ↳ arrows (was "What's next?"). |
| Recipients | The trash icon removes the contact and shows "Removed 1 contact". Removed contacts get no draft. |

Guided voice mode: the recording is unchanged. The chapter label is now "Why make your move now", and the auto-clicks follow the renamed elements. At Review drafts it clicks **Unlock and continue**. A few spoken words still use the old terms, for example "Open plays".

## How it was built

The page's captured screens are gzip+base64 JSON blobs, so the HTML diff can't be read. `patch_bdr.py` makes every edit with exact-match assertions on the screens and the runtime. Read it to see what changed.

```bash
python3 -I patch_bdr.py original/bdr-agent/index.html demos/bdr-agent/index.html
python3 -I patch_bdr.py original/bdr-agent-external/index.html demos/bdr-agent-external/index.html --no-play
```

- `simpack.py` unpacks and repacks the page.
- `cdp.mjs` is the small headless-Chrome driver used to click through and screenshot the result.
