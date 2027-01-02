/**
 * @OnlyCurrentDoc
 * Use only in a private spreadsheet you control. No PullPrice API key is used.
 * For daily alerts the Watchlist tab must have the private IMPORTDATA formula in A1.
 */
function onOpen() {
  SpreadsheetApp.getUi().createMenu('PullPrice')
    .addItem('Preview sample alerts', 'previewPullPriceAlerts')
    .addItem('Enable daily price alerts', 'enablePullPriceAlerts')
    .addItem('Check now', 'checkPullPriceAlerts')
    .addItem('Stop alerts', 'stopPullPriceAlerts')
    .addToUi();
}

function enablePullPriceAlerts() {
  const tab = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('Watchlist');
  const formula = tab && tab.getRange('A1').getFormula().trim();
  const match = formula && formula.match(/^=IMPORTDATA\("(https:\/\/api\.pull-price\.com\/sheets\/export\.csv\?feed=wf_[0-9a-f]{48})"\)$/i);
  if (!match) throw Error('Paste the private PullPrice formula in Watchlist cell A1 first.');
  const email = Session.getEffectiveUser().getEmail();
  if (!email) throw Error('Sign in with the Google account that will receive alerts.');
  const ui = SpreadsheetApp.getUi();
  const ok = ui.alert('Daily card alerts', 'Email new matches to '+email+' once a day? The first check includes all active matches. Use Stop alerts to disconnect.', ui.ButtonSet.YES_NO);
  if (ok !== ui.Button.YES) return;
  stopPullPriceAlerts();
  const props = PropertiesService.getUserProperties();
  props.setProperty('ppSource', match[1]);
  ScriptApp.newTrigger('checkPullPriceAlerts').timeBased().everyDays(1).atHour(9).create();
  SpreadsheetApp.getActiveSpreadsheet().toast('Daily check enabled. Use Check now for the first report.');
}

function stopPullPriceAlerts() {
  for (const trigger of ScriptApp.getProjectTriggers()) {
    if (trigger.getHandlerFunction() === 'checkPullPriceAlerts') ScriptApp.deleteTrigger(trigger);
  }
  const props = PropertiesService.getUserProperties();
  props.deleteProperty('ppSource');
  props.deleteProperty('ppHits');
}

function checkPullPriceAlerts() {
  const lock = LockService.getUserLock();
  if (!lock.tryLock(3000)) return;
  try {
    const props = PropertiesService.getUserProperties();
    const url = props.getProperty('ppSource');
    if (!url || !/^https:\/\/api\.pull-price\.com\/sheets\/export\.csv\?feed=wf_[0-9a-f]{48}$/.test(url))
      throw Error('Enable PullPrice alerts in the sheet first.');
    let response;
    try { response = UrlFetchApp.fetch(url, {muteHttpExceptions:true, followRedirects:false}); }
    catch (_) { throw Error('PullPrice is unavailable. Try again later.'); }
    const status = response.getResponseCode();
    if (status === 404) { stopPullPriceAlerts(); return; }
    if (status !== 200) throw Error('PullPrice feed returned HTTP '+status);
    const prior = JSON.parse(props.getProperty('ppHits') || '{}');
    const {active, lines} = pullPriceMatches_(response.getContentText(), prior);
    if (lines.length) {
      const to = Session.getEffectiveUser().getEmail();
      if (!to || MailApp.getRemainingDailyQuota()<1) throw Error('No email access or quota. The next check will retry.');
      MailApp.sendEmail(to,'PullPrice · '+lines.length+' new card matches',lines.join('\n\n')+
        '\n\nPrices are USD headline quotes and may include asking prices. Check dates and printings.\nManage targets at https://api.pull-price.com/dashboard\nUse PullPrice → Stop alerts in your private sheet to disconnect.');
    }
    props.setProperty('ppHits',JSON.stringify(active));
  } finally { lock.releaseLock(); }
}

function pullPriceMatches_(csv, prior) {
  const rows = Utilities.parseCsv(csv.trim());
  if (!rows.length || rows.shift().join(',') !== 'Product ID,Card,Game,Printing,USD,Basis,As of,Rule,Target USD,Status')
    throw Error('Unexpected price feed format.');
  const active = {};
  const lines = [];
  const seen = new Set();
  const summary = [];
  for (const row of rows) {
    const [id,name,game,printing,price,basis,asOf,rule,target,state] = row;
    if (row.length!==10 || !/^[1-9]\d{0,8}$/.test(id)) throw Error('Invalid product row.');
    if (seen.has(id) || !['hit','watching','tracking','unknown','unpriced','stale'].includes(state))
      throw Error('Unexpected product or alert status.');
    seen.add(id);
    const summaryPrice = price ? 'USD '+price+' ('+basis+', '+asOf+')' : 'No price';
    summary.push(name+' #'+id+' · '+printing+'\n'+summaryPrice+' · '+rule+(target?' $'+target:'')+' → '+state);
    const sig = rule+':'+target;
    if (state === 'hit') {
      active[id]=sig;
      if (prior[id]!==sig) lines.push(name+' ('+game+', '+printing+', #'+id+')\nUSD '+price+' · '+basis+' · '+asOf+' · '+rule+(target?' $'+target:''));
    } else if (['stale','unknown','unpriced'].includes(state) && prior[id]===sig) {
      active[id]=sig;
    }
  }
  return {active, lines, summary};
}

function previewPullPriceAlerts() {
  let response;
  try {
    response = UrlFetchApp.fetch('https://api.pull-price.com/sheets/demo.csv',
      {muteHttpExceptions:true, followRedirects:false});
  } catch (_) { throw Error('Sample prices are unavailable. Try again later.'); }
  if (response.getResponseCode() !== 200) throw Error('Sample prices are unavailable. Try again later.');
  const {lines, summary} = pullPriceMatches_(response.getContentText(), {});
  if (!summary.length) throw Error('No sample cards were returned.');
  const ui = SpreadsheetApp.getUi();
  ui.alert('Sample alerts · '+lines.length+' of '+summary.length+' matched',
    summary.join('\n\n')+'\n\nOnly hits would appear in the first email. Quotes may include asking prices. No email sent or schedule changed.',
    ui.ButtonSet.OK);
}
