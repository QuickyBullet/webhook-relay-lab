const batch = inputData;
const parseIds = (value) => {
  const rows = JSON.parse(value);
  if (!Array.isArray(rows) || !rows.length || rows.length > 5000 ||
      rows.some(id => typeof id !== 'string' || !/^[A-Za-z0-9_-]{1,80}$/.test(id)))
    throw new Error('Expected 1 to 5000 valid text IDs per source');
  const ids = new Set(rows);
  if (ids.size !== rows.length) throw new Error('Duplicate ID within one source');
  return ids;
};
const forms = parseIds(batch.form_ids);
const crm = parseIds(batch.crm_ids);
const missing = [...forms].filter(id => !crm.has(id)).sort();
const extra = [...crm].filter(id => !forms.has(id)).sort();
const result = {
  status: missing.length || extra.length ? 'REVIEW' : 'MATCH',
  matched: forms.size - missing.length,
  missing_in_crm: missing.length, crm_only: extra.length,
  check_form_ids: missing.slice(0, 10).join(', '),
  check_crm_ids: extra.slice(0, 10).join(', ')
};
return result;