// Runs the prototype's logic without a browser and prints key scenarios.
// Usage: node design/prototype/check_logic.js [path/to/Prototype.dc.html]
const fs = require('fs');
const path = require('path');
const file = process.argv[2] || path.join(__dirname, 'Prototype.dc.html');
const src = fs.readFileSync(file, 'utf8');
const js = src.split('data-dc-script')[1].split("}}'>").slice(1).join("}}'>").split('</script>')[0];
class DCLogic { constructor(p) { this.props = p; } setState(o) { Object.assign(this.state, o); } }
const Component = new Function('DCLogic', js + '\nreturn Component;')(DCLogic);
// The default group starts with re-entry unanswered; the scenarios answer it (yes) for GB and SG.
const GROUP = [{ p: 'IN', re: null }, { p: 'IN', re: null }, { p: 'GB', re: true }, { p: 'SG', re: true }];
const fresh = over => { const c = new Component({}); Object.assign(c.state, { screen: 'results', hidden: {}, travellers: GROUP.map(t => ({ ...t })) }, over || {}); return c; };
const list = v => v.cards.map(x => `${x.name} ${x.lo}–${x.hiShort}`).join(' | ') || '(none: ' + v.noneText.slice(0, 80) + '…)';

console.log('== Origins × budgets (group IN, IN, GB, SG; 6–11 Mar 2027)');
for (const origin of ['HYD', 'BLR', 'BOM', 'DEL'])
  for (const budget of [30000, 50000, 80000, 150000]) {
    const v = fresh({ origin, budget }).renderVals();
    console.log(origin, String(budget).padStart(6), '→', list(v));
  }

console.log('\n== Show 3 more (BLR, ₹80k)');
let c = fresh({ origin: 'BLR', budget: 80000 }); let v = c.renderVals();
console.log('p1', list(v), '| more:', v.hasMore, v.moreSub);
v.loadMore(); v = c.renderVals(); console.log('p2', list(v), '| more:', v.hasMore);

console.log('\n== Been there / Not for me / Undo');
v.cards[0].been(); v = c.renderVals(); console.log('after been:', v.undoText, '→', list(v));
v.undo(); v = c.renderVals(); console.log('after undo →', list(v), '| hidden:', v.hiddenCount);

console.log('\n== Multi-city (Bangkok from HYD, 8 nights, ₹80k)');
c = fresh({ screen: 'detail', sel: 'bangkok-th', ret: '2027-03-14', budget: 80000, expandOpen: true }); v = c.renderVals();
console.log(v.expandTitle); v.expandOptions.forEach(o => console.log('  +', o.name, o.extra, '|', o.fits, '|', o.sub));
v.expandOptions.find(o => o.name === 'Phuket').pick(); v = c.renderVals();
console.log(v.d.name, v.d.lo + '–' + v.d.hiShort); v.itinerary.forEach(s => console.log('   ', s.title, '|', s.sub));

console.log('\n== Free-text parser');
c = fresh({ screen: 'home' }); c.state.prompt = 'me and 2 friends, 12-18 apr, $800 each, beach'; c.parsePrompt();
console.log(c.state.parsedNote, '|', c.state.travellers.length, 'people', c.state.cur, c.state.budget, c.state.depart, c.state.ret, c.state.mood);

console.log('\n== Re-entry must be answered (default group, home screen)');
c = new Component({}); c.state.hidden = {}; v = c.renderVals();
console.log('find label:', v.findLabel, '| disabled:', v.findDisabled);
v.travRows[2].reNo(); v = c.renderVals(); c.state.screen = 'results'; v = c.renderVals();
console.log('GB says no →', v.checkedTitle, '|', v.noneText.slice(0, 90) + '…');

console.log('\n== Season check and chip sheets (HYD, ₹80k)');
c = fresh({ budget: 80000 }); v = c.renderVals();
console.log(v.outRows.map(r => r.n + ' ' + r.text.slice(0, 70)).join('\n'));
v.chips[0].open(); v = c.renderVals(); console.log('sheet:', v.sheetTitle, v.sheetOpts.map(o => o.label + (o.on ? '*' : '')).join(', '));
v.sheetOpts[1].pick(); clearTimeout(c.timer); c.state.screen = 'results'; v = c.renderVals();
console.log('after pick:', v.originName, '|', v.updateLine, '|', list(v));
c = fresh({ budget: 61234 }); c.state.sheet = 'budget'; v = c.renderVals(); console.log('custom budget kept:', v.sheetOpts.map(o => o.label).join(', '));
c = fresh({ cur: 'USD', budget: 900, sel: 'bali-id', screen: 'detail' }); v = c.renderVals(); console.log('USD visa rows:', v.d.visaRows.map(r => r.rule).join(' | '));

console.log('\n== Home steps (one open at a time)');
c = new Component({}); c.state.hidden = {}; v = c.renderVals();
console.log('open:', Object.keys(v.st).filter(k => v.st[k].expanded).join(), '|', Object.keys(v.st).map(k => k + '=' + v.st[k].badge + ' ' + v.st[k].summary).join(' | '));
const openK = v => Object.keys(v.st).filter(k => v.st[k].expanded).join() || '(none)';
console.log('footer:', v.primaryLabel, '/', v.secondaryLabel);
v.primary(); v = c.renderVals(); console.log('after next:', openK(v), '| chips:', v.doneChips.map(x => x.label).join(), '| from shown:', v.st.from.shown, '| footer:', v.primaryLabel);
v.secondary(); v = c.renderVals(); console.log('find while re-entry unanswered opens:', openK(v), '| footer:', v.primaryLabel, v.primaryDisabled ? '(disabled)' : '');
v.primary(); v = c.renderVals(); console.log('blocked next keeps:', openK(v));
c.state.travellers = c.state.travellers.map(t => ({ p: t.p, re: t.p === 'IN' ? null : true }));
['when', 'budget'].forEach(k => { c.state.step = k; c.renderVals().primary(); });
c.state.step = 'who'; v = c.renderVals(); console.log('who answered footer:', v.primaryLabel);
v.primary(); v = c.renderVals(); console.log('then opens:', openK(v), '| footer:', v.primaryLabel);
v.primary(); v = c.renderVals(); console.log('review:', v.isReview, '| rows:', v.reviewRows.map(r => r.label + '=' + r.value).join(' | '), '| footer:', v.primaryLabel, '/', v.secondaryLabel, '| chips hidden:', !v.hasDoneChips);
v.reviewRows[1].open(); v = c.renderVals(); console.log('change dates from review opens:', openK(v), '| footer:', v.primaryLabel);
v.primary(); v = c.renderVals(); console.log('back to review:', v.isReview);
