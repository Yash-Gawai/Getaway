// Runs the prototype's logic without a browser and prints key scenarios.
// Usage: node design/prototype/check_logic.js [path/to/Prototype.dc.html]
const fs = require('fs');
const path = require('path');
const file = process.argv[2] || path.join(__dirname, 'Prototype.dc.html');
const src = fs.readFileSync(file, 'utf8');
const js = src.split('data-dc-script')[1].split("}}'>").slice(1).join("}}'>").split('</script>')[0];
class DCLogic { constructor(p) { this.props = p; } setState(o) { Object.assign(this.state, o); } }
const Component = new Function('DCLogic', js + '\nreturn Component;')(DCLogic);
const fresh = over => { const c = new Component({}); Object.assign(c.state, { screen: 'results', hidden: {} }, over || {}); return c; };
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
