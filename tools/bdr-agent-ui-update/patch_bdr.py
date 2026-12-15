"""Bring Andy's BDR Agent sim up to the current product UI (Olivia's 12/08 comparison, items 1-6).

Usage: python3 -I patch_bdr.py <original index.html> <output index.html> [--no-play]
  (--no-play for demos/bdr-agent-external, which has no guided voice mode)
Run it on the pages from commit f5ac8ec; running it twice on an already patched page fails by design.
Every edit asserts it matched, so a changed source fails loudly instead of silently skipping.
Only UI, labels and wording change; the demo's story copy (summaries, drafts, RevvyAI answers) is kept.
"""
import os, re, sys, hashlib
sys.path.insert(0, os.path.dirname(__file__))
from simpack import Page, sub1, rsub1

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEAL = '#009d94'

# ---------------------------------------------------------------- 1. alert email
def patch_outlook(p):
    s = p.outlook
    s = sub1(s, '6QA New Moves', '15 accounts ready for you to act on', 'subject', count=2)
    # header: logo on white with a teal top rule -> teal banner, white logo, "Activities on <date>"
    m = re.search(r'<div class="x_c--email-header".*?<img data-imagetype="External" src="(data:[^"]+)"', s, re.S)
    assert m, 'email header'
    start = m.start()
    end = s.index('</div>', s.index('</table>', m.end())) + len('</div>')  # header div closes after its table
    logo = m.group(1)
    header = (
        '<div class="x_c--email-header" style="margin:0px auto; max-width:640px; border:1px solid #e3e5ea; border-radius:4px; overflow:hidden; background:#ffffff">'
        f'<div style="background:{TEAL}; padding:26px 32px; display:flex; align-items:center; justify-content:space-between">'
        f'<img data-imagetype="External" src="{logo}" width="190" style="display:block; width:190px; height:auto; filter:brightness(0) invert(1)">'
        '<div style="font-family:Helvetica,Arial,sans-serif; color:#ffffff; font-size:17px; line-height:22px; text-align:right">Activities on<br>2026-11-04</div></div>'
        '<div style="padding:20px 32px 24px; text-align:center; font-family:Helvetica,Arial,sans-serif">'
        '<div style="font-size:26px; line-height:32px; font-weight:700; color:#1a1a2e">&#128640; Accounts ready for your move</div>'
        '<div style="font-size:16px; line-height:24px; color:#4c4c4c; margin-top:10px">View next steps for an account and plan your outreach with the BDR Agent.</div>'
        '</div></div>')
    s = s[:start] + header + s[end:]
    # list header: "15 New Moves" + "Open plays" -> "15 new accounts" + "Go to queue"
    s = sub1(s, '>15 New Moves</span>', '>15 new accounts</span>', 'count line')
    s = sub1(s, 'data-sim="open-plays">Open plays</a>', 'data-sim="open-plays">Go to queue</a>', 'cta')
    s = sub1(s, 'border-radius: 20px; padding: 6px 14px; font-size: 13px;', 'border-radius: 20px; padding: 8px 18px; font-size: 15px;', 'cta size')
    s = sub1(s, 'background-color:#f0f0f5; padding:12px 20px;', 'background-color:#f0f0f7; padding:14px 24px;', 'list header pad')
    s = rsub1(s, r'font-size:15px; font-weight:600; color:#333"([^>]*>15 new)', r'font-size:17px; font-weight:600; color:#333"\1', 'list header font')
    # each account gets a "Product:" line under its domain | country | 6QA line
    prods = ['Sales Intelligence', '6sense']
    i = [0]
    def addprod(mm):
        pr = prods[0] if i[0] == 0 or i[0] % 3 else prods[1]  # Coforge (first) is Sales Intelligence, as in the app
        i[0] += 1
        return mm.group(1) + f'<div style="font-size:12px; color:#555; margin-top:3px">Product: {pr}</div>' + mm.group(2)
    s = rsub1(s, r'(<div style="font-size:12px; color:#555"[^>]*>(?:(?!</div>).)*?6QA: Qualified(?:(?!</div>).)*?</div>)(</td>)', addprod, 'product lines', count=0)
    p.outlook = s
    return i[0]


# ---------------------------------------------------------------- 2-4. account view
WHY_RE = re.compile(r'<div class="sixsense-core-95bkgj"><div class="sixsense-core-1mo5h0g"><span class="sixsense-core-1cvpfaz">Why act now\?</span></div>')
GEN_RE = re.compile(r'<div class="sixsense-core-l6lwh9"><span class="sixsense-core-18sku8w">(Generated:[^<]*)</span></div>')
SUMMARY_RE = re.compile(r'(<div class="sixsense-core-q9scgv"><div class="sixsense-core-aew36x">)<span class="sixsense-core-1cxl84t">([^<]*)</span>(</div>)')


def paragraphs(text):
    """Split the summary blob into the paragraphs the new panel shows: research, 6QA, stage."""
    sents = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"])', text.strip())
    out, cur = [], []
    for t in sents:
        if cur and (re.search(r'qualified as a 6QA', t) or re.match(r'\w+ means ', t)):
            out.append(' '.join(cur)); cur = []
        cur.append(t)
    out.append(' '.join(cur))
    # keep "X means..." with the 6QA sentence when the 6QA sentence already names the stage
    if len(out) >= 3 and re.search(r'stage', out[1]) and re.match(r'\w+ means ', out[2]):
        out[1:3] = [out[1] + ' ' + out[2]]
    return out


def patch_why(s, k):
    n = len(WHY_RE.findall(s))
    if not n:
        return s, 0
    gen = GEN_RE.findall(s)
    assert len(gen) == n, f'snap {k}: {n} panels, {len(gen)} generated lines'
    s = WHY_RE.sub(lambda m: '<div class="sixsense-core-95bkgj fma-move"><div class="sixsense-core-1mo5h0g"><span class="sixsense-core-1cvpfaz">Why make your move now?</span>'
                   f'<span class="sixsense-core-18sku8w fma-gen">{gen[0]}</span></div>', s)
    s = GEN_RE.sub('', s)
    def split(m):
        ps = paragraphs(m.group(2))
        return m.group(1) + ''.join(f'<span class="sixsense-core-1cxl84t">{x}</span>' for x in ps) + m.group(3)
    s = SUMMARY_RE.sub(split, s)
    s = sub1(s, '<div class="sixsense-core-1w17sal">Skip</div>', '<div class="sixsense-core-1w17sal">Dismiss</div>', f'snap {k} skip')
    return s, n


def patch_beta(s):
    return s.replace('<span class="sixsense-core-s8xpno">BDR Agent</span>',
                     '<span class="sixsense-core-s8xpno">BDR Agent</span><span data-testid="Badge" class="sixsense-core-rpk9d9 fma-beta"><span>Beta</span></span>')


# ---------------------------------------------------------------- 4. opportunity table
OWNERS = ['Jordan Ellis', 'Priya Raman', 'Marcus Bell', 'Sofia Alvarez', 'Nate Okafor']
ACV = [45000, 60000, 75000, 90000, 100000, 120000, 150000]


def opp_type(name):
    if re.search(r'Renewal', name): return 'Renewal'
    if re.search(r'Expansion|Add-on|Upgrade|Rollout|Services|Seat', name): return 'Existing Business'
    return 'New Business'


def patch_history(s, k):
    i = s.find('<span class="sixsense-core-1cvpfaz">Relationship history</span>')
    if i < 0 or 'aria-expanded="true"' not in s[max(0, i - 400):i]:
        return s, False
    j = s.find('<span class="sixsense-core-2uvqky">Opportunity</span>', i)
    b = s.find('Buying stage', i)
    if j < 0 or j > b:
        return s, False  # e.g. "No information available."
    tstart = s.rfind('<div class="sixsense-core-pzt4i5">', i, j)
    assert tstart > 0, f'snap {k} table start'
    # the accordion body ends where the next accordion (Buying stage) starts
    nxt = s.rfind('<div class="sixsense-core-18zpoio">', i, b)
    body = s[tstart:nxt]
    cols = re.findall(r'<span class="sixsense-core-2uvqky">([^<]+)</span>(.*?)(?=<span class="sixsense-core-2uvqky">|$)', body, re.S)
    data = {h: re.findall(r'<span class="sixsense-core-czd6qe">([^<]*)</span>', c) for h, c in cols}
    names, opened, result = data['Opportunity'], data['Date opened'], data['Result']
    assert len(names) == len(opened) == len(result), f'snap {k} column lengths'
    prod = re.search(r'<span>Product: ([^<]+)</span>', s)
    prod = prod.group(1) if prod else '6sense'
    rows = []
    for n_, (nm, op, rs) in enumerate(zip(names, opened, result)):
        h = int(hashlib.md5(nm.encode()).hexdigest(), 16)
        stage = 'Closed Won' if 'Won' in rs else 'Closed Lost'
        rows.append(f'<tr><td><a class="fma-opp-link" title="{nm}">{nm}</a></td><td>{stage}</td><td>{opp_type(nm)}</td>'
                    f'<td>{OWNERS[h % len(OWNERS)]}</td><td>{op}</td><td>${ACV[h % len(ACV)]:,}</td></tr>')
    table = ('<div class="sixsense-core-pzt4i5 fma-opp"><div class="fma-opp-prod">Product: ' + prod + '</div><div class="fma-opp-wrap"><table>'
             '<thead><tr><th>Opportunity</th><th>Stage</th><th>Type</th><th>Opportunity owner</th><th>Open date</th><th>ACV Amount</th></tr></thead>'
             '<tbody>' + ''.join(rows) + '</tbody></table></div></div>')
    # the closing tags of the old accordion body after the table: keep whatever wraps it
    old_inner_end = body.rfind('</div></div></div></div>')
    closing = body[old_inner_end:]
    # body = <pzt4i5>...table...</div>(closing of 146w995 + t20s8s)
    depth_tail = closing[len('</div></div></div></div>'):]
    s = s[:tstart] + table + depth_tail + s[nxt:]
    # "Your previous opportunity history suggests ..." line becomes the product label (already in the table block)
    s = re.sub(r'<span[^>]*>Your previous opportunity history suggests this company is a [^<]*</span>', '', s)
    return s, True


def patch_rel_badge(s, acct_name):
    """Coforge's history is all lost deals: show the same badge Roche and Adyen were captured with."""
    old = '<span class="sixsense-core-1cvpfaz">Relationship history</span></div>'
    new = '<span class="sixsense-core-1cvpfaz">Relationship history</span><span data-testid="Badge" class="sixsense-core-rpk9d9"><span>Prospect — Past Lost Opportunity</span></span></div>'
    return s.replace(old, new) if old in s else s


# ---------------------------------------------------------------- 5. locked contact (Coforge recipients)
LOCKED = 'Graham Kellerman'


def patch_locked(s, k):
    i = s.find('>' + LOCKED + '</span>')
    if i < 0:
        return s, False
    r0 = s.rfind('<tr', 0, i); r1 = s.find('</tr>', i)
    row = s[r0:r1]
    if r0 < 0 or 'rc-table-row' not in row[:200] or 'sixsense-core-17g32gb' not in row:
        return s, False  # drafts cards and other lists: no contact-detail cell
    row2 = rsub1(row, r'<div class="sixsense-core-17g32gb">.*?</div></td>',
                 '<div class="sixsense-core-17g32gb"><a class="fma-unlock" data-fma="unlock">Unlock (1 credit)</a></div></td>', f'snap {k} lock cell')
    row2 = re.sub(r'<a target="_blank" rel="noopener noreferrer" class="sixsense-core-n1yicg"><span aria-describedby="[^"]*" class="sixsense-core-vxcmzt"><img data-si="24"[^>]*></span></a>', '', row2)
    return s[:r0] + row2 + s[r1:], True


# ---------------------------------------------------------------- CSS for the new pieces
CSS = r'''
<style id="fma-1208">
/* 12/08 UI update (Olivia's comparison): Beta badge, Why make your move now?, loading state, opportunity table, locked contact, delivery panel */
.fma-beta{margin-left:10px;background-color:#e3f7fe!important;color:#015687!important;vertical-align:3px}
.fma-move .sixsense-core-1mo5h0g,.fma-move .sixsense-core-q9scgv{background-color:#fff;border-color:#127d7b}
.fma-move .sixsense-core-1mo5h0g{padding-top:18px}
.fma-move .sixsense-core-1mo5h0g>.sixsense-core-1cvpfaz{color:#027573;font-size:1.125rem}
.fma-move .fma-gen{margin-top:2px}
.fma-move .sixsense-core-aew36x{gap:18px}
.fma-move .sixsense-core-q9scgv{padding-top:14px}
.fma-loading .sixsense-core-q9scgv>:not(.fma-skel){display:none!important}
.fma-skel{display:flex;flex-direction:column;gap:24px;padding:22px 0 18px}
.fma-skel i{display:block;height:15px;border-radius:8px;background:linear-gradient(90deg,#e2e4e7 25%,#eceef1 37%,#e2e4e7 63%);background-size:400% 100%;animation:fmaShim 1.4s ease infinite}
@keyframes fmaShim{0%{background-position:100% 50%}100%{background-position:0 50%}}
.fma-opp{padding:4px 0 8px}
.fma-opp-prod{font-size:1rem;color:var(--core-color-gray-800);margin:2px 0 14px}
.fma-opp-wrap{border:1px solid var(--core-color-gray-200);border-radius:6px;overflow:hidden}
.fma-opp table{width:100%;border-collapse:collapse;font-size:.875rem}
.fma-opp th{font-weight:500;color:var(--core-color-gray-600);text-align:left;padding:12px 12px;border-bottom:1px solid var(--core-color-gray-200);white-space:nowrap}
.fma-opp th+th,.fma-opp td+td{border-left:1px solid var(--core-color-gray-200)}
.fma-opp td{color:var(--sixqaplay-color-secondary-text);padding:12px 12px;border-bottom:1px solid var(--core-color-gray-200);vertical-align:middle}
.fma-opp tr:last-child td{border-bottom:0}
.fma-opp td:nth-child(5),.fma-opp td:nth-child(6){white-space:nowrap}
.fma-opp td:first-child{max-width:170px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fma-opp-link{color:#1a6fbd;cursor:pointer;text-decoration:none}
.fma-opp-link:hover{text-decoration:underline}
.fma-unlock{color:#1a6fbd;font-size:13px;cursor:pointer;white-space:nowrap}
.fma-unlock:hover{text-decoration:underline}
.fma-lock-b{padding:18px 24px;font-size:.9375rem;line-height:1.65;color:var(--core-color-gray-800)}
.fma-cont{display:flex!important;align-items:center;justify-content:space-between;gap:12px;margin-top:12px;text-align:left}
.fma-cont .fma-cont-l{display:block;font-size:.8125rem;color:var(--core-color-gray-600);margin-bottom:4px}
.fma-cont .fma-cont-t{display:block;font-size:.9375rem;font-weight:600;color:var(--core-color-gray-900);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:300px}
.fma-cont svg{flex:none;color:var(--core-color-gray-700)}
.fma-dm{position:absolute;top:0;right:0;bottom:0;width:450px;max-width:100%;background:#fff;border-left:1px solid var(--core-color-gray-300);box-shadow:-6px 0 18px rgba(16,24,40,.08);z-index:30;display:flex;flex-direction:column;font-family:inherit}
.fma-dm-h{display:flex;align-items:center;justify-content:space-between;padding:20px 24px;border-bottom:1px solid var(--core-color-gray-200);font-size:1.25rem;font-weight:600;color:var(--core-color-gray-950)}
.fma-dm-x{background:none;border:0;cursor:pointer;padding:4px;color:var(--core-color-gray-700);display:flex}
.fma-dm-b{display:flex;flex-direction:column;gap:18px;padding:20px 24px}
.fma-dm-ok{display:flex;align-items:center;gap:10px;background:var(--core-color-gray-100,#f2f4f7);border-radius:4px;padding:12px 16px;font-size:1rem;color:var(--core-color-gray-800)}
.fma-dm-ok span{flex:1}
.fma-dm-opt{display:flex;align-items:center;justify-content:space-between;gap:12px;border:1px solid var(--core-color-gray-300);border-radius:8px;padding:18px 20px;margin:0 18px;cursor:pointer}
.fma-dm-opt:hover{border-color:var(--core-color-gray-500);background:var(--core-color-gray-50,#f9fafb)}
.fma-dm-opt b{display:block;font-size:1rem;font-weight:600;color:var(--core-color-gray-950);margin-bottom:6px;line-height:1.45}
.fma-dm-opt span{display:block;font-size:.9375rem;color:var(--core-color-gray-600);line-height:1.5}
.fma-dm-opt svg{flex:none;color:var(--core-color-gray-700)}
.fma-dmsel{align-self:flex-end}
.fma-dmsel .sixsense-core-1w17sal{display:flex;align-items:center;gap:10px}
.fma-toasts{position:absolute;top:10px;right:12px;z-index:1000;display:flex;flex-direction:column;gap:12px;width:372px;pointer-events:none}
.fma-toast{pointer-events:auto;display:flex;align-items:center;gap:14px;background:#fff;border-radius:8px;box-shadow:0 6px 24px rgba(16,24,40,.16);padding:18px 16px 18px 20px;font-size:1rem;font-weight:600;color:var(--core-color-gray-950);animation:fmaIn .2s ease-out}
.fma-toast span{flex:1}
.fma-toast .ok{color:#12a26b;flex:none}
.fma-toast button{background:none;border:0;padding:2px;cursor:pointer;color:var(--core-color-gray-700);display:flex}
@keyframes fmaIn{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:none}}
.fma-b-complete{background-color:#e7f6ee!important;color:#137a4c!important}
.fma-b-dismissed{background-color:#fdefe4!important;color:#b4570f!important}
.fma-nx .fma-nxi{border:1px solid var(--core-color-gray-300);border-radius:6px;padding:8px 12px;align-self:flex-start}
.fma-nx .fma-nxi .fma-ic{display:none}
.fma-nx .fma-nxi:before{content:"\21B3";color:var(--core-color-gray-700);font-size:1rem;line-height:1}
</style>
'''


# ---------------------------------------------------------------- runtime (shared by both pages)
CHEV_D = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>'
CHEV_R = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 6 6 6-6 6"/></svg>'

RUNTIME_ADD = r'''
// ---------- 12/08 UI update (Olivia's comparison; Jeff, while Andy is out) ----------
// Beta badge, no help icon, "Continue last conversation" in RevvyAI, the regenerating state, the locked contact
// and the delivery-method panel. Built from the page's own classes; the story copy is unchanged.
const CHEV_D = '%CHEV_D%', CHEV_R = '%CHEV_R%';
const LOCKED = 'Graham Kellerman', LOCKED_MAIL = 'graham.kellerman@coforge.com';
let CREDITS = 942;
function fmaDecorate() {
  // the current header has no help (?) icon: RevvyAI, search, settings, product picker, apps, profile
  const ib = $$('#app-header-portal [data-6si-name="top-bar--icon-button"]');
  if (ib.length >= 3 && !$('[data-fma=nohelp]')) { ib[1].remove(); ib[0].dataset.fma = 'nohelp'; }
  // RevvyAI: "Continue last conversation" sits under the suggestions
  const lab = leaves('Suggestions')[0], box = lab && lab.nextElementSibling;
  if (box && !box.parentElement.querySelector('.fma-cont')) {
    const c = box.firstElementChild && box.firstElementChild.cloneNode(false);
    if (c) {
      c.classList.add('fma-cont');
      c.innerHTML = '<div title="Help me with some talking points for this account"><span class="fma-cont-l">Continue last conversation</span>' +
        '<span class="fma-cont-t">Help me with some talking points for this account</span></div>' + CHEV_R;
      box.after(c);
    }
  }
  // contacts removed on the recipients page stay removed
  const gone = (S.removed || {})[S.acct];
  if (gone && S.scr === 'recipients') $$('tbody tr.rc-table-row').forEach(r => { const n = r.querySelector('.sixsense-core-rikidr'); if (n && gone.includes(n.textContent.trim())) r.remove(); });
  // locked contact on Coforge's recipients
  const ul = $('.fma-unlock');
  if (ul && S.unlocked) ul.parentElement.innerHTML = '<div title="' + LOCKED_MAIL + '" class="sixsense-core-31l7gp"><span class="sixsense-core-14wdtlc">' + LOCKED_MAIL + '</span></div>';
}
// "Update available. Regenerating..." the first time an account opens in a session (new loading state)
async function regenerate(a) {
  S.regen = S.regen || {};
  if (S.regen[a]) return; S.regen[a] = true;
  const box = $('.fma-move'), gen = box && box.querySelector('.fma-gen'), body = box && box.querySelector('.sixsense-core-q9scgv');
  if (!box || !gen || !body) return;
  const was = gen.textContent; gen.textContent = 'Update available. Regenerating...';
  const sk = document.createElement('div'); sk.className = 'fma-skel';
  sk.innerHTML = '<i style="width:50%"></i><i style="width:100%"></i><i style="width:100%"></i><i style="width:75%"></i>';
  body.prepend(sk); box.classList.add('fma-loading');
  await sleep(1500);
  if (!box.isConnected) return;
  sk.remove(); box.classList.remove('fma-loading'); gen.textContent = 'Generated: Just now';
}
// Review drafts with a locked contact selected: the unlock pop-up first (built on the page's own Modal)
async function reviewDrafts(btn) {
  const locked = S.acct === 'coforge' && !S.unlocked && !S.skipLocked && $('.fma-unlock');
  if (!locked) return goDrafts();
  const d = await snap('34'), m = d.querySelector('[data-testid=Modal__overlayContainer]'); if (!m) return goDrafts();
  const node = imp(m), rows = $$('tbody tr.rc-table-row').length;
  node.querySelector('.sixsense-core-9k7a51').textContent = '1 of ' + rows + ' contact details are locked';
  const sub = node.querySelector('.sixsense-core-1wmbtp3'); if (sub) sub.remove();
  const hd = node.querySelector('[data-testid=Card__header]');
  hd.style.display = 'flex'; hd.style.alignItems = 'center'; hd.style.justifyContent = 'space-between';
  hd.insertAdjacentHTML('beforeend', '<button type="button" class="fma-dm-x" aria-label="Close" data-fma="lock-x"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg></button>');
  hd.insertAdjacentHTML('afterend', '<div class="fma-lock-b">Contacts to unlock: 1<br>Contacts already unlocked: ' + (rows - 1) +
    '<br>Cost to unlock: 1 credits<br>Credit balance: ' + CREDITS + ' credits</div>');
  const bs = node.querySelectorAll('[data-testid=Card__footer] button');
  bs[0].querySelector('.sixsense-core-1w17sal').textContent = 'Continue with unlocked contacts';
  bs[1].querySelector('.sixsense-core-1w17sal').textContent = 'Unlock and continue';
  const host = $('#content') || stage; host.appendChild(node);
  closeOverlay(); overlay = { node, kind: 'lock', trigger: btn };
}
async function lockChoice(b) {
  const t = btnText(b);
  if (b.dataset.fma === 'lock-x') return closeOverlay();
  closeOverlay();
  if (t === 'Unlock and continue') { S.unlocked = true; CREDITS--; return goDrafts(); }
  if (t === 'Continue with unlocked contacts') {
    S.skipLocked = true;
    if (DR.coforge && !S.drafted.coforge) DR.coforge = DR.coforge.filter(d => d.name !== LOCKED);
    return goDrafts();
  }
}
// Choose delivery method: the side panel (header button) and the per-draft dropdown (under the editor)
function openDelivery(btn) {
  closeOverlay();
  const host = draftList() && draftList().closest('#content > *') || $('#content'); if (!host) return;
  const pane = draftList().parentElement.parentElement;  // the drafts page body, under the page header
  const root = pane && pane.parentElement || host;
  if (getComputedStyle(root).position === 'static') root.style.position = 'relative';
  const node = document.createElement('div'); node.className = 'fma-dm';
  node.innerHTML = '<div class="fma-dm-h">Choose delivery method<button type="button" class="fma-dm-x" aria-label="Close"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg></button></div>' +
    '<div class="fma-dm-b"><div class="fma-dm-ok"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><path d="m8 12.5 2.7 2.7L16.5 9.5"/></svg><span>Email is connected</span>' +
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="12" cy="19" r="1.6"/></svg></div></div>' +
    '<div class="fma-dm-opt" data-dm="send"><div><b>Send emails directly to prospects</b><span>Emails go out from your inbox as soon as you confirm</span></div>' + CHEV_R + '</div>' +
    '<div class="fma-dm-opt" data-dm="drafts" style="margin-top:16px"><div><b>Send to your Outlook drafts</b><span>Review, edit and send each one from your inbox</span></div>' + CHEV_R + '</div>';
  root.appendChild(node);
  overlay = { node, kind: 'drawer', trigger: btn };
}
// Caroline's walkthrough (12/15): toasts, History cards and count, Dismiss, removing a recipient
const DONE_ON = '04 Nov 26';  // the demo's story date (the alert is Wed 11/4/2026)
function fmaToast(text) {
  let box = stage.querySelector('.fma-toasts');
  if (!box) { box = document.createElement('div'); box.className = 'fma-toasts'; stage.appendChild(box); }
  const t = document.createElement('div'); t.className = 'fma-toast';
  t.innerHTML = '<svg class="ok" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><path d="m8 12.5 2.7 2.7L16.5 9.5"/></svg><span></span>' +
    '<button type="button" aria-label="Close" data-fma="toast-x"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg></button>';
  t.querySelector('span').textContent = text; box.appendChild(t);
  setTimeout(() => t.remove(), 4000);
}
async function historyCards() {
  const list = $('.sixsense-core-ww5bvb');
  if (list) for (const c of [...list.children]) {
    const a = ACCTS.find(x => c.textContent.trim().startsWith(NAME[x])); if (!a) continue;
    const dis = S.status[a] === 'Dismissed', b = c.querySelector('[data-testid=Badge]');
    if (b) { b.classList.add(dis ? 'fma-b-dismissed' : 'fma-b-complete'); b.querySelector('span').textContent = dis ? 'Dismissed' : 'Complete'; }
    const lines = c.querySelectorAll('.sixsense-core-1r4hpyb');
    lines.forEach((l, i) => i ? l.remove() : l.textContent = (dis ? 'Dismissed on: ' : 'Completed on: ') + DONE_ON);
  }
  // the History tab carries the count while it is open (the Queue tab's badge, as captured)
  const ht = $$('[role=tab]').find(t => /^History/.test(btnText(t))), lab = ht && ht.querySelector('.sixsense-core-1ij9rmd');
  if (lab) {
    let b = lab.querySelector('[data-testid=Badge]');  // captured empty with History open
    if (!b) { lab.insertAdjacentHTML('beforeend', '<span data-testid="Badge" class="sixsense-core-a3ntrr"></span>'); b = lab.lastElementChild; }
    b.innerHTML = '<span>' + S.done.length + '</span>'; b.style.display = S.done.length ? '' : 'none';
  }
}
async function dismissMove() {
  const a = S.acct; S.status[a] = 'Dismissed';
  if (!S.done.includes(a)) S.done.push(a);
  closeOverlay(); await goQueue(ACCTS.find(x => !S.done.includes(x)));
  fmaToast('Move dismissed');
}
function removeContact(btn) {
  const row = btn.closest('tr'); if (!row) return;
  const nm = row.querySelector('.sixsense-core-rikidr'), name = nm && nm.textContent.trim();
  S.removed = S.removed || {}; (S.removed[S.acct] = S.removed[S.acct] || []).push(name);
  row.remove(); syncTable(); fmaToast('Removed 1 contact');
}
function addDraftDelivery() {
  const copy = $$('button').find(b => btnText(b) === 'Copy'); if (!copy || $('.fma-dmsel')) return;
  const grp = copy.closest('.sixsense-core-10zab7r') || copy;
  const b = copy.cloneNode(false); b.classList.add('fma-dmsel');
  b.innerHTML = '<div class="sixsense-core-1w17sal">Choose delivery method' + CHEV_D + '</div>';
  grp.before(b);
}
'''

RT_EDITS = [
    # decorate also applies the 12/08 pieces
    ('  shuffleSuggestions();\n}\n// Marked as done', '  shuffleSuggestions();\n  fmaDecorate();\n}\n// Marked as done', 1),
    # RevvyAI's draft suggestions replace the panel once writing is done: add the Continue card again
    ("revvyPanel().replaceWith(imp(row.children[1])); setRevvy(S.revvy); shuffleSuggestions(); }",
     "revvyPanel().replaceWith(imp(row.children[1])); setRevvy(S.revvy); shuffleSuggestions(); fmaDecorate(); }", 1),
    # Caroline 12/15: "Move marked as done" toast, History cards, Dismiss, Suggestions label, removing recipients
    ("  closeOverlay(); await goQueue(ACCTS.find(x => !S.done.includes(x)));\n}\nasync function goRecipients",
     "  closeOverlay(); await goQueue(ACCTS.find(x => !S.done.includes(x)));\n  fmaToast('Move marked as done');\n}\nasync function goRecipients", 1),
    ("      const n = imp(c); n.className = 'sixsense-core-7u4hxm'; return n; }));\n  }\n  decorate();\n}",
     "      const n = imp(c); n.className = 'sixsense-core-7u4hxm'; return n; }));\n  }\n  decorate();\n  await historyCards();\n}", 1),
    ("    if (/^Review recipients/.test(txt || '')) return goRecipients();",
     "    if (/^Review recipients/.test(txt || '')) return goRecipients();\n    if (txt === 'Dismiss') return dismissMove();", 1),
    ("'<div class=\"fma-nx\"><b>What’s next?</b>'", "'<div class=\"fma-nx\"><b>Suggestions:</b>'", 1),
    ("    if (txt === 'Add contacts') return goRecipients('all');",
     "    if (btn && !txt && btn.closest('tbody td.rc-table-cell-fix-right')) return removeContact(btn);\n    if (txt === 'Add contacts') return goRecipients('all');", 1),
    # drafts skip removed contacts
    ("  if (first) S.drafted[a] = { done: DR[a].map(() => false) };",
     "  if (first && S.removed && S.removed[a]) DR[a] = DR[a].filter(d => !S.removed[a].includes(d.name));\n  if (first) S.drafted[a] = { done: DR[a].map(() => false) };", 1),
    # toast close button
    ("  const btn = t.closest('button'), txt = btnText(btn);\n  const header",
     "  if (t.closest('[data-fma=toast-x]')) { t.closest('.fma-toast').remove(); return; }\n  const btn = t.closest('button'), txt = btnText(btn);\n  const header", 1),
    # the loading state when an account opens
    ('  for (const i in open) if (open[i]) await swapEvidence(i, true);\n  decorate();\n}',
     '  for (const i in open) if (open[i]) await swapEvidence(i, true);\n  decorate();\n  regenerate(a);\n}', 1),
    # header button: sentence case, both header buttons primary (as in the app now)
    ("  b.querySelector('.sixsense-core-1w17sal').textContent = 'Choose Delivery Method';\n  done.className = done.className.replace('sixsense-core-atq37a', 'sixsense-core-nvpo58'); // one primary button per header\n",
     "  b.querySelector('.sixsense-core-1w17sal').textContent = 'Choose delivery method';\n", 1),
    ("decorate(); renderDraftCards(); renderPane(); addDelivery();", "decorate(); renderDraftCards(); renderPane(); addDelivery(); addDraftDelivery();", 1),
    ("  const o = S.ovr[S.acct + ':' + S.draftSel]; if (o) fillEditor(wrap, o);\n}",
     "  const o = S.ovr[S.acct + ':' + S.draftSel]; if (o) fillEditor(wrap, o);\n  addDraftDelivery();\n}", 1),
    ("/^(Review drafts|Mark as done|Choose Delivery Method)/.test(btnText(sib))", "/^(Review drafts|Mark as done|Choose delivery method)/i.test(btnText(sib))", 1),
    # overlays: the lock pop-up and the delivery panel keep their own clicks
    ("    if (overlay.kind === 'dialog') {",
     "    if (overlay.kind === 'lock') { const b = t.closest('button'); if (b && inside) await lockChoice(b); else if (!inside) closeOverlay(); return; }\n"
     "    if (overlay.kind === 'drawer' && inside) { const o = t.closest('[data-dm]'); if (t.closest('.fma-dm-x')) closeOverlay();\n"
     "      else if (o) { closeOverlay(); tooltip(o.dataset.dm === 'send' ? 'Sent to recipients' : 'Saved to Outlook drafts', $('[data-fma=delivery]') || btn); } return; }\n"
     "    if (overlay.kind === 'dialog') {", 1),
    ("    if (/^Review drafts/.test(txt || '')) return goDrafts();", "    if (/^Review drafts/.test(txt || '')) return reviewDrafts(btn);\n    if (t.closest('.fma-unlock')) { S.unlocked = true; CREDITS--; fmaDecorate(); return tooltip('Unlocked (1 credit)', $('.sixsense-core-31l7gp') || btn); }", 1),
    ("    if (txt === 'Choose Delivery Method')\n      return openMenu(btn, ['Send One-Off Emails', 'Push to Salesloft cadence'], x => tooltip(/^Send/.test(x) ? 'Sent to recipients' : 'Pushed to Salesloft', btn));",
     "    if (btn && btn.classList.contains('fma-dmsel'))\n      return openMenu(btn, ['Save draft to Outlook', 'Send mail'], x => tooltip(x === 'Send mail' ? 'Email sent' : 'Saved to Outlook drafts', btn));\n"
     "    if (txt === 'Choose delivery method') return openDelivery(btn);", 1),
    # RevvyAI: "Continue last conversation" opens the talking-points answer
    ("  const k = q.trim().toLowerCase(), hit = Object.keys(pickedSet()).find(p => p.toLowerCase() === k);",
     "  let k = q.trim().toLowerCase();\n"
     "  if (/^help me with some talking points/.test(k)) { if (S.acct === 'coforge' && S.scr !== 'drafts') return 'opener';\n"
     "    k = S.scr === 'drafts' ? 'what are the key talking points for this account?' : 'tell me more about this account'; }\n"
     "  const hit = Object.keys(pickedSet()).find(p => p.toLowerCase() === k);", 1),
]

PLAY_EDITS = [  # internal page only (the external page has no guided voice mode)
    ("['Why act now', 82]", "['Why make your move now', 82]", 1),
    ("to: () => leaf('Why act now?')", "to: () => leaf('Why make your move now?')", 1),
    ("to: () => button(/^Choose Delivery Method/), click: true },",
     "to: () => button(/^Choose delivery method/), click: true },", 1),
    # Review drafts now stops at the locked-contact pop-up: unlock and continue
    ("  { t: 222.6, lead: 1.4, to: () => button(/^Review drafts/), click: true, fn: async () => {            // \"every contact gets their own draft\"\n",
     "  { t: 222.6, lead: 1.4, to: () => button(/^Review drafts/), click: true, fn: async fast => {            // \"every contact gets their own draft\"\n"
     "      const ub = await until(() => overlay && overlay.kind === 'lock' && [...overlay.node.querySelectorAll('button')].find(b => btnText(b) === 'Unlock and continue'), 2500);\n"
     "      if (ub) { if (!fast) { moveCursor(pointOf(ub), 500); await wait(650); ripple(); await wait(120); } clickEl(ub); }\n", 1),
]


def patch_runtime(p, play):
    s = p.runtime
    for old, new, n in RT_EDITS:
        s = sub1(s, old, new, 'runtime', count=n)
    if play:
        for old, new, n in PLAY_EDITS:
            s = sub1(s, old, new, 'play', count=n)
    add = RUNTIME_ADD.replace('%CHEV_D%', CHEV_D).replace('%CHEV_R%', CHEV_R)
    s = sub1(s, '// ---------- click routing ----------', add + '\n// ---------- click routing ----------', 'runtime add')
    p.runtime = s


def patch_page(src, dst, play):
    p = Page(src)
    n_rows = patch_outlook(p)
    why = hist = lock = 0
    for k in list(p.snaps):
        s = p.snaps[k]
        s = patch_beta(s)
        s, n = patch_why(s, k); why += n
        s, h = patch_history(s, k); hist += h
        if 'Coforge - New Business 2024' in s or ('>Coforge</a>' in s and 'Relationship history' in s):
            s = patch_rel_badge(s, 'Coforge')
        s, l = patch_locked(s, k); lock += l
        p.snaps[k] = s
    patch_runtime(p, play)
    p.shell = sub1(p.shell, '</head>', CSS + '</head>', 'css')
    p.save(dst)
    print(f'{os.path.basename(os.path.dirname(dst)) or dst}: email rows {n_rows}, panels {why}, history tables {hist}, locked rows {lock}')


if __name__ == '__main__':
    if len(sys.argv) >= 3:  # python3 -I patch_bdr.py <original.html> <out.html> [--no-play]
        patch_page(sys.argv[1], sys.argv[2], play='--no-play' not in sys.argv)
    else:
        patch_page(f'{ROOT}/work/source/bdr-agent.html', f'{ROOT}/repo/demos/bdr-agent/index.html', play=True)
        patch_page(f'{ROOT}/work/source/bdr-agent-external.html', f'{ROOT}/repo/demos/bdr-agent-external/index.html', play=False)
