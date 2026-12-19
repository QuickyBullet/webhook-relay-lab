// Google Sheets bound script. Use a blank test spreadsheet with synthetic data.
// @OnlyCurrentDoc
const columns = ['Week','Order','Line','USD'];
const historyColumns = ['Week','Orders','Lines','Sales USD','Line details'];

function sameHeader(row, expected) {
  return row && row.length === expected.length && expected.every((v,i)=>row[i]===v);
}

function summarize(rows) {
  if (!sameHeader(rows[0],columns)) throw Error('Check import headers');
  if (rows.length < 2) throw Error('No sales rows');
  const week = rows[1][0], lines = new Map(), orders = new Set();
  if (!/^W(0[1-9]|[1-4][0-9]|5[0-3])-20\d\d$/.test(week)) throw Error('Use W01-2026 format');
  let cents = 0, repeats = 0;
  for (const [period,order,line,amount] of rows.slice(1)) {
    if (period !== week) throw Error('Import one week at a time');
    if (![order,line].every(x=>typeof x==='string' && /^[A-Z][A-Z0-9-]{0,31}$/.test(x)))
      throw Error('Use short text IDs such as A10 and L1');
    const value = Math.round(amount*100);
    if (typeof amount !== 'number' || amount < 0 || !Number.isSafeInteger(value) ||
        Math.abs(value/100-amount)>1e-8) throw Error('Check USD value');
    const key=order+'/'+line;
    if (lines.has(key)) {
      if (lines.get(key)!==value) throw Error('Conflicting price for '+key);
      repeats++;
      continue;
    }
    orders.add(order);
    lines.set(key,value);
    cents+=value;
    if (!Number.isSafeInteger(cents)) throw Error('Total too large');
  }
  const detail=JSON.stringify(Array.from(lines).sort(([a],[b])=>a<b?-1:a>b?1:0));
  if (detail.length>45000) throw Error('Sample too large for one history cell');
  return {row:[week,orders.size,lines.size,cents/100,detail],repeats};
}

function saveWeeklySales() {
  const lock=LockService.getDocumentLock();
  lock.waitLock(10000);
  try {
    const book=SpreadsheetApp.getActiveSpreadsheet();
    const input=book.getSheetByName('Import');
    if (!input) throw Error('Create an Import tab');
    const {row,repeats}=summarize(input.getDataRange().getValues());
    let history=book.getSheetByName('Weekly sales');
    if (!history) {
      history=book.insertSheet('Weekly sales');
      history.appendRow(historyColumns);
    }
    const saved=history.getDataRange().getValues();
    if (!sameHeader(saved[0],historyColumns)) throw Error('Check history headers');
    const prior=saved.slice(1).filter(old=>old[0]===row[0]);
    if (prior.length>1 || (prior.length && !sameHeader(prior[0],row)))
      throw Error('Review the changed week before replacing any sales');
    if (!prior.length) history.appendRow(row);
    const result=(prior.length?'Already saved':'Saved')+' '+row[0]+' • $'+row[3].toFixed(2)+' • Repeated lines skipped: '+repeats;
    book.toast(result);
    return result;
  } finally {
    try { SpreadsheetApp.flush(); } finally { lock.releaseLock(); }
  }
}

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Sales').addItem('Save week','saveWeeklySales').addToUi();
}
