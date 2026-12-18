// After verification: pickup code, Security Office slot, private chat, handover, resolved case.
import { del, get, post } from '../api.js';
import {
  $, DAY, S, UI, at, avatarCls, closeSheet, dayLabel, esc, fhead, fmtTime, go, icon, itemCard, now, privacy, register,
  rerender, run, sheet, sod, timeline, toast, tracker,
} from '../ui.js';

function slotsFor(dayOffset) {
  const d0 = dayOffset ? sod(sod(now()) + DAY * 1.5) : sod(now()); const out = [];
  for (let h = 8; h < 20; h += 2) out.push({ day: d0, label: `${fmtTime(at(d0, h))} – ${fmtTime(at(d0, h + 2))}`, past: at(d0, h + 2) < now() });
  return out;
}

function vResolved(c) {
  if (UI.anim) setTimeout(() => window.confetti && confetti({ particleCount: 140, spread: 80, origin: { y: .35 }, colors: ['#7C3AED', '#FF6B6B', '#FFD166', '#06D6A0', '#4CC9F0'] }), 300);
  const owner = c.role === 'owner';
  return `<div class="page ${UI.anim ? 'anim' : ''}">${fhead('Case resolved')}
  <div class="success" style="padding-top:8px"><div class="check"><div>${icon('party-popper')}</div></div><span class="pill ok">Case resolved</span>
  <h1>${owner ? 'Your item is back' : 'The owner got their item back'}</h1>
  <p class="muted">${owner ? `You collected it at ${esc(c.collected_at)} ${dayLabel(c.resolved_at).toLowerCase()} at ${fmtTime(c.resolved_at)}.` : 'Thank you for helping! Most finders never hear what happened. You just made someone\'s day.'}</p></div>
  ${itemCard(c.item, esc(c.item.place))}
  <div class="card">${timeline(c.events)}</div>
  <div class="card dark"><div class="row">${icon('shield-check')}<div><b>Privacy preserved</b><div class="small muted">No phone numbers or email addresses were exchanged. ${c.chat_closed ? 'The chat is closed.' : 'The chat closes 24 hours after the case was resolved.'}</div></div></div></div>
  ${c.path === 'chat' && !c.chat_closed ? `<button class="btn ghost block" data-act="go" data-arg="chat" data-p="${c.id}">${icon('message-circle')}Open chat</button>` : ''}
  <button class="btn block" data-act="home">Return to home</button>
  ${privacy('Thank you for helping your campus community.')}</div>`;
}

async function vCase(p) {
  const c = await get('/cases/' + p.id);
  if (c.status === 'resolved') return vResolved(c);
  if (c.role === 'finder') { setTimeout(() => go('fcase', { ref: c.item.ref }, { replace: true })); return ''; }
  const there = c.item.custody === 'at_security';
  let path;
  if (c.path === 'security') {
    path = `<h2>${there ? 'Your item is at the Security Office' : 'Your item is going to the Security Office'}</h2>
    <div class="card dark"><div class="row">${icon('building-2')}<div>${there ? 'The finder dropped it off. Just show your pickup code at the desk in Building 9. No paperwork.' : 'The finder will drop it at Building 9. We\'ll notify you when it arrives. You can already book a time.'}</div></div></div>
    ${c.slot ? `<div class="card tint-m flat"><div class="row">${icon('calendar-check')}<div><b>Pickup booked: ${dayLabel(c.slot.day)}, ${esc(c.slot.label)}</b><div class="small muted">Building 9 Security Office</div></div></div></div><button class="btn ghost block" data-act="slot-change" data-arg="${c.id}">Change time</button>`
      : `<div class="field"><span class="lbl">Choose a pickup time</span><div class="tabs">${['Today', 'Tomorrow'].map((x, i) => `<button class="${(UI.slotDay || 0) === i ? 'on' : ''}" data-act="slot-day" data-arg="${i}">${x}</button>`).join('')}</div>
        <div class="chips">${slotsFor(UI.slotDay || 0).map(s => `<button class="chip" ${s.past ? 'disabled' : ''} data-act="slot" data-arg="${c.id}|${s.day}|${s.label}">${icon('clock')}${s.label}</button>`).join('')}</div><div class="hint">Security Office hours: 8:00 AM to 8:00 PM</div></div>`}`;
  } else {
    path = `<div class="card" style="border:2px solid #CDBDF8"><div class="row between"><b>Private chat unlocked</b><span class="pill ok">${icon('lock')}Private</span></div>
      <div class="row" style="margin:14px 0"><div class="avatar ${avatarCls(S.me.id)}" style="width:40px;height:40px">${esc(S.me.initial)}</div><div class="small"><b>You</b><br>Owner</div><span class="spacer" style="border-top:2px dashed var(--line)"></span><div class="avatar" style="width:40px;height:40px;background:var(--mint-d)">${icon('user-round')}</div><div class="small"><b>Anonymous</b><br>finder</div></div>
      <p class="small muted" style="margin-bottom:12px">The finder chose to keep the item safe. Plan a handover in a staffed public place, and show your pickup code when you meet.</p>
      <button class="btn block" data-act="go" data-arg="chat" data-p="${c.id}">${icon('message-circle')}Open private chat</button></div>`;
  }
  return `<div class="page ${UI.anim ? 'anim' : ''}">
  ${fhead('Your case')}${tracker(2)}
  <div class="success"><div class="check"><div>${icon('check')}</div></div><span class="pill ok">Ownership verified</span><h1>Great! Here's how to get it back</h1></div>
  ${itemCard(c.item, `Your match · Found at ${esc(c.item.place)}`)}
  <div class="card" style="text-align:center;background:linear-gradient(135deg,#FFF6DA,#FFE3E3);border:0"><div class="sec-title">Pickup code</div><div class="code">${esc(c.code)}</div><div class="small muted">Show this code when you collect your item</div><button class="btn ghost sm" style="margin-top:8px" data-act="copy" data-arg="${esc(c.code)}">${icon('copy')}Copy code</button></div>
  ${path}
  <div class="card"><div class="sec-title" style="margin-bottom:10px">Timeline</div>${timeline(c.events)}</div>
  <button class="link" data-act="help-pickup">Help</button>
  ${privacy('Only in-app messages are shared.')}
  </div>`;
}

/* ---------- private chat ---------- */
async function vChat(p) {
  const [c, m] = await Promise.all([get('/cases/' + p.id), get(`/cases/${p.id}/messages`)]);
  UI.chatCount = m.messages.length;
  const owner = c.role === 'owner';
  const msgs = m.messages.map(x => x.from === 'sys' ? `<div class="msg sys">${esc(x.text)}</div>`
    : `<div class="msg ${x.from === 'me' ? 'me' : 'them'}">${esc(x.text)}<span class="meta">${fmtTime(x.at)}${x.from === 'me' ? ' · Sent' : ''}</span></div>`).join('');
  const plan = m.plan ? `<div class="card tint-v flat"><div class="row between"><div><div class="sec-title">Handover plan</div><b>${esc(m.plan.place)} · ${esc(m.plan.time)}</b><div class="small muted">${owner ? `Show pickup code ${esc(c.code)}` : 'Ask the owner for their pickup code'}</div></div>${c.status !== 'resolved' ? '<button class="link" data-act="plan">Edit</button>' : ''}</div></div>`
    : c.status !== 'resolved' ? `<button class="lrow" data-act="plan"><div class="ic v">${icon('map-pinned')}</div><div class="grow"><div class="t">Set a handover plan</div><div class="s">Pick a staffed public place and a time</div></div>${icon('plus')}</button>` : '';
  const actions = c.status === 'resolved' ? '' : owner
    ? `<button class="chip" data-act="mark-collected" data-arg="${c.id}">${icon('package-check')}I got it back</button>`
    : `<button class="chip" data-act="confirm-handover" data-arg="${c.id}">${icon('package-check')}Confirm handover</button>`;
  return `<div class="page ${UI.anim ? 'anim' : ''}">
  ${fhead(`<span style="color:var(--ink)">${esc(c.other)}</span><br><span class="small">Private chat · ${esc(c.item.type_name)}</span>`)}
  <div class="card warn flat small">${icon('shield-alert')} For safety, meet in a staffed public place. Phone numbers and emails are hidden automatically.</div>
  ${plan}
  <div class="chatbox" id="chatlog">${msgs || `<div class="msg sys">Say hello to the ${owner ? 'finder' : 'owner'}. Your name and contacts stay hidden.</div>`}</div>
  ${c.status === 'resolved' ? `<div class="card tint-m flat small">${icon('circle-check')} Case resolved. ${m.closed ? 'This chat is closed.' : 'This chat closes 24 hours after the case was resolved.'}</div>` : ''}
  ${m.closed ? '' : `<div class="composer">
    <div class="chips">${["I'm here", 'Running 5 min late'].map(q => `<button class="chip" data-act="qr" data-arg="${c.id}|${q}">${q}</button>`).join('')}${actions}</div>
    <form class="row" data-form="chat" data-id="${c.id}"><input class="input grow" id="chat-in" placeholder="Message privately…" aria-label="Message" maxlength="300" autocomplete="off"><button class="sendbtn" aria-label="Send">${icon('send')}</button></form></div>`}
  </div>`;
}

async function sendChat(id, text) {
  if (!text.trim()) return;
  const r = await run(() => post(`/cases/${id}/messages`, { text }));
  if (r) { await rerender(); scrollEnd(); const i = $('#chat-in'); if (i) i.focus(); }
}
export function scrollEnd() { window.scrollTo(0, document.body.scrollHeight); }

/* poll the chat every 3 seconds while it is open */
setInterval(async () => {
  if (UI.v !== 'chat' || UI.sheet || document.hidden) return;
  const input = $('#chat-in'); if (input && input.value) return;   // don't disturb typing
  try {
    const m = await get(`/cases/${UI.p.id}/messages`);
    if (m.messages.length !== UI.chatCount) { await rerender(); scrollEnd(); }
  } catch (e) { /* ignore */ }
}, 3000);
document.addEventListener('rendered', e => { if (e.detail === 'chat' && UI.anim !== true) setTimeout(scrollEnd, 30); });

function planSheet() {
  sheet(`<h2>Handover plan</h2><p class="muted small">Choose a staffed public place. Both of you can see and change it.</p>
  <div class="field"><label for="pl-place">Place</label><select class="input" id="pl-place">${S.meta.handover_places.map(x => `<option>${esc(x)}</option>`).join('')}</select></div>
  <div class="field"><label for="pl-time">Time</label><input class="input" type="time" id="pl-time" value="16:00"></div>
  <button class="btn block" data-act="plan-save">${icon('check')}Share plan in chat</button><button class="btn ghost block" data-act="sheet-close">Cancel</button>`);
}

register(
  { case: vCase, chat: vChat },
  {
    copy: code => { try { navigator.clipboard.writeText(code).then(() => toast('Code copied', 'copy'), () => toast('Code: ' + code, 'copy')); } catch (e) { toast('Code: ' + code, 'copy'); } },
    'slot-day': i => { UI.slotDay = +i; rerender(); },
    slot: async a => {
      const [id, day, label] = a.split('|');
      if (await run(() => post(`/cases/${id}/slot`, { day: +day, label }))) { toast(`Pickup booked: ${dayLabel(+day)}, ${label}`, 'calendar-check'); rerender(); }
    },
    'slot-change': async id => { if (await run(() => del(`/cases/${id}/slot`))) rerender(); },
    'help-pickup': () => sheet(`<h2>Getting your item back</h2><p><b>Security Office:</b> go to Building 9 during opening hours (8 AM to 8 PM) and show your pickup code. The officer types it and hands you the item.</p><p><b>With the finder:</b> agree on a staffed public place in the private chat. Show your pickup code; the finder types it to confirm the handover.</p><button class="btn block" data-act="sheet-close">Got it</button>`),
    plan: planSheet,
    'plan-save': async () => {
      const place = $('#pl-place').value; const raw = $('#pl-time').value || '16:00';
      const [hh, mm] = raw.split(':').map(Number);
      const r = await run(() => post(`/cases/${UI.p.id}/plan`, { place, time: fmtTime(at(sod(now()), hh, mm)) }));
      if (r) { closeSheet(); setTimeout(scrollEnd, 50); }
    },
    qr: a => { const [id, ...t] = a.split('|'); sendChat(id, t.join('|')); },
    'mark-collected': id => sheet(`<h2>Did you get your item back?</h2><p class="muted">This closes the case for you and the finder.</p><button class="btn mint block" data-act="owner-collected" data-arg="${id}">${icon('package-check')}Yes, I have it</button><button class="btn ghost block" data-act="sheet-close">Not yet</button>`),
    'owner-collected': async id => { if (await run(() => post(`/cases/${id}/collected`))) { UI.sheet = null; go('case', { id }, { replace: true }); } },
    'confirm-handover': id => sheet(`<h2>Confirm handover</h2><p class="muted">Ask the owner to show their pickup code and type it here.</p>
      <form class="stack" data-form="handover" data-id="${id}"><input class="input" id="ho-code" placeholder="FI-0000" aria-label="Owner's pickup code" autocomplete="off" style="font-family:var(--display);font-size:20px;font-weight:800;letter-spacing:.05em"><button class="btn mint block">${icon('package-check')}Confirm handover</button></form>
      <button class="btn ghost block" data-act="sheet-close">Cancel</button>`),
  },
);

document.addEventListener('submit', async e => {
  const f = e.target, kind = f.dataset.form;
  if (kind === 'chat') { e.preventDefault(); const v = $('#chat-in').value; $('#chat-in').value = ''; sendChat(f.dataset.id, v); }
  if (kind === 'handover') {
    e.preventDefault();
    const r = await run(() => post(`/cases/${f.dataset.id}/handover`, { code: $('#ho-code').value }));
    if (r) { UI.sheet = null; toast('Handover confirmed. Thank you for helping!', 'heart-handshake'); go('case', { id: f.dataset.id }, { replace: true }); }
  }
});
